"""
PDFSplitterService - PDF分割処理の統合サービス

このモジュールは、PDF分割アプリケーションのメインビジネスロジックを実装し、
全コンポーネントを統合してワークフローを管理します。

主要機能:
- 全コンポーネントの統合と調整
- PDF分割処理のワークフロー管理
- エラーハンドリングと復旧処理
- 進捗監視とレポート機能
- トランザクション的なファイル操作

Classes:
    PDFSplitterService: メインサービスクラス
    ProcessingResult: 処理結果を格納するデータクラス
    ProcessingStatus: 処理状況を表すEnum
    PDFSplitterServiceError: サービス固有の例外クラス

Author: PDF分割アプリケーション開発チーム
Created: 2024
"""

from typing import List, Dict, Any, Optional, Tuple, Union
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
import logging
import threading
import time
from contextlib import contextmanager

# 内部モジュールのインポート
from ..config.config_manager import ConfigManager, ConfigError
from ..logging.logger_manager import LoggerManager
from ..file.file_manager import FileManager, FileManagerError
from ..pdf.pdf_processor import PDFProcessor, PDFProcessorError
from ..ocr.ocr_engine import OCREngine, OCREngineError


class ProcessingStatus(Enum):
    """
    処理状況を表すEnumクラス
    
    各処理段階の状態を定義します。
    """
    IDLE = "idle"
    INITIALIZING = "initializing"
    SCANNING = "scanning"
    ANALYZING = "analyzing"
    SPLITTING = "splitting"
    COMPLETED = "completed"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass
class ProcessingResult:
    """
    処理結果を格納するデータクラス
    
    PDF分割処理の結果情報を保持します。
    """
    status: ProcessingStatus
    input_file: Path
    output_directory: Path
    split_files: List[Tuple[str, int]]  # (ファイル名, ページ数)
    processing_time: float
    total_pages: int
    split_count: int
    errors: List[str]
    warnings: List[str]
    
    @property
    def is_success(self) -> bool:
        """処理が成功したかどうかを返す"""
        return self.status == ProcessingStatus.COMPLETED and not self.errors
    
    @property
    def total_output_pages(self) -> int:
        """出力された総ページ数を返す"""
        return sum(page_count for _, page_count in self.split_files)


class PDFSplitterServiceError(Exception):
    """
    PDFSplitterService固有の例外クラス
    
    サービス層で発生するエラーを表現します。
    """
    
    def __init__(self, message: str, original_error: Optional[Exception] = None):
        super().__init__(message)
        self.original_error = original_error
        self.timestamp = time.time()
    
    def __str__(self) -> str:
        if self.original_error:
            return f"{super().__str__()} (原因: {self.original_error})"
        return super().__str__()


