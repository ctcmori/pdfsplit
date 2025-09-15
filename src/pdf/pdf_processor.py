"""
PDF処理モジュール - PDFProcessorクラス

このモジュールはPDFファイルの読み込み、テキスト抽出、ページ操作などの
基本的なPDF処理機能を提供します。pypdfライブラリを使用して、
効率的でメモリセーフなPDF操作を実現します。

主な機能:
- PDFファイルの安全な読み込み
- ページごとのテキスト抽出
- 大きなファイルのメモリ効率処理
- 破損PDFファイルのエラーハンドリング
- メタデータの取得

作成者: PDF分割アプリケーション開発チーム
バージョン: 1.0.0
作成日: 2025-09-11
"""

import io
import re
import threading
from pathlib import Path
from typing import List, Dict, Any, Optional, Iterator, Union, Tuple
import weakref
import gc

from ..logging.logger_manager import LoggerManager

try:
    from pypdf import PdfReader, PdfWriter
    from pypdf.errors import (
        PdfReadError, 
        PyPdfError, 
        PdfReadWarning,
        DependencyError
    )
    PYPDF_AVAILABLE = True
except ImportError:
    # pypdfが利用できない場合のフォールバック
    PdfReader = None
    PdfWriter = None
    PdfReadError = Exception
    PyPdfError = Exception
    PdfReadWarning = Warning
    DependencyError = Exception
    PYPDF_AVAILABLE = False


class PDFProcessorError(Exception):
    """
    PDF処理関連のエラー
    
    PDF読み込み、処理、保存で発生するエラーを表します。
    """
    pass
    PyPdfError = Exception
    PdfReadWarning = Warning
    DependencyError = Exception
    PYPDF_AVAILABLE = False


class PDFProcessorError(Exception):
    """
    PDF処理に関するエラーを表すカスタム例外クラス
    
    PDFファイルの読み込み、テキスト抽出、ページ操作などで
    発生するエラーをハンドリングします。
    """
    pass


class PDFPageInfo:
    """
    PDFページの情報を管理するデータクラス
    
    Attributes:
        page_number (int): ページ番号（1から開始）
        text_content (str): ページのテキスト内容
        rotation (int): ページの回転角度
        width (float): ページ幅
        height (float): ページ高さ
        has_images (bool): 画像が含まれているか
        has_annotations (bool): 注釈が含まれているか
    """
    
    def __init__(
        self,
        page_number: int,
        text_content: str = "",
        rotation: int = 0,
        width: float = 0.0,
        height: float = 0.0,
        has_images: bool = False,
        has_annotations: bool = False,
        # 分割関連の属性
        is_split_marker: bool = False,
        split_filename: Optional[str] = None,
        split_group_id: Optional[int] = None
    ):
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
            "title": self.title,
            "author": self.author,
            "subject": self.subject,
            "creator": self.creator,
            "producer": self.producer,
            "creation_date": self.creation_date,
            "modification_date": self.modification_date,
            "page_count": self.page_count,
            "is_encrypted": self.is_encrypted,
            "pdf_version": self.pdf_version
        }
    
    def __str__(self) -> str:
        return f"PDF Metadata: {self.page_count} pages, version={self.pdf_version}"


