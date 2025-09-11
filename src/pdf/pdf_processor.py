"""
PDF分割プロセッサーモジュール - PDFProcessorクラス

このモジュールは大容量PDFファイルの効率的な分割処理を実装します。
分割マーカーベースの自動分割、OCR統合、メタデータ管理、
進捗追跡機能を提供し、企業レベルでの文書管理業務を支援します。

主な機能:
- 分割マーカーによる自動PDF分割
- 高度なテキスト抽出とOCR統合
- 詳細なメタデータ管理
- リアルタイム進捗追跡
- 包括的なエラーハンドリング
- 大容量ファイル対応の最適化

作成者: PDF分割アプリケーション開発チーム
バージョン: 1.0.0 - OCRResult修正版
作成日: 2025-09-11
最終更新: 2025-09-12 (OCRResult.text使用への修正)
"""

import re
import time
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any, Union
from dataclasses import dataclass
from enum import Enum
import threading

try:
    from pypdf import PdfReader, PdfWriter
    PYPDF_AVAILABLE = True
except ImportError:
    PdfReader = None
    PdfWriter = None
    PYPDF_AVAILABLE = False

from ..logging.logger_manager import LoggerManager
from ..config.config_manager import ConfigManager


class ProcessingStatus(Enum):
    """
    処理ステータスを管理する列挙型
    
    各段階での状態を明確に定義し、UI表示や
    進捗追跡、エラーハンドリングに使用されます。
    """
    idle = "idle"                    # 待機中
    initializing = "initializing"    # 初期化中
    scanning = "scanning"            # ページスキャン中
    analyzing = "analyzing"          # マーカー解析中
    splitting = "splitting"          # 分割処理中
    saving = "saving"               # ファイル保存中
    completed = "completed"         # 完了
    error = "error"                 # エラー
    cancelled = "cancelled"         # キャンセル


@dataclass
class PDFPageInfo:
    """
    PDFページの詳細情報を管理するデータクラス
    
    Attributes:
        page_number (int): ページ番号（1ベース）
        text_content (str): ページのテキスト内容
        rotation (int): ページの回転角度
        width (float): ページ幅
        height (float): ページ高さ
        has_images (bool): 画像を含むか
        has_annotations (bool): 注釈を含むか
        is_split_marker (bool): 分割マーカーページか
        split_filename (Optional[str]): 分割ファイル名
        split_group_id (Optional[int]): 分割グループID
    """
    page_number: int
    text_content: str = ""
    rotation: int = 0
    width: float = 0.0
    height: float = 0.0
    has_images: bool = False
    has_annotations: bool = False
    # 分割関連の属性
    is_split_marker: bool = False
    split_filename: Optional[str] = None
    split_group_id: Optional[int] = None
    
    def __post_init__(self):
        """初期化後の処理"""
        self.page_number = page_number
        self.text_content = text_content
        self.rotation = rotation
        self.width = width
        self.height = height
        self.has_images = has_images
        self.has_annotations = has_annotations
        # 分割関連の属性
        self.is_split_marker = is_split_marker
        self.split_filename = split_filename
        self.split_group_id = split_group_id
    
    def __str__(self) -> str:
        return (
            f"Page {self.page_number}: "
            f"{len(self.text_content)} chars, "
            f"{self.width}x{self.height}, "
            f"rotation={self.rotation}°"
        )
    
    def __repr__(self) -> str:
        return (
            f"PDFPageInfo(page_number={self.page_number}, "
            f"text_length={len(self.text_content)}, "
            f"dimensions=({self.width}, {self.height}), "
            f"rotation={self.rotation})"
        )


class PDFMetadata:
    """
    PDFメタデータを管理するクラス
    
    Attributes:
        title (Optional[str]): タイトル
        author (Optional[str]): 作成者
        subject (Optional[str]): 件名
        creator (Optional[str]): 作成アプリケーション
        producer (Optional[str]): 生成アプリケーション
        creation_date (Optional[str]): 作成日時
        modification_date (Optional[str]): 更新日時
        page_count (int): 総ページ数
        is_encrypted (bool): 暗号化されているか
        pdf_version (Optional[str]): PDFバージョン
    """
    
    def __init__(self):
        self.title: Optional[str] = None
        self.author: Optional[str] = None
        self.subject: Optional[str] = None
        self.creator: Optional[str] = None
        self.producer: Optional[str] = None
        self.creation_date: Optional[str] = None
        self.modification_date: Optional[str] = None
        self.page_count: int = 0
        self.is_encrypted: bool = False
        self.pdf_version: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """メタデータを辞書形式で返す"""
        return {
            'title': self.title,
            'author': self.author,
            'subject': self.subject,
            'creator': self.creator,
            'producer': self.producer,
            'creation_date': self.creation_date,
            'modification_date': self.modification_date,
            'page_count': self.page_count,
            'is_encrypted': self.is_encrypted,
            'pdf_version': self.pdf_version
        }