class PDFSplitterService:
    """
    PDF分割処理の統合サービスクラス
    
    全コンポーネントを統合し、PDF分割処理のワークフローを管理します。
    スレッドセーフな設計で、複数の処理を並行実行できます。
    
    Attributes:
        _config_manager (ConfigManager): 設定管理インスタンス
        _logger_manager (LoggerManager): ログ管理インスタンス
        _file_manager (FileManager): ファイル管理インスタンス
        _ocr_engine (OCREngine): OCRエンジンインスタンス
        _current_status (ProcessingStatus): 現在の処理状況
        _processing_lock (threading.Lock): 処理の排他制御用ロック
        _logger (logging.Logger): ロガーインスタンス
    """
    
    def __init__(
        self,
        config_path: Optional[Path] = None,
        log_level: str = "INFO",
        use_enhanced_ocr: bool = True
    ):
        """
        PDFSplitterServiceを初期化する

        Args:
            config_path (Optional[Path]): 設定ファイルのパス
            log_level (str): ログレベル
            use_enhanced_ocr (bool): 拡張OCRエンジンを使用するかどうか

        Raises:
            PDFSplitterServiceError: 初期化エラー
        """
        self._current_status = ProcessingStatus.IDLE
        self._processing_lock = threading.Lock()

        try:
            # ログ管理の初期化
            self._logger_manager = LoggerManager(
                logger_name="PDFSplitterService",
                log_level=log_level
            )
            self._logger = self._logger_manager  # LoggerManagerを直接使用

            self._logger.info("PDFSplitterServiceを初期化しています...")

            # 設定管理の初期化
            if config_path is None:
                config_path = Path("config.json")
            self._config_manager = ConfigManager(config_path)
            self._logger.info("設定ファイルが正常に読み込まれました")

            # ファイル管理の初期化
            self._file_manager = FileManager()
            self._logger.info("ファイル管理システムが初期化されました")

            # OCRエンジンの初期化
            # テスト環境ではTesseractチェックをスキップ
            import os
            skip_tesseract_check = os.environ.get('SKIP_TESSERACT_CHECK', 'false').lower() == 'true'

            # 設定からOCRパラメータを取得（テスト時にMockが返る可能性があるため安全に取得）
            ocr_config = self._config_manager.get_ocr_config()

            def _safe_attr(obj, name, default=None):
                try:
                    return getattr(obj, name, default)
                except Exception:
                    return default

            tesseract_path = _safe_attr(ocr_config, 'tesseract_path', None)
            language = _safe_attr(ocr_config, 'language', None)
            timeout = _safe_attr(ocr_config, 'timeout_seconds', None)
            preprocess_images = _safe_attr(ocr_config, 'preprocess_images', False)

            if use_enhanced_ocr:
                # 拡張OCRエンジンを使用
                from ..ocr.enhanced_ocr_engine import EnhancedOCREngine

                # 属性値を厳密に評価（Mockや非数値が来ても安全）
                enable_adaptive = bool(_safe_attr(ocr_config, 'enable_adaptive_processing', False))
                enable_dictionary = bool(_safe_attr(ocr_config, 'enable_dictionary_mode', False))

                # confidence_threshold を数値として扱う（不正な場合は0）
                confidence_raw = _safe_attr(ocr_config, 'confidence_threshold', 0)
                try:
                    confidence_val = float(confidence_raw)
                except Exception:
                    confidence_val = 0.0

                # max_fallback_attempts を整数として扱う（不正な場合は0）
                max_fallback_raw = _safe_attr(ocr_config, 'max_fallback_attempts', 0)
                try:
                    # Mock が来る場合は int() が TypeError を投げるため先に安全変換
                    if hasattr(max_fallback_raw, '__int__') and not isinstance(max_fallback_raw, bool):
                        max_fallback = int(max_fallback_raw)
                    else:
                        max_fallback = int(str(max_fallback_raw)) if max_fallback_raw is not None else 0
                except Exception:
                    max_fallback = 0

                # 拡張機能の有効性を判定
                enable_enhanced_features = (
                    enable_adaptive or
                    enable_dictionary or
                    (confidence_val > 50) or
                    (max_fallback > 1)
                )

                fallback_enabled = (max_fallback > 1)

                self._ocr_engine = EnhancedOCREngine(
                    config_manager=self._config_manager,
                    file_manager=self._file_manager,
                    enable_enhanced_features=enable_enhanced_features,
                    fallback_enabled=fallback_enabled
                )
                self._logger.info(f"EnhancedOCRエンジンが初期化されました (拡張機能: {enable_enhanced_features}, フォールバック: {fallback_enabled})")
            else:
                # 従来のOCRエンジンを使用
                from ..ocr.ocr_engine import OCREngine

                self._ocr_engine = OCREngine(
                    language=language,
                    timeout=timeout,
                    tesseract_path=tesseract_path if tesseract_path else None,
                    skip_tesseract_check=skip_tesseract_check,
                    preprocessing_config=None  # 必要に応じて後で設定
                )
                self._logger.info("標準OCRエンジンが初期化されました")

            self._logger.info("PDFSplitterServiceの初期化が完了しました")

        except (ConfigError, FileManagerError, OCREngineError) as e:
            error_msg = f"サービス初期化エラー: {e}"
            if hasattr(self, '_logger'):
                self._logger.error(error_msg)
            raise PDFSplitterServiceError(error_msg, e)
        except Exception as e:
            error_msg = f"予期しない初期化エラー: {e}"
            if hasattr(self, '_logger'):
                self._logger.error(error_msg)
            raise PDFSplitterServiceError(error_msg, e)
    
    @property
    def current_status(self) -> ProcessingStatus:
        """現在の処理状況を取得する"""
        with self._processing_lock:
            return self._current_status
    
    def _update_status(self, new_status: ProcessingStatus) -> None:
        """処理状況を更新する（スレッドセーフ）"""
        with self._processing_lock:
            old_status = self._current_status
            self._current_status = new_status
            self._logger.debug(f"ステータス更新: {old_status.value} → {new_status.value}")
    
    @contextmanager
    def _status_context(self, status: ProcessingStatus):
        """
        ステータス管理のコンテキストマネージャー
        
        with文でのステータス自動管理を提供します。
        """
        old_status = self.current_status
        self._update_status(status)
        try:
            yield
        except Exception:
            self._update_status(ProcessingStatus.ERROR)
            raise
        finally:
            if self.current_status != ProcessingStatus.ERROR:
                self._update_status(old_status)
    
    def process_pdf(
        self, 
        input_file: Union[str, Path],
        output_directory: Optional[Union[str, Path]] = None,
        split_pattern: Optional[str] = None,
        preview_only: bool = False
    ) -> ProcessingResult:
        """
        PDFファイルを分割処理する
        
        Args:
            input_file (Union[str, Path]): 入力PDFファイルのパス
            output_directory (Optional[Union[str, Path]]): 出力ディレクトリ
            split_pattern (Optional[str]): 分割マーカーパターン
            preview_only (bool): プレビューのみ実行するか
        
        Returns:
            ProcessingResult: 処理結果
        
        Raises:
            PDFSplitterServiceError: 処理エラー
        """
        start_time = time.time()
        input_path = Path(input_file)
        
        # 処理状況の初期化
        result = ProcessingResult(
            status=ProcessingStatus.INITIALIZING,
            input_file=input_path,
            output_directory=Path(),
            split_files=[],
            processing_time=0.0,
            total_pages=0,
            split_count=0,
            errors=[],
            warnings=[]
        )
        
        try:
            with self._status_context(ProcessingStatus.INITIALIZING):
                self._logger.info(f"PDF分割処理を開始: {input_path}")
                
                # 入力ファイルの検証
                if not input_path.exists():
                    raise PDFSplitterServiceError(f"入力ファイルが存在しません: {input_path}")
                
                if not input_path.suffix.lower() == '.pdf':
                    raise PDFSplitterServiceError(f"PDFファイルではありません: {input_path}")
                
                # 出力ディレクトリの設定
                if output_directory:
                    output_dir = Path(output_directory)
                else:
                    output_dir = self._config_manager.get_output_directory()
                
                result.output_directory = output_dir
                
                # 分割パターンの設定
                if not split_pattern:
                    split_pattern = self._config_manager.get_split_marker_pattern()
                
                self._logger.info(f"出力ディレクトリ: {output_dir}")
                self._logger.info(f"分割パターン: {split_pattern}")
            
            # PDFファイルの解析とスキャン
            with self._status_context(ProcessingStatus.SCANNING):
                pdf_processor = self._initialize_pdf_processor(input_path)
                result.total_pages = pdf_processor.get_page_count()
                
                self._logger.info(f"PDF情報: {result.total_pages}ページ")
            
            # 分割マーカーの解析
            with self._status_context(ProcessingStatus.ANALYZING):
                split_preview = pdf_processor.get_split_preview(
                    split_pattern=split_pattern,
                    ocr_engine=self._ocr_engine
                )
                
                result.split_count = len(split_preview)
                self._logger.info(f"分割マーカーを {result.split_count} 個検出")
                
                if result.split_count == 0:
                    result.warnings.append("分割マーカーが見つかりませんでした")
                    self._logger.warning("分割マーカーが検出されませんでした")
                
                # プレビューのみの場合はここで終了
                if preview_only:
                    result.status = ProcessingStatus.COMPLETED
                    result.processing_time = time.time() - start_time
                    self._logger.info("プレビュー処理が完了しました")
                    return result
            
            # PDF分割の実行
            if result.split_count > 0:
                with self._status_context(ProcessingStatus.SPLITTING):
                    result.split_files = pdf_processor.split_pdf_by_markers(
                        output_dir=output_dir,
                        split_pattern=split_pattern,
                        ocr_engine=self._ocr_engine
                    )
                    
                    self._logger.info(f"分割完了: {len(result.split_files)} ファイル作成")
            
            # 処理完了
            result.status = ProcessingStatus.COMPLETED
            result.processing_time = time.time() - start_time
            
            self._logger.info(
                f"PDF分割処理が完了しました "
                f"(処理時間: {result.processing_time:.2f}秒)"
            )
            
            return result
            
        except (PDFProcessorError, OCREngineError, FileManagerError) as e:
            error_msg = f"PDF処理エラー: {e}"
            result.errors.append(error_msg)
            result.status = ProcessingStatus.ERROR
            result.processing_time = time.time() - start_time
            self._logger.error(error_msg)
            return result
            
        except Exception as e:
            error_msg = f"予期しないエラー: {e}"
            result.errors.append(error_msg)
            result.status = ProcessingStatus.ERROR
            result.processing_time = time.time() - start_time
            self._logger.error(error_msg)
            return result
        
        finally:
            # リソースのクリーンアップ
            if 'pdf_processor' in locals():
                try:
                    pdf_processor.close()
                except Exception as e:
                    self._logger.warning(f"PDFプロセッサーのクリーンアップエラー: {e}")
    
    def _initialize_pdf_processor(self, input_path: Path) -> PDFProcessor:
        """
        PDFProcessorを初期化する
        
        Args:
            input_path (Path): 入力PDFファイルのパス
        
        Returns:
            PDFProcessor: 初期化されたPDFProcessor
        
        Raises:
            PDFSplitterServiceError: 初期化エラー
        """
        try:
            pdf_processor = PDFProcessor(
                file_path=input_path,
                cache_enabled=True
            )
            
            # PDFファイルの基本情報を検証
            if pdf_processor.is_encrypted():
                raise PDFSplitterServiceError("暗号化されたPDFファイルはサポートされていません")
            
            page_count = pdf_processor.get_page_count()
            if page_count == 0:
                raise PDFSplitterServiceError("ページが存在しないPDFファイルです")
            
            self._logger.debug(f"PDFProcessor初期化完了: {page_count}ページ")
            return pdf_processor
            
        except PDFProcessorError as e:
            raise PDFSplitterServiceError(f"PDF読み込みエラー: {e}", e)
        except Exception as e:
            raise PDFSplitterServiceError(f"PDFProcessor初期化エラー: {e}", e)
    
    def batch_process(
        self, 
        input_directory: Union[str, Path],
        output_directory: Optional[Union[str, Path]] = None,
        file_pattern: str = "*.pdf",
        split_pattern: Optional[str] = None
    ) -> List[ProcessingResult]:
        """
        ディレクトリ内の複数PDFファイルを一括処理する
        
        Args:
            input_directory (Union[str, Path]): 入力ディレクトリ
            output_directory (Optional[Union[str, Path]]): 出力ディレクトリ
            file_pattern (str): ファイルパターン
            split_pattern (Optional[str]): 分割マーカーパターン
        
        Returns:
            List[ProcessingResult]: 処理結果のリスト
        
        Raises:
            PDFSplitterServiceError: 処理エラー
        """
        input_dir = Path(input_directory)
        
        if not input_dir.exists() or not input_dir.is_dir():
            raise PDFSplitterServiceError(f"入力ディレクトリが存在しません: {input_dir}")
        
        # PDFファイルの検索
        pdf_files = list(input_dir.glob(file_pattern))
        
        if not pdf_files:
            self._logger.warning(f"処理対象のPDFファイルが見つかりませんでした: {input_dir}")
            return []
        
        self._logger.info(f"一括処理開始: {len(pdf_files)} ファイル")
        
        results = []
        
        for i, pdf_file in enumerate(pdf_files, 1):
            try:
                self._logger.info(f"処理中 ({i}/{len(pdf_files)}): {pdf_file.name}")
                
                # 個別ファイルの出力ディレクトリを設定
                if output_directory:
                    file_output_dir = Path(output_directory) / pdf_file.stem
                else:
                    file_output_dir = self._config_manager.get_output_directory() / pdf_file.stem
                
                result = self.process_pdf(
                    input_file=pdf_file,
                    output_directory=file_output_dir,
                    split_pattern=split_pattern
                )
                
                results.append(result)
                
                if result.is_success:
                    self._logger.info(f"完了: {pdf_file.name} ({result.split_count} 分割)")
                else:
                    self._logger.error(f"エラー: {pdf_file.name} - {'; '.join(result.errors)}")
                
            except Exception as e:
                error_msg = f"ファイル処理エラー ({pdf_file.name}): {e}"
                self._logger.error(error_msg)
                
                # エラー結果を作成
                error_result = ProcessingResult(
                    status=ProcessingStatus.ERROR,
                    input_file=pdf_file,
                    output_directory=Path(),
                    split_files=[],
                    processing_time=0.0,
                    total_pages=0,
                    split_count=0,
                    errors=[error_msg],
                    warnings=[]
                )
                results.append(error_result)
        
        # 一括処理の結果サマリー
        success_count = sum(1 for r in results if r.is_success)
        self._logger.info(
            f"一括処理完了: {success_count}/{len(results)} ファイル成功"
        )
        
        return results
    
    def get_processing_statistics(self) -> Dict[str, Any]:
        """
        処理統計情報を取得する
        
        Returns:
            Dict[str, Any]: 統計情報
        """
        return {
            'current_status': self.current_status.value,
            'config_info': {
                'input_directory': str(self._config_manager.get_input_directory()),
                'output_directory': str(self._config_manager.get_output_directory()),
                'split_pattern': self._config_manager.get_split_marker_pattern()
            },
            'ocr_info': {
                'available': self._ocr_engine.is_available(),
                'languages': self._ocr_engine.get_available_languages()
            }
        }
    
    def close(self) -> None:
        """
        サービスを終了し、リソースを解放する
        
        全コンポーネントを適切に終了し、メモリリークを防ぎます。
        """
        with self._processing_lock:
            self._logger.info("PDFSplitterServiceを終了しています...")
            
            try:
                # OCRエンジンのクリーンアップ
                if hasattr(self, '_ocr_engine') and self._ocr_engine:
                    self._ocr_engine.close()
                    self._logger.debug("OCRエンジンを終了しました")
                
                # ログ管理のクリーンアップ
                if hasattr(self, '_logger_manager') and self._logger_manager:
                    self._logger_manager.close()
                
                self._current_status = ProcessingStatus.IDLE
                
            except Exception as e:
                # 終了処理でのエラーはログに記録するのみ
                if hasattr(self, '_logger'):
                    self._logger.warning(f"サービス終了時にエラーが発生しました: {e}")
    
    def __enter__(self):
        """コンテキストマネージャーの開始"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """コンテキストマネージャーの終了"""
        self.close()
    
    def __str__(self) -> str:
        """サービスの文字列表現を返す"""
        return (
            f"PDFSplitterService(\n"
            f"  status={self.current_status.value},\n"
            f"  config_loaded={hasattr(self, '_config_manager')},\n"
            f"  ocr_available={getattr(self._ocr_engine, 'is_available', lambda: False)()}\n"
            f")"
        )
    
    def __repr__(self) -> str:
        """サービスのデバッグ用文字列表現を返す"""
        return self.__str__()