class PDFProcessor:
    """
    PDF処理を行うメインクラス
    
    pypdfライブラリを使用してPDFファイルの読み込み、テキスト抽出、
    ページ操作などを行います。メモリ効率とエラーハンドリングを
    重視した設計になっています。
    
    Attributes:
        _file_path (Path): 処理対象のPDFファイルパス
        _reader (PdfReader): pypdf PdfReaderインスタンス
        _metadata (PDFMetadata): PDFメタデータ
        _lock (threading.RLock): スレッドセーフ用のロック
        _page_cache (Dict[int, PDFPageInfo]): ページ情報のキャッシュ
        _cache_enabled (bool): キャッシュの有効/無効
        _max_cache_size (int): キャッシュの最大サイズ
    """
    
    def __init__(
        self,
        file_path: Union[str, Path],
        password: Optional[str] = None,
        cache_enabled: bool = True,
        max_cache_size: int = 100
    ):
        """
        PDFProcessorを初期化する
        
        Args:
            file_path (Union[str, Path]): PDFファイルのパス
            password (Optional[str]): 暗号化されたPDFのパスワード
            cache_enabled (bool): ページ情報のキャッシュを有効にするか
            max_cache_size (int): キャッシュできるページ数の上限
            
        Raises:
            PDFProcessorError: PDFファイルの読み込みに失敗した場合
            FileNotFoundError: ファイルが存在しない場合
        """
        # pypdfの利用可能性チェック
        if not PYPDF_AVAILABLE:
            raise PDFProcessorError(
                "pypdfライブラリが利用できません。\n"
                "pip install pypdf でインストールしてください。"
            )
        
        # ファイルパスの正規化
        self._file_path = Path(file_path).resolve()
        
        # ロガーの初期化
        logger_manager = LoggerManager("PDFProcessor")
        self._logger = logger_manager.get_logger()
        
        # スレッドセーフ用のロック
        self._lock = threading.RLock()
        
        # キャッシュ設定
        self._cache_enabled = cache_enabled
        self._max_cache_size = max_cache_size
        self._page_cache: Dict[int, PDFPageInfo] = {}
        
        # 内部変数の初期化
        self._reader = None
        self._metadata = None
        self._password = password
        
        # PDFファイルの読み込み
        self._load_pdf()
        
        # メタデータの読み込み
        self._load_metadata()
    
    def _load_pdf(self) -> None:
        """
        PDFファイルを読み込む
        
        Raises:
            PDFProcessorError: PDFファイルの読み込みに失敗した場合
            FileNotFoundError: ファイルが存在しない場合
        """
        # ファイル存在確認
        if not self._file_path.exists():
            raise PDFProcessorError(f"PDFファイルが見つかりません: {self._file_path}")
        
        if not self._file_path.is_file():
            raise PDFProcessorError(f"指定されたパスはファイルではありません: {self._file_path}")
        
        try:
            with self._lock:
                # PDFファイルの読み込み
                self._reader = PdfReader(str(self._file_path))
                
                # 暗号化されている場合のパスワード処理
                if self._reader.is_encrypted:
                    if self._password is None:
                        raise PDFProcessorError(
                            f"PDFファイルが暗号化されています。パスワードを指定してください: {self._file_path}"
                        )
                    
                    # パスワードによる復号化
                    if not self._reader.decrypt(self._password):
                        raise PDFProcessorError(
                            f"PDFファイルのパスワードが正しくありません: {self._file_path}"
                        )
        
        except PdfReadError as e:
            raise PDFProcessorError(
                f"PDFファイルの読み込みに失敗しました（ファイル破損の可能性）: {self._file_path}\n"
                f"エラー: {e}"
            )
        except PyPdfError as e:
            raise PDFProcessorError(
                f"PDF処理エラーが発生しました: {self._file_path}\n"
                f"エラー: {e}"
            )
        except Exception as e:
            raise PDFProcessorError(
                f"予期しないエラーが発生しました: {self._file_path}\n"
                f"エラー: {e}"
            )
    
    def _load_metadata(self) -> None:
        """PDFメタデータを読み込む"""
        self._metadata = PDFMetadata()
        
        try:
            with self._lock:
                if self._reader is None:
                    return
                
                # 基本メタデータの読み込み
                self._metadata.page_count = len(self._reader.pages)
                self._metadata.is_encrypted = self._reader.is_encrypted
                
                # メタデータ情報の読み込み
                if hasattr(self._reader, 'metadata') and self._reader.metadata:
                    metadata = self._reader.metadata
                    
                    # 各フィールドの安全な取得（pypdfの辞書形式に対応）
                    self._metadata.title = self._safe_get_metadata(metadata, '/Title')
                    self._metadata.author = self._safe_get_metadata(metadata, '/Author')
                    self._metadata.subject = self._safe_get_metadata(metadata, '/Subject')
                    self._metadata.creator = self._safe_get_metadata(metadata, '/Creator')
                    self._metadata.producer = self._safe_get_metadata(metadata, '/Producer')
                    
                    # 日時の処理
                    self._metadata.creation_date = self._safe_get_metadata(metadata, '/CreationDate')
                    self._metadata.modification_date = self._safe_get_metadata(metadata, '/ModDate')
                    
                    # 日時が datetime オブジェクトの場合は文字列に変換
                    if hasattr(self._metadata.creation_date, 'isoformat'):
                        self._metadata.creation_date = self._metadata.creation_date.isoformat()
                    if hasattr(self._metadata.modification_date, 'isoformat'):
                        self._metadata.modification_date = self._metadata.modification_date.isoformat()
        
        except Exception as e:
            # メタデータ読み込みエラーは警告レベル（処理は継続）
            pass
    
    def _safe_get_metadata(self, metadata: Any, field: str) -> Optional[str]:
        """
        メタデータフィールドを安全に取得する
        
        Args:
            metadata: メタデータオブジェクト（辞書形式）
            field (str): フィールド名
            
        Returns:
            Optional[str]: フィールド値（取得できない場合はNone）
        """
        try:
            # 辞書形式でのアクセス
            if isinstance(metadata, dict) and field in metadata:
                value = metadata[field]
                if value is not None:
                    return str(value)
            
            # 属性形式でのアクセス（フォールバック）
            field_attr = field.lstrip('/').lower()
            value = getattr(metadata, field_attr, None)
            if value is not None:
                return str(value)
        except Exception:
            pass
        return None
    
    def _manage_cache(self) -> None:
        """キャッシュサイズを管理する"""
        if not self._cache_enabled:
            return
        
        # キャッシュサイズが上限を超えた場合、古いエントリを削除
        if len(self._page_cache) > self._max_cache_size:
            # 最初の方のページを削除（FIFO方式）
            pages_to_remove = len(self._page_cache) - self._max_cache_size
            for page_num in list(self._page_cache.keys())[:pages_to_remove]:
                del self._page_cache[page_num]

    def _normalize_page_number(self, page_number: int) -> int:
        """
        ページ番号を正規化する（0ベースを1ベースに変換）
        
        Args:
            page_number (int): 入力ページ番号（0ベースまたは1ベース）
            
        Returns:
            int: 正規化されたページ番号（1ベース）
            
        Raises:
            PDFProcessorError: 無効なページ番号の場合
        """
        if self._reader is None:
            raise PDFProcessorError("PDFファイルが読み込まれていません")
        
        total_pages = len(self._reader.pages)
        original_page_number = page_number
        
        # 0ベースの場合は1ベースに変換
        if page_number == 0 and total_pages > 0:
            page_number = 1
        
        # ページ番号の検証
        if not (1 <= page_number <= total_pages):
            raise PDFProcessorError(
                f"無効なページ番号: {original_page_number}\n"
                f"有効範囲: 0-{total_pages-1} (0ベース) または 1-{total_pages} (1ベース)"
            )
        
        return page_number
    
    def extract_text_from_page(
        self,
        page_number: int,
        extraction_mode: str = "simple",
        layout_mode_options: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        指定されたページからテキストを抽出する
        
        Args:
            page_number (int): ページ番号（0または1から開始、自動で正規化）
            extraction_mode (str): 抽出モード（"simple" または "layout"）
            layout_mode_options (Optional[Dict[str, Any]]): layoutモードのオプション
            
        Returns:
            str: 抽出されたテキスト
            
        Raises:
            PDFProcessorError: テキスト抽出に失敗した場合
            ValueError: 無効なページ番号が指定された場合
        """
        # ページ番号の正規化
        page_number = self._normalize_page_number(page_number)
        
        # ページインデックス（0から開始）
        page_index = page_number - 1
        
        # キャッシュチェック
        if self._cache_enabled and page_index in self._page_cache:
            cached_page = self._page_cache[page_index]
            if cached_page.text_content:
                return cached_page.text_content

        try:
            with self._lock:
                page = self._reader.pages[page_index]
                
                # 抽出モードに応じたテキスト抽出
                if extraction_mode == "layout":
                    # layoutモードの場合
                    layout_options = layout_mode_options or {}
                    
                    # デフォルトオプションの設定
                    default_options = {
                        "layout_mode_space_vertically": True,
                        "layout_mode_scale_weight": 1.0,
                        "layout_mode_strip_rotated": True
                    }
                    default_options.update(layout_options)
                    
                    text = page.extract_text(
                        extraction_mode="layout",
                        **default_options
                    )
                    self._logger.debug(f"ページ {page_number}: layoutモードでテキスト抽出")
                else:
                    # simpleモードの場合
                    text = page.extract_text()
                    self._logger.debug(f"ページ {page_number}: simpleモードでテキスト抽出")
                
                text = text.strip()
                text_length = len(text)
                
                # テキスト抽出結果をログ出力
                self._logger.info(f"ページ {page_number}: テキスト埋め込み抽出完了 ({text_length}文字)")
                if text_length > 0:
                    preview = text[:50].replace('\n', ' ').replace('\r', ' ')
                    if len(text) > 50:
                        preview += "..."
                    self._logger.debug(f"ページ {page_number}: テキストプレビュー: {preview}")
                else:
                    self._logger.debug(f"ページ {page_number}: 埋め込みテキストが見つかりません")
                
                # キャッシュに保存
                if self._cache_enabled:
                    if page_index not in self._page_cache:
                        # 新しいページ情報を作成
                        page_info = PDFPageInfo(
                            page_number=page_number,
                            text_content=text
                        )
                        self._page_cache[page_index] = page_info
                        
                        # キャッシュサイズ制限
                        if len(self._page_cache) > self._max_cache_size:
                            # 最も古いエントリを削除
                            oldest_key = min(self._page_cache.keys())
                            del self._page_cache[oldest_key]
                    else:
                        # 既存のページ情報のテキストを更新
                        self._page_cache[page_index].text_content = text
                
                return text
        
        except Exception as e:
            raise PDFProcessorError(
                f"ページ {page_number} からのテキスト抽出に失敗しました: {self._file_path}\n"
                f"エラー: {e}"
            )
    
    def get_page_info(self, page_number: int, use_cache: bool = True) -> PDFPageInfo:
        """
        指定されたページの詳細情報を取得する
        
        Args:
            page_number (int): ページ番号（0または1から開始、自動で正規化）
            use_cache (bool): キャッシュを使用するか
            
        Returns:
            PDFPageInfo: ページ情報
            
        Raises:
            PDFProcessorError: ページ情報の取得に失敗した場合
            ValueError: 無効なページ番号が指定された場合
        """
        # ページ番号の正規化
        page_number = self._normalize_page_number(page_number)
        
        # キャッシュの確認
        if use_cache and self._cache_enabled and page_number in self._page_cache:
            return self._page_cache[page_number]
        
        try:
            with self._lock:
                # ページインデックス（0から開始）
                page_index = page_number - 1
                page = self._reader.pages[page_index]
                
                # テキスト内容の抽出
                text_content = self.extract_text_from_page(page_number)
                
                # ページ情報の取得
                mediabox = page.mediabox
                width = float(mediabox.width)
                height = float(mediabox.height)
                rotation = int(page.rotation) if hasattr(page, 'rotation') else 0
                
                # 画像の存在確認
                has_images = False
                try:
                    if hasattr(page, 'images') and len(page.images) > 0:
                        has_images = True
                except Exception:
                    # 画像チェックでエラーが発生した場合は無視
                    pass
                
                # 注釈の存在確認
                has_annotations = False
                try:
                    if "/Annots" in page and len(page["/Annots"]) > 0:
                        has_annotations = True
                except Exception:
                    # 注釈チェックでエラーが発生した場合は無視
                    pass
                
                # ページ情報オブジェクトの作成
                page_info = PDFPageInfo(
                    page_number=page_number,
                    text_content=text_content,
                    rotation=rotation,
                    width=width,
                    height=height,
                    has_images=has_images,
                    has_annotations=has_annotations
                )
                
                # キャッシュに保存
                if self._cache_enabled:
                    self._page_cache[page_number] = page_info
                    self._manage_cache()
                
                return page_info
        
        except Exception as e:
            if isinstance(e, (PDFProcessorError, ValueError)):
                raise
            else:
                raise PDFProcessorError(
                    f"ページ {page_number} の情報取得に失敗しました: {self._file_path}\n"
                    f"エラー: {e}"
                )
    
    def extract_all_text(
        self,
        extraction_mode: str = "simple",
        layout_mode_options: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[callable] = None
    ) -> List[str]:
        """
        全ページからテキストを抽出する
        
        Args:
            extraction_mode (str): 抽出モード（"simple" または "layout"）
            layout_mode_options (Optional[Dict[str, Any]]): layoutモードのオプション
            progress_callback (Optional[callable]): 進捗コールバック関数
            
        Returns:
            List[str]: ページごとのテキストリスト
            
        Raises:
            PDFProcessorError: テキスト抽出に失敗した場合
        """
        if self._reader is None:
            raise PDFProcessorError("PDFファイルが読み込まれていません")
        
        total_pages = len(self._reader.pages)
        extracted_texts = []
        
        try:
            for page_num in range(1, total_pages + 1):
                # プログレス通知
                if progress_callback:
                    try:
                        progress_callback(page_num, total_pages)
                    except Exception:
                        pass  # コールバック関数のエラーは無視
                
                # ページからテキストを抽出
                text = self.extract_text_from_page(
                    page_num, 
                    extraction_mode, 
                    layout_mode_options
                )
                extracted_texts.append(text)
                
                # 大きなファイルの場合のメモリ管理
                if page_num % 50 == 0:  # 50ページごとにガベージコレクション
                    gc.collect()
            
            return extracted_texts
        
        except Exception as e:
            if isinstance(e, PDFProcessorError):
                raise
            else:
                raise PDFProcessorError(
                    f"全テキスト抽出中にエラーが発生しました: {self._file_path}\n"
                    f"エラー: {e}"
                )
    
    def search_text_in_pages(
        self,
        search_text: str,
        case_sensitive: bool = False,
        whole_word: bool = False
    ) -> List[Tuple[int, str]]:
        """
        全ページから指定されたテキストを検索する
        
        Args:
            search_text (str): 検索するテキスト
            case_sensitive (bool): 大文字小文字を区別するか
            whole_word (bool): 完全な単語として検索するか
            
        Returns:
            List[Tuple[int, str]]: (ページ番号, マッチしたテキスト行) のリスト
            
        Raises:
            PDFProcessorError: 検索処理に失敗した場合
        """
        if not search_text:
            return []
        
        results = []
        
        try:
            # 検索テキストの準備
            search_target = search_text if case_sensitive else search_text.lower()
            
            for page_num in range(1, self.get_page_count() + 1):
                page_text = self.extract_text_from_page(page_num)
                
                # ケース処理
                compare_text = page_text if case_sensitive else page_text.lower()
                
                # 行ごとに検索
                for line in compare_text.split('\n'):
                    line = line.strip()
                    if not line:
                        continue
                    
                    if whole_word:
                        # 完全単語マッチ
                        import re
                        pattern = r'\b' + re.escape(search_target) + r'\b'
                        if re.search(pattern, line):
                            results.append((page_num, line))
                    else:
                        # 部分マッチ
                        if search_target in line:
                            results.append((page_num, line))
            
            return results
        
        except Exception as e:
            raise PDFProcessorError(
                f"テキスト検索中にエラーが発生しました: {self._file_path}\n"
                f"検索テキスト: {search_text}\n"
                f"エラー: {e}"
            )
    
    def get_pages_iterator(self) -> Iterator[Tuple[int, PDFPageInfo]]:
        """
        ページ情報のイテレータを取得する
        
        大きなPDFファイルでもメモリ効率的に処理できます。
        
        Yields:
            Tuple[int, PDFPageInfo]: (ページ番号, ページ情報)
            
        Raises:
            PDFProcessorError: イテレータの作成に失敗した場合
        """
        if self._reader is None:
            raise PDFProcessorError("PDFファイルが読み込まれていません")
        
        try:
            for page_num in range(1, len(self._reader.pages) + 1):
                yield page_num, self.get_page_info(page_num)
        
        except Exception as e:
            raise PDFProcessorError(
                f"ページイテレータでエラーが発生しました: {self._file_path}\n"
                f"エラー: {e}"
            )
    
    # プロパティアクセサー
    
    @property
    def file_path(self) -> Path:
        """ファイルパスを取得する"""
        return self._file_path
    
    @property
    def metadata(self) -> PDFMetadata:
        """メタデータを取得する"""
        return self._metadata
    
    def get_page_count(self) -> int:
        """総ページ数を取得する"""
        if self._reader is None:
            return 0
        return len(self._reader.pages)
    
    def is_encrypted(self) -> bool:
        """PDFが暗号化されているかどうかを確認する"""
        if self._reader is None:
            return False
        return self._reader.is_encrypted
    
    def get_file_size(self) -> int:
        """ファイルサイズを取得する（バイト単位）"""
        try:
            return self._file_path.stat().st_size
        except Exception:
            return 0

    def get_metadata(self) -> PDFMetadata:
        """
        PDFのメタデータを取得する（テスト互換性のため）
        
        Returns:
            PDFMetadata: PDFメタデータ
        """
        return self.metadata
    
    def clear_cache(self) -> None:
        """ページ情報のキャッシュをクリアする"""
        with self._lock:
            self._page_cache.clear()
            gc.collect()
    
    def set_cache_enabled(self, enabled: bool) -> None:
        """キャッシュの有効/無効を設定する"""
        with self._lock:
            self._cache_enabled = enabled
            if not enabled:
                self.clear_cache()
    
    def get_cache_info(self) -> Dict[str, Any]:
        """キャッシュ情報を取得する"""
        return {
            "enabled": self._cache_enabled,
            "max_size": self._max_cache_size,
            "current_size": len(self._page_cache),
            "cached_pages": list(self._page_cache.keys())
        }
    
    # コンテキストマネージャー対応
    
    def __enter__(self):
        """コンテキストマネージャーの開始"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """コンテキストマネージャーの終了"""
        self.close()
    
    def close(self) -> None:
        """
        PDFProcessorを終了し、リソースを解放する
        
        メモリリークを防ぐため、適切にリソースを解放します。
        """
        with self._lock:
            # キャッシュのクリア
            self.clear_cache()
            
            # readerの参照を削除
            self._reader = None
            self._metadata = None
            
            # ガベージコレクション
            gc.collect()
    
    def __str__(self) -> str:
        """PDFProcessorの文字列表現を返す"""
        return (
            f"PDFProcessor(\n"
            f"  file={self._file_path.name},\n"
            f"  pages={self.get_page_count()},\n"
            f"  encrypted={self.is_encrypted()},\n"
            f"  cache_enabled={self._cache_enabled}\n"
            f")"
        )
    
    def __repr__(self) -> str:
        """PDFProcessorのデバッグ用文字列表現を返す"""
        return self.__str__()
    
    def find_split_markers(self, split_pattern: str = r"@分割区切りページ:(.+)") -> List[Tuple[int, str]]:
        """
        PDFから分割マーカーを検索する
        
        Args:
            split_pattern (str): 分割マーカーの正規表現パターン
                              デフォルトは "@分割区切りページ:(.+)"
        
        Returns:
            List[Tuple[int, str]]: (ページ番号, ファイル名)のタプルのリスト
        
        Raises:
            PDFProcessorError: PDF読み込みエラーまたは処理エラー
        """
        import re
        
        if not self._reader:
            raise PDFProcessorError("PDFファイルが読み込まれていません")
        
        markers = []
        pattern = re.compile(split_pattern)
        
        try:
            for page_num in range(len(self._reader.pages)):
                page = self._reader.pages[page_num]
                text = page.extract_text()
                
                # マーカーを検索
                match = pattern.search(text)
                if match:
                    filename = match.group(1).strip()
                    markers.append((page_num + 1, filename))  # 1ベースのページ番号
                    
                    # ログ出力
                    self._logger.debug(
                        f"分割マーカーを発見: ページ {page_num + 1}, ファイル名: {filename}"
                    )
            
            self._logger.info(f"分割マーカーを {len(markers)} 個発見しました")
            return markers
            
        except Exception as e:
            self._logger.error(f"分割マーカー検索中にエラーが発生しました: {e}")
            raise PDFProcessorError(f"分割マーカー検索エラー: {e}")
    
    def split_pdf_by_markers(
        self, 
        output_dir: Path, 
        split_pattern: str = r"@分割区切りページ:(.+)",
        ocr_engine=None
    ) -> List[Tuple[str, int]]:
        """
        分割マーカーに基づいてPDFを分割する
        
        Args:
            output_dir (Path): 出力ディレクトリ
            split_pattern (str): 分割マーカーの正規表現パターン
            ocr_engine: OCRエンジン（scanned PDFの場合）
        
        Returns:
            List[Tuple[str, int]]: (出力ファイル名, ページ数)のタプルのリスト
        
        Raises:
            PDFProcessorError: PDF処理エラー
        """
        if not self._reader:
            raise PDFProcessorError("PDFファイルが読み込まれていません")
        
        # 出力ディレクトリの作成
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 分割マーカーの検索（OCR使用の場合も含む）
        markers = self._find_markers_with_ocr(split_pattern, ocr_engine)
        
        if not markers:
            self._logger.warning("分割マーカーが見つかりませんでした")
            return []
        
        created_files = []
        total_pages = len(self._reader.pages)
        
        try:
            # 最初の分割マーカー前のページをチェック
            if markers and markers[0][0] > 1:
                first_marker_page = markers[0][0]
                self._handle_pages_before_first_marker(
                    first_marker_page, output_dir, created_files
                )
            
            for i, (start_page, filename) in enumerate(markers):
                # 分割マーカーのページの次のページから開始
                actual_start_page = start_page + 1
                
                # 次のマーカーまでの範囲を決定
                if i + 1 < len(markers):
                    end_page = markers[i + 1][0]  # 次のマーカーのページまで（マーカーページは除く）
                else:
                    end_page = total_pages
                
                # 有効なページ範囲があるかチェック
                if actual_start_page > total_pages:
                    self._logger.warning(
                        f"分割マーカー後にページがありません: {filename}"
                    )
                    continue
                
                # ファイル名のサニタイズ
                from ..file.file_manager import FileManager
                file_manager = FileManager()
                safe_filename = file_manager.sanitize_filename(filename)
                
                if not safe_filename.endswith('.pdf'):
                    safe_filename += '.pdf'
                
                output_path = output_dir / safe_filename
                
                # ページ範囲の分割実行
                pages_written = self._split_page_range(
                    actual_start_page, end_page, output_path
                )
                
                created_files.append((safe_filename, pages_written))
                
                self._logger.info(
                    f"分割完了: {safe_filename} "
                    f"(ページ {actual_start_page}-{end_page}, {pages_written}ページ)"
                )
            
            return created_files
            
        except Exception as e:
            self._logger.error(f"PDF分割中にエラーが発生しました: {e}")
            raise PDFProcessorError(f"PDF分割エラー: {e}")
    
    def _find_markers_with_ocr(
        self, 
        split_pattern: str, 
        ocr_engine=None
    ) -> List[Tuple[int, str]]:
        """
        通常のテキスト抽出とOCRを組み合わせて分割マーカーを検索する
        
        Args:
            split_pattern (str): 分割マーカーの正規表現パターン
            ocr_engine: OCRエンジン（EnhancedOCREngine または従来のOCREngine）
        
        Returns:
            List[Tuple[int, str]]: (ページ番号, ファイル名)のタプルのリスト
        """
        import re
        
        markers = []
        pattern = re.compile(split_pattern)
        
        for page_num in range(len(self._reader.pages)):
            page = self._reader.pages[page_num]
            
            # 通常のテキスト抽出を試行
            text = page.extract_text()
            match = pattern.search(text)
            
            # テキスト抽出方法をログ出力
            text_length = len(text.strip())
            self._logger.info(f"ページ {page_num + 1}: テキスト埋め込み抽出 ({text_length}文字)")
            print(f"📄 ページ {page_num + 1}: テキスト埋め込み抽出 ({text_length}文字)")
            
            if match:
                filename = match.group(1).strip()
                markers.append((page_num + 1, filename))
                self._logger.debug(
                    f"テキスト抽出で分割マーカーを発見: ページ {page_num + 1}"
                )
                print(f"✅ テキスト埋め込みで分割マーカー発見: ページ {page_num + 1} -> {filename}")
            elif ocr_engine and text_length < 10:
                # テキストが少ない場合はOCRを実行
                self._logger.info(f"ページ {page_num + 1}: OCR処理を開始 (埋め込みテキストが不十分: {text_length}文字)")
                print(f"🔍 ページ {page_num + 1}: OCR処理を開始 (埋め込みテキストが不十分)")
                
                try:
                    # EnhancedOCREngineかどうかを判定
                    is_enhanced_engine = hasattr(ocr_engine, 'extract_text_from_image') and \
                                       hasattr(ocr_engine, 'enhanced_features_enabled')
                    
                    if is_enhanced_engine:
                        # EnhancedOCREngineの場合は拡張機能を活用
                        self._logger.info(f"ページ {page_num + 1}: EnhancedOCREngine使用")
                        print(f"🚀 ページ {page_num + 1}: EnhancedOCREngine使用")
                        
                        ocr_result = ocr_engine.extract_text_from_pdf_page(
                            self._file_path, page_num
                        )
                    else:
                        # 従来のOCREngineの場合
                        self._logger.info(f"ページ {page_num + 1}: 標準OCREngine使用")
                        print(f"🔧 ページ {page_num + 1}: 標準OCREngine使用")
                        
                        ocr_result = ocr_engine.extract_text_from_pdf_page(
                            self._file_path, page_num
                        )
                    
                    if ocr_result.success:
                        ocr_text_length = len(ocr_result.text.strip())
                        confidence_info = f", 信頼度: {ocr_result.confidence:.1f}%" if hasattr(ocr_result, 'confidence') else ""
                        
                        self._logger.info(f"ページ {page_num + 1}: OCR処理完了 ({ocr_text_length}文字{confidence_info})")
                        print(f"🔍 ページ {page_num + 1}: OCR処理完了 ({ocr_text_length}文字{confidence_info})")
                        
                        # OCR結果のテキスト内容をデバッグ出力
                        ocr_text_preview = ocr_result.text.strip()[:100].replace('\n', '\\n')
                        self._logger.debug(f"ページ {page_num + 1}: OCR抽出テキスト: {ocr_text_preview}")
                        print(f"📝 ページ {page_num + 1}: OCR抽出テキスト: {ocr_text_preview}")
                        
                        # OCR結果の全文も詳細ログに出力（デバッグ用）
                        full_ocr_text = ocr_result.text.strip()
                        self._logger.debug(f"ページ {page_num + 1}: OCR完全テキスト: {full_ocr_text}")
                        
                        ocr_match = pattern.search(ocr_result.text)
                        if ocr_match:
                            filename = ocr_match.group(1).strip()
                            markers.append((page_num + 1, filename))
                            self._logger.debug(
                                f"OCRで分割マーカーを発見: ページ {page_num + 1}"
                            )
                            print(f"✅ OCRで分割マーカー発見: ページ {page_num + 1} -> {filename}")
                        else:
                            # パターンマッチングが失敗した場合の詳細ログ
                            self._logger.debug(f"ページ {page_num + 1}: 分割パターン '{split_pattern}' がマッチしませんでした")
                            print(f"🔍 ページ {page_num + 1}: パターン '{split_pattern}' にマッチしませんでした")
                            
                            # EnhancedOCREngineの場合、設定から代替パターンを取得
                            if is_enhanced_engine and hasattr(ocr_engine, 'config_manager'):
                                alternative_patterns = []
                                
                                # 設定から代替パターンを取得
                                config_patterns = ocr_engine.config_manager.ocr.custom_alternative_patterns
                                if config_patterns:
                                    alternative_patterns.extend(config_patterns)
                                    self._logger.info(f"ページ {page_num + 1}: 設定から{len(config_patterns)}個の代替パターンを取得")
                                
                                # 従来の代替パターン生成も併用
                                legacy_patterns = self._generate_alternative_patterns(split_pattern)
                                alternative_patterns.extend(legacy_patterns)
                                
                                # 重複を除去
                                alternative_patterns = list(dict.fromkeys(alternative_patterns))
                                
                                self._logger.info(f"ページ {page_num + 1}: 合計{len(alternative_patterns)}個の代替パターンでマッチングを試行")
                                print(f"🔄 ページ {page_num + 1}: {len(alternative_patterns)}個の代替パターンで試行")
                            else:
                                # 従来のOCRエンジンまたは代替パターン機能がない場合
                                alternative_patterns = self._generate_alternative_patterns(split_pattern)
                            
                            # 代替パターンでマッチング試行
                            for alt_pattern in alternative_patterns:
                                alt_match = re.search(alt_pattern, ocr_result.text)
                                if alt_match:
                                    filename = alt_match.group(1).strip()
                                    markers.append((page_num + 1, filename))
                                    self._logger.info(f"代替パターンで分割マーカーを発見: ページ {page_num + 1}, パターン: {alt_pattern}")
                                    print(f"✅ 代替パターンで分割マーカー発見: ページ {page_num + 1} -> {filename}")
                                    break
                    else:
                        error_msg = ocr_result.error_message if hasattr(ocr_result, 'error_message') else "不明なエラー"
                        self._logger.debug(
                            f"ページ {page_num + 1} のOCR処理失敗: {error_msg}"
                        )
                        print(f"❌ ページ {page_num + 1}: OCR処理失敗 - {error_msg}")
                        
                except Exception as e:
                    self._logger.warning(
                        f"ページ {page_num + 1} のOCR処理でエラー: {e}"
                    )
                    print(f"❌ ページ {page_num + 1}: OCR処理エラー - {e}")
            else:
                if not ocr_engine:
                    print(f"ℹ️  ページ {page_num + 1}: OCRエンジンが利用できません")
                else:
                    print(f"ℹ️  ページ {page_num + 1}: 十分なテキストが埋め込まれているためOCRをスキップ")
        
        return markers
    
    def _generate_alternative_patterns(self, original_pattern: str) -> List[str]:
        """
        元のパターンからOCR誤認識に対応する代替パターンを生成する
        
        Args:
            original_pattern (str): 元の分割パターン
            
        Returns:
            List[str]: 代替パターンのリスト
        """
        try:
            # 正規表現パターンから実際のテキスト部分を抽出
            # 例: "@分割区切りページ:(.+)" -> "@分割区切りページ:"
            base_pattern = original_pattern.split('(')[0] if '(' in original_pattern else original_pattern
            
            # キャプチャグループ部分を取得
            capture_group = r'(.+)'
            if '(' in original_pattern:
                capture_part = original_pattern[original_pattern.find('('):]
                capture_group = capture_part if capture_part else r'(.+)'
            
            alternative_patterns = []
            
            # 1. スペース対応版（元パターンにスペース許容を追加）
            if '[:\\s]*' not in base_pattern:
                space_tolerant = base_pattern.replace(':', r'[:\s]*') + capture_group
                alternative_patterns.append(space_tolerant)
            
            # 2. 最初の文字が記号の場合、文字クラス版を生成
            if base_pattern and base_pattern[0] in '@#*%&!':
                first_char = base_pattern[0]
                # 全角・半角・類似記号に対応
                char_alternatives = {
                    '@': r'[@＠]',
                    '#': r'[#＃]',
                    '*': r'[*＊]',
                    '%': r'[%％]',
                    '&': r'[&＆]',
                    '!': r'[!！]'
                }
                if first_char in char_alternatives:
                    char_class_pattern = char_alternatives[first_char] + base_pattern[1:] + capture_group
                    alternative_patterns.append(char_class_pattern)
            
            # 3. 最初の文字を省略（記号が認識されない場合）
            if base_pattern:
                # 最初の記号文字を削除
                if base_pattern[0] in '@#*%&!':
                    no_symbol_pattern = r'.*' + base_pattern[1:] + capture_group
                    alternative_patterns.append(no_symbol_pattern)
                else:
                    # 最初の文字が記号でない場合は、前方一致を緩和
                    loose_pattern = r'.*' + base_pattern + capture_group
                    alternative_patterns.append(loose_pattern)
            
            # 4. 文字間スペース対応（文字の間にスペースが入る場合）
            if len(base_pattern) > 3:  # 短すぎるパターンは除外
                spaced_pattern = r'.*'
                for char in base_pattern:
                    if char not in r'\[](){}.*+?^$|':  # 正規表現特殊文字は除外
                        spaced_pattern += re.escape(char) + r'.*?'
                spaced_pattern += capture_group
                alternative_patterns.append(spaced_pattern)
            
            # 重複を除去
            alternative_patterns = list(dict.fromkeys(alternative_patterns))
            
            self._logger.debug(f"生成された代替パターン: {alternative_patterns}")
            
            return alternative_patterns
            
        except Exception as e:
            self._logger.warning(f"代替パターン生成エラー: {e}")
            # フォールバック: 汎用的な代替パターン
            return [r'.*(.+)']
    
    def _split_page_range(
        self, 
        start_page: int, 
        end_page: int, 
        output_path: Path
    ) -> int:
        """
        指定されたページ範囲を新しいPDFファイルに分割する
        
        Args:
            start_page (int): 開始ページ（1ベース）
            end_page (int): 終了ページ（1ベース、inclusive）
            output_path (Path): 出力ファイルパス
        
        Returns:
            int: 書き込まれたページ数
        
        Raises:
            PDFProcessorError: ページ分割エラー
        """
        try:
            writer = PdfWriter()
            pages_written = 0
            
            # ページ範囲の調整（0ベースに変換）
            start_idx = max(0, start_page - 1)
            end_idx = min(len(self._reader.pages), end_page)
            
            # ページをwriterに追加
            for page_idx in range(start_idx, end_idx):
                page = self._reader.pages[page_idx]
                writer.add_page(page)
                pages_written += 1
            
            # ファイルに書き出し
            with open(output_path, 'wb') as output_file:
                writer.write(output_file)
            
            self._logger.debug(
                f"ページ範囲 {start_page}-{end_page} を {output_path} に書き出し完了"
            )
            
            return pages_written
            
        except Exception as e:
            self._logger.error(
                f"ページ範囲 {start_page}-{end_page} の分割でエラー: {e}"
            )
            raise PDFProcessorError(f"ページ分割エラー: {e}")
    
    def get_split_preview(
        self, 
        split_pattern: str = r"@分割区切りページ:(.+)",
        ocr_engine=None
    ) -> List[Dict[str, Any]]:
        """
        分割プレビュー情報を取得する
        
        Args:
            split_pattern (str): 分割マーカーの正規表現パターン
            ocr_engine: OCRエンジン
        
        Returns:
            List[Dict[str, Any]]: 分割プレビュー情報のリスト
        """
        if not self._reader:
            raise PDFProcessorError("PDFファイルが読み込まれていません")
        
        markers = self._find_markers_with_ocr(split_pattern, ocr_engine)
        total_pages = len(self._reader.pages)
        
        preview = []
        
        for i, (start_page, filename) in enumerate(markers):
            # 次のマーカーまでの範囲を決定
            if i + 1 < len(markers):
                end_page = markers[i + 1][0] - 1
            else:
                end_page = total_pages
            
            page_count = end_page - start_page + 1
            
            preview.append({
                'filename': filename,
                'start_page': start_page,
                'end_page': end_page,
                'page_count': page_count,
                'size_estimate_mb': page_count * 0.5  # 概算サイズ
            })
        
            
        return preview
    
    def _handle_pages_before_first_marker(
        self, 
        first_marker_page: int, 
        output_dir: Path, 
        created_files: List[Tuple[str, int]]
    ) -> None:
        """
        最初の分割マーカー前のページを警告付きで出力する
        
        Args:
            first_marker_page (int): 最初の分割マーカーのページ番号
            output_dir (Path): 出力ディレクトリ
            created_files (List): 作成されたファイルのリスト
        """
        from datetime import datetime
        
        # 警告メッセージをログとコンソールに出力
        warning_msg = (
            f"警告: 最初の分割マーカー（ページ {first_marker_page}）より前に "
            f"{first_marker_page - 1} ページが存在します。これらのページを警告ファイルとして出力します。"
        )
        self._logger.warning(warning_msg)
        print(f"⚠️  {warning_msg}")
        
        # タイムスタンプ付きファイル名を生成
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        warning_filename = f"warning_{timestamp}.pdf"
        warning_path = output_dir / warning_filename
        
        try:
            # 最初のマーカー前のページを出力
            pages_written = self._split_page_range(
                1, first_marker_page - 1, warning_path
            )
            
            created_files.append((warning_filename, pages_written))
            
            self._logger.warning(
                f"警告ファイル作成完了: {warning_filename} "
                f"(ページ 1-{first_marker_page - 1}, {pages_written}ページ)"
            )
            print(f"⚠️  警告ファイル作成: {warning_filename} ({pages_written}ページ)")
            
        except Exception as e:
            error_msg = f"警告ファイルの作成でエラーが発生しました: {e}"
            self._logger.error(error_msg)
            print(f"❌ {error_msg}")
            raise PDFProcessorError(error_msg)