class ProgressCallback:
    """
    進捗コールバックを管理するクラス
    
    UIやログシステムに対して、処理の進捗状況を
    リアルタイムで通知するためのインターフェースを提供します。
    """
    
    def __init__(self):
        self._callbacks: List[callable] = []
        self._lock = threading.Lock()
    
    def add_callback(self, callback: callable) -> None:
        """コールバック関数を追加"""
        with self._lock:
            self._callbacks.append(callback)
    
    def remove_callback(self, callback: callable) -> None:
        """コールバック関数を削除"""
        with self._lock:
            if callback in self._callbacks:
                self._callbacks.remove(callback)
    
    def notify(self, current: int, total: int, message: str = "") -> None:
        """進捗を通知"""
        with self._lock:
            for callback in self._callbacks:
                try:
                    callback(current, total, message)
                except Exception as e:
                    # コールバックエラーは無視（ログだけ記録）
                    pass


class PDFProcessor:
    """
    PDF分割処理を管理するメインクラス
    
    大容量PDFファイルの効率的な分割処理を実装します。
    分割マーカーの検出、OCRとの統合、進捗追跡、
    エラーハンドリングなどの包括的な機能を提供します。
    
    使用例:
        processor = PDFProcessor("/path/to/large.pdf")
        results = processor.split_by_markers("@分割区切りページ:(.+)")
        
    Attributes:
        _file_path (Path): 処理対象PDFファイルのパス
        _reader (PdfReader): PDFリーダーオブジェクト
        _metadata (PDFMetadata): PDFメタデータ
        _pages (List[PDFPageInfo]): ページ情報のリスト
        _status (ProcessingStatus): 現在の処理ステータス
        _progress_callback (ProgressCallback): 進捗コールバック
        _logger (LoggerManager): ログ管理システム
    """
    
    def __init__(self, file_path: Union[str, Path]):
        """
        PDFProcessorを初期化
        
        Args:
            file_path: 処理対象PDFファイルのパス
        
        Raises:
            FileNotFoundError: ファイルが見つからない場合
            ValueError: PDFファイルではない場合
            Exception: PDFファイルが破損している場合
        """
        self._file_path = Path(file_path)
        self._reader: Optional[PdfReader] = None
        self._metadata = PDFMetadata()
        self._pages: List[PDFPageInfo] = []
        self._status = ProcessingStatus.idle
        self._progress_callback = ProgressCallback()
        self._status_lock = threading.Lock()
        
        # ロガーを初期化
        self._logger = LoggerManager("PDFProcessor")
        
        # ファイル存在確認
        if not self._file_path.exists():
            raise FileNotFoundError(f"PDFファイルが見つかりません: {self._file_path}")
        
        # PDFファイル拡張子確認
        if self._file_path.suffix.lower() != '.pdf':
            raise ValueError(f"PDFファイルではありません: {self._file_path}")
        
        # PDFリーダー初期化
        self._initialize_reader()
        
        self._logger.debug(f"PDFProcessor初期化完了: {len(self._reader.pages)}ページ")
    
    def _initialize_reader(self) -> None:
        """PDFリーダーを初期化"""
        if not PYPDF_AVAILABLE:
            raise ImportError("pypdfライブラリが利用できません")
        
        try:
            self._reader = PdfReader(str(self._file_path))
            self._extract_metadata()
            
        except Exception as e:
            raise Exception(f"PDFファイルの読み込みエラー: {e}")
    
    def _extract_metadata(self) -> None:
        """PDFメタデータを抽出"""
        if not self._reader:
            return
        
        try:
            metadata = self._reader.metadata
            if metadata:
                self._metadata.title = metadata.get('/Title')
                self._metadata.author = metadata.get('/Author')
                self._metadata.subject = metadata.get('/Subject')
                self._metadata.creator = metadata.get('/Creator')
                self._metadata.producer = metadata.get('/Producer')
                # 日付の処理（PDFの日付形式を考慮）
                if '/CreationDate' in metadata:
                    self._metadata.creation_date = str(metadata['/CreationDate'])
                if '/ModDate' in metadata:
                    self._metadata.modification_date = str(metadata['/ModDate'])
            
            self._metadata.page_count = len(self._reader.pages)
            self._metadata.is_encrypted = self._reader.is_encrypted
            
        except Exception as e:
            self._logger.warning(f"メタデータ抽出エラー: {e}")
    
    def _update_status(self, new_status: ProcessingStatus) -> None:
        """ステータスを更新"""
        with self._status_lock:
            old_status = self._status
            self._status = new_status
            self._logger.debug(f"ステータス更新: {old_status.value} → {new_status.value}")
    
    @property
    def status(self) -> ProcessingStatus:
        """現在のステータスを取得"""
        with self._status_lock:
            return self._status
    
    @property 
    def metadata(self) -> PDFMetadata:
        """PDFメタデータを取得"""
        return self._metadata
    
    @property
    def page_count(self) -> int:
        """総ページ数を取得"""
        return len(self._reader.pages) if self._reader else 0
    
    @property
    def file_path(self) -> Path:
        """ファイルパスを取得"""
        return self._file_path
    
    def extract_text_from_page(
        self, 
        page_number: int,
        extraction_mode: str = "layout"
    ) -> str:
        """
        指定ページからテキストを抽出
        
        Args:
            page_number: ページ番号（1ベース）
            extraction_mode: 抽出モード（"layout", "simple"）
        
        Returns:
            str: 抽出されたテキスト
        
        Raises:
            IndexError: ページ番号が範囲外の場合
            ValueError: 抽出モードが不正な場合
        """
        if not self._reader:
            raise RuntimeError("PDFリーダーが初期化されていません")
        
        if page_number < 1 or page_number > len(self._reader.pages):
            raise IndexError(f"ページ番号が範囲外です: {page_number}")
        
        if extraction_mode not in ["layout", "simple"]:
            raise ValueError(f"不正な抽出モード: {extraction_mode}")
        
        try:
            page = self._reader.pages[page_number - 1]
            
            if extraction_mode == "layout":
                # レイアウトを保持したテキスト抽出
                try:
                    text = page.extract_text(
                        extraction_mode="layout",
                        layout_mode_space_vertically=False,
                        layout_mode_scale_weight=1.0
                    )
                except TypeError:
                    # 古いpypdfバージョンでのフォールバック
                    text = page.extract_text()
            else:
                # シンプルなテキスト抽出
                text = page.extract_text()
            
            return text
            
        except Exception as e:
            self._logger.error(f"ページ {page_number} のテキスト抽出エラー: {e}")
            return ""
    
    def get_page_info(self, page_number: int) -> PDFPageInfo:
        """
        指定ページの詳細情報を取得
        
        Args:
            page_number: ページ番号（1ベース）
        
        Returns:
            PDFPageInfo: ページ情報
        
        Raises:
            IndexError: ページ番号が範囲外の場合
        """
        if not self._reader:
            raise RuntimeError("PDFリーダーが初期化されていません")
        
        if page_number < 1 or page_number > len(self._reader.pages):
            raise IndexError(f"ページ番号が範囲外です: {page_number}")
        
        try:
            page = self._reader.pages[page_number - 1]
            
            # ページの基本情報を取得
            mediabox = page.mediabox
            width = float(mediabox.width)
            height = float(mediabox.height)
            rotation = int(page.rotation) if page.rotation else 0
            
            # テキストコンテンツを抽出
            text_content = self.extract_text_from_page(page_number)
            
            # 画像の存在確認
            has_images = '/XObject' in page.get('/Resources', {})
            
            # 注釈の存在確認
            has_annotations = '/Annots' in page
            
            return PDFPageInfo(
                page_number=page_number,
                text_content=text_content,
                rotation=rotation,
                width=width,
                height=height,
                has_images=has_images,
                has_annotations=has_annotations
            )
            
        except Exception as e:
            self._logger.error(f"ページ {page_number} の情報取得エラー: {e}")
            # エラー時は最低限の情報で返す
            return PDFPageInfo(page_number=page_number)
    
    def scan_all_pages(self, force_rescan: bool = False) -> List[PDFPageInfo]:
        """
        全ページをスキャンして詳細情報を取得
        
        Args:
            force_rescan: 強制的に再スキャンするか
        
        Returns:
            List[PDFPageInfo]: 全ページの情報リスト
        """
        if self._pages and not force_rescan:
            return self._pages
        
        self._update_status(ProcessingStatus.scanning)
        
        try:
            total_pages = self.page_count
            self._pages = []
            
            for page_num in range(1, total_pages + 1):
                page_info = self.get_page_info(page_num)
                self._pages.append(page_info)
                
                # 進捗通知
                self._progress_callback.notify(
                    page_num, total_pages,
                    f"ページ {page_num}/{total_pages} をスキャン中..."
                )
            
            self._update_status(ProcessingStatus.idle)
            self._logger.info(f"PDF情報: {total_pages}ページ")
            
            return self._pages
            
        except Exception as e:
            self._update_status(ProcessingStatus.error)
            self._logger.error(f"ページスキャンエラー: {e}")
            raise
    
    def find_split_markers(self, pattern: str) -> List[Tuple[int, str]]:
        """
        分割マーカーを検索
        
        Args:
            pattern: 検索する正規表現パターン
        
        Returns:
            List[Tuple[int, str]]: (ページ番号, ファイル名) のリスト
        
        Raises:
            re.error: 正規表現パターンが不正な場合
        """
        self._update_status(ProcessingStatus.analyzing)
        
        try:
            compiled_pattern = re.compile(pattern, re.IGNORECASE | re.MULTILINE)
            markers = []
            
            # 全ページスキャンを実行
            if not self._pages:
                self.scan_all_pages()
            
            for page_info in self._pages:
                text = page_info.text_content
                match = compiled_pattern.search(text)
                
                if match:
                    # ファイル名を抽出（グループ1）
                    filename = match.group(1).strip() if match.groups() else "unknown"
                    markers.append((page_info.page_number, filename))
                    
                    # ページ情報を更新
                    page_info.is_split_marker = True
                    page_info.split_filename = filename
            
            self._update_status(ProcessingStatus.idle)
            self._logger.info(f"分割マーカーを {len(markers)} 個検出")
            
            return markers
            
        except re.error as e:
            self._update_status(ProcessingStatus.error)
            self._logger.error(f"正規表現パターンエラー: {e}")
            raise
        except Exception as e:
            self._update_status(ProcessingStatus.error)
            self._logger.error(f"分割マーカー検索エラー: {e}")
            raise
    
    def extract_text_from_range(
        self, 
        start_page: int, 
        end_page: int,
        include_page_numbers: bool = False
    ) -> str:
        """
        指定ページ範囲からテキストを抽出
        
        Args:
            start_page: 開始ページ（1ベース、含む）
            end_page: 終了ページ（1ベース、含む）
            include_page_numbers: ページ番号をテキストに含めるか
        
        Returns:
            str: 抽出されたテキスト
        
        Raises:
            IndexError: ページ範囲が不正な場合
        """
        if start_page < 1 or end_page > self.page_count or start_page > end_page:
            raise IndexError(f"不正なページ範囲: {start_page}-{end_page}")
        
        texts = []
        
        for page_num in range(start_page, end_page + 1):
            try:
                text = self.extract_text_from_page(page_num)
                
                if include_page_numbers:
                    texts.append(f"=== ページ {page_num} ===\n{text}")
                else:
                    texts.append(text)
                    
            except Exception as e:
                self._logger.warning(f"ページ {page_num} のテキスト抽出エラー: {e}")
                if include_page_numbers:
                    texts.append(f"=== ページ {page_num} ===\n[抽出エラー]")
        
        return "\n\n".join(texts)
    
    def search_text(
        self,
        search_pattern: str,
        case_sensitive: bool = False,
        whole_word: bool = False
    ) -> List[Tuple[int, str, int]]:
        """
        PDF全体からテキストを検索
        
        Args:
            search_pattern: 検索パターン
            case_sensitive: 大文字小文字を区別するか
            whole_word: 単語単位で検索するか
        
        Returns:
            List[Tuple[int, str, int]]: (ページ番号, マッチしたテキスト, 位置) のリスト
        """
        flags = 0 if case_sensitive else re.IGNORECASE
        
        if whole_word:
            pattern = rf"\b{re.escape(search_pattern)}\b"
        else:
            pattern = re.escape(search_pattern)
        
        compiled_pattern = re.compile(pattern, flags)
        results = []
        
        # 全ページスキャンを実行
        if not self._pages:
            self.scan_all_pages()
        
        for page_info in self._pages:
            text = page_info.text_content
            
            for match in compiled_pattern.finditer(text):
                results.append((
                    page_info.page_number,
                    match.group(),
                    match.start()
                ))
        
        return results
    
    def _generate_timestamp(self) -> str:
        """タイムスタンプを生成"""
        return datetime.now().strftime("%Y%m%d%H%M%S")
    
    def _handle_pages_before_first_marker(
        self, 
        first_marker_page: int,
        output_dir: Path
    ) -> Optional[Path]:
        """
        最初の分割マーカーより前のページを警告ファイルとして保存
        
        Args:
            first_marker_page: 最初の分割マーカーのページ番号
            output_dir: 出力ディレクトリ
        
        Returns:
            Optional[Path]: 作成された警告ファイルのパス（作成されなかった場合はNone）
        """
        if first_marker_page <= 1:
            # 最初のページが分割マーカーの場合は警告ファイル不要
            return None
        
        try:
            pages_before_marker = first_marker_page - 1
            
            # 警告メッセージを出力
            warning_msg = (
                f"警告: 最初の分割マーカー（ページ {first_marker_page}）より前に "
                f"{pages_before_marker} ページが存在します。これらのページを警告ファイルとして出力します。"
            )
            self._logger.warning(warning_msg)
            print(f"⚠️  {warning_msg}")
            
            # 警告ファイル名を生成
            timestamp = self._generate_timestamp()
            warning_filename = f"warning_{timestamp}.pdf"
            warning_path = output_dir / warning_filename
            
            # 警告ファイルを作成
            pages_written = self._split_page_range(1, pages_before_marker, warning_path)
            
            warning_completion_msg = (
                f"警告ファイル作成完了: {warning_filename} "
                f"(ページ 1-{pages_before_marker}, {pages_written}ページ)"
            )
            self._logger.warning(warning_completion_msg)
            print(f"⚠️  警告ファイル作成: {warning_filename} ({pages_written}ページ)")
            
            return warning_path
            
        except Exception as e:
            self._logger.error(f"警告ファイル作成エラー: {e}")
            return None
    
    def split_by_markers(
        self, 
        split_pattern: str, 
        output_dir: Union[str, Path],
        ocr_engine=None
    ) -> Dict[str, Any]:
        """
        分割マーカーに基づいてPDFを分割
        
        Args:
            split_pattern: 分割マーカーの正規表現パターン
            output_dir: 出力ディレクトリ
            ocr_engine: OCRエンジン（scanned PDFの場合）
        
        Returns:
            Dict[str, Any]: 分割結果の詳細情報
        
        Raises:
            ValueError: パターンが不正な場合
            FileNotFoundError: 出力ディレクトリが作成できない場合
        """
        self._update_status(ProcessingStatus.initializing)
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # 分割マーカーの検索（OCR使用の場合も含む）
        markers = self._find_markers_with_ocr(split_pattern, ocr_engine)
        
        if not markers:
            self._logger.warning("分割マーカーが検出されませんでした")
            self._update_status(ProcessingStatus.completed)
            return {
                'success': True,
                'total_splits': 0,
                'output_files': [],
                'warning_file': None,
                'message': '分割マーカーが見つかりませんでした'
            }
        
        self._update_status(ProcessingStatus.splitting)
        
        try:
            start_time = time.time()
            output_files = []
            warning_file = None
            
            # 最初の分割マーカーより前のページを警告ファイルとして処理
            first_marker_page = markers[0][0]
            warning_file = self._handle_pages_before_first_marker(first_marker_page, output_path)
            if warning_file:
                output_files.append({
                    'filename': warning_file.name,
                    'path': str(warning_file),
                    'page_range': f"1-{first_marker_page-1}",
                    'page_count': first_marker_page-1,
                    'type': 'warning'
                })
            
            # 各分割セクションを処理
            for i, (marker_page, filename) in enumerate(markers):
                # 分割の開始ページ（マーカーページの次のページ）
                actual_start_page = marker_page + 1
                
                # 終了ページを決定
                if i + 1 < len(markers):
                    # 次のマーカーの前のページまで
                    end_page = markers[i + 1][0] - 1
                else:
                    # 最後のセクションは最終ページまで
                    end_page = self.page_count
                
                # 有効なページ範囲かチェック
                if actual_start_page <= end_page:
                    # ファイル名を清潔化
                    clean_filename = self._sanitize_filename(filename)
                    if not clean_filename.endswith('.pdf'):
                        clean_filename += '.pdf'
                    
                    output_file_path = output_path / clean_filename
                    
                    # ページ範囲を分割
                    pages_written = self._split_page_range(
                        actual_start_page, end_page, output_file_path
                    )
                    
                    if pages_written > 0:
                        output_files.append({
                            'filename': clean_filename,
                            'path': str(output_file_path),
                            'page_range': f"{actual_start_page}-{end_page}",
                            'page_count': pages_written,
                            'type': 'split'
                        })
                        
                        self._logger.info(
                            f"分割完了: {clean_filename} "
                            f"(ページ {actual_start_page}-{end_page}, {pages_written}ページ)"
                        )
                else:
                    self._logger.warning(
                        f"無効なページ範囲をスキップ: {actual_start_page}-{end_page} "
                        f"(マーカー: {filename})"
                    )
            
            processing_time = time.time() - start_time
            
            self._update_status(ProcessingStatus.completed)
            self._logger.info(f"分割完了: {len(output_files)} ファイル作成")
            
            return {
                'success': True,
                'total_splits': len(markers),
                'output_files': output_files,
                'warning_file': str(warning_file) if warning_file else None,
                'processing_time': processing_time,
                'markers_found': markers,
                'message': f'{len(markers)}個の分割マーカーで{len(output_files)}ファイルを作成'
            }
            
        except Exception as e:
            self._update_status(ProcessingStatus.error)
            self._logger.error(f"分割処理エラー: {e}")
            raise
    
    def _find_markers_with_ocr(
        self, 
        split_pattern: str,
        ocr_engine=None
    ) -> List[Tuple[int, str]]:
        """
        通常のテキスト抽出とOCRを組み合わせて分割マーカーを検索する
        
        Args:
            split_pattern: 分割マーカーの正規表現パターン
            ocr_engine: OCRエンジン
        
        Returns:
            List[Tuple[int, str]]: (ページ番号, ファイル名) のリスト
        """
        pattern = re.compile(split_pattern, re.IGNORECASE | re.MULTILINE)
        markers = []
        
        for page_num in range(self.page_count):
            # 通常のテキスト抽出を試行
            text = page.extract_text()
            match = pattern.search(text)
            
            if match:
                filename = match.group(1).strip()
                markers.append((page_num + 1, filename))
                self._logger.debug(
                    f"テキスト抽出で分割マーカーを発見: ページ {page_num + 1}"
                )
            elif ocr_engine and len(text.strip()) < 10:
                # テキストが少ない場合はOCRを実行
                try:
                    ocr_result = ocr_engine.extract_text_from_pdf_page(
                        self._file_path, page_num
                    )
                    
                    if ocr_result.success:
                        ocr_match = pattern.search(ocr_result.text)
                        if ocr_match:
                            filename = ocr_match.group(1).strip()
                            markers.append((page_num + 1, filename))
                            self._logger.debug(
                                f"OCRで分割マーカーを発見: ページ {page_num + 1}"
                            )
                    else:
                        self._logger.debug(
                            f"ページ {page_num + 1} のOCR処理失敗: {ocr_result.error_message}"
                        )
                        
                except Exception as e:
                    self._logger.warning(
                        f"ページ {page_num + 1} のOCR処理でエラー: {e}"
                    )
        
        return markers
    
    def _split_page_range(
        self, 
        start_page: int, 
        end_page: int, 
        output_path: Path
    ) -> int:
        """
        指定されたページ範囲を新しいPDFファイルに分割する
        
        Args:
            start_page: 開始ページ（1ベース、含む）
            end_page: 終了ページ（1ベース、含む）
            output_path: 出力ファイルパス
        
        Returns:
            int: 書き込まれたページ数
        
        Raises:
            IndexError: ページ範囲が不正な場合
            IOError: ファイル書き込みエラーの場合
        """
        if not self._reader:
            raise RuntimeError("PDFリーダーが初期化されていません")
        
        if start_page < 1 or end_page > len(self._reader.pages) or start_page > end_page:
            raise IndexError(f"不正なページ範囲: {start_page}-{end_page}")
        
        try:
            writer = PdfWriter()
            pages_added = 0
            
            for page_num in range(start_page - 1, end_page):
                if page_num < len(self._reader.pages):
                    page = self._reader.pages[page_num]
                    writer.add_page(page)
                    pages_added += 1
            
            # ファイルに書き込み
            with open(output_path, 'wb') as output_file:
                writer.write(output_file)
            
            return pages_added
            
        except Exception as e:
            self._logger.error(f"ページ分割エラー ({start_page}-{end_page}): {e}")
            raise IOError(f"ファイル書き込みエラー: {e}")
    
    def _sanitize_filename(self, filename: str) -> str:
        """
        ファイル名を清潔化（不正文字を除去）
        
        Args:
            filename: 元のファイル名
        
        Returns:
            str: 清潔化されたファイル名
        """
        # Windowsで使用できない文字を置換
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # 連続するスペースやアンダースコアを単一に統一
        filename = re.sub(r'[_\s]+', '_', filename)
        
        # 先頭・末尾のスペースやアンダースコアを除去
        filename = filename.strip('_ ')
        
        # 空文字列の場合はデフォルト名を使用
        if not filename:
            filename = "unnamed_section"
        
        # 長すぎる場合は切り詰め
        if len(filename) > 200:
            filename = filename[:200]
        
        return filename
    
    def get_processing_summary(self) -> Dict[str, Any]:
        """
        処理サマリーを取得
        
        Returns:
            Dict[str, Any]: 処理サマリー情報
        """
        return {
            'file_path': str(self._file_path),
            'file_size': self._file_path.stat().st_size if self._file_path.exists() else 0,
            'page_count': self.page_count,
            'status': self._status.value,
            'metadata': self._metadata.to_dict(),
            'has_pages_info': len(self._pages) > 0,
            'pages_with_markers': sum(1 for p in self._pages if p.is_split_marker)
        }
    
    def export_text(
        self, 
        output_path: Union[str, Path],
        include_page_numbers: bool = True,
        page_range: Optional[Tuple[int, int]] = None
    ) -> None:
        """
        PDFの全テキストをファイルに出力
        
        Args:
            output_path: 出力ファイルパス
            include_page_numbers: ページ番号を含めるか
            page_range: 出力するページ範囲（start, end）のタプル
        
        Raises:
            IOError: ファイル書き込みエラーの場合
        """
        output_file_path = Path(output_path)
        
        if page_range:
            start_page, end_page = page_range
        else:
            start_page, end_page = 1, self.page_count
        
        try:
            with open(output_file_path, 'w', encoding='utf-8') as f:
                f.write(f"PDF Text Export: {self._file_path.name}\n")
                f.write(f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Page Range: {start_page}-{end_page}\n")
                f.write("=" * 80 + "\n\n")
                
                extracted_text = self.extract_text_from_range(
                    start_page, end_page, include_page_numbers
                )
                f.write(extracted_text)
            
            self._logger.info(f"テキストエクスポート完了: {output_file_path}")
            
        except Exception as e:
            self._logger.error(f"テキストエクスポートエラー: {e}")
            raise IOError(f"ファイル書き込みエラー: {e}")
    
    def close(self) -> None:
        """
        リソースを解放
        """
        try:
            self._reader = None
            self._pages.clear()
            self._progress_callback._callbacks.clear()
            self._update_status(ProcessingStatus.idle)
            self._logger.info("PDFProcessorリソースを解放しました")
            
        except Exception as e:
            self._logger.warning(f"リソース解放エラー: {e}")
    
    def __enter__(self):
        """with文のサポート"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """with文のサポート"""
        self.close()
    
    def __del__(self):
        """デストラクタ"""
        try:
            self.close()
        except:
            pass  # デストラクタでは例外を無視


# モジュールのエクスポート
__all__ = [
    'PDFProcessor',
    'PDFPageInfo', 
    'PDFMetadata',
    'ProcessingStatus',
    'ProgressCallback'
]