"""
OCRエンジンモジュール - OCREngineクラス

このモジュールは画像からのテキスト抽出（OCR）機能を提供します。
Tesseract OCRエンジンとPillowライブラリを使用して、
スキャン画像やPDFからの高精度テキスト認識を実現します。

主な機能:
- Tesseract OCRエンジンによるテキスト抽出
- 画像前処理による認識精度向上
- 日本語・英語の多言語対応
- 大量画像の効率的処理
- 設定可能なOCRパラメータ

作成者: PDF分割アプリケーション開発チーム
バージョン: 1.0.0
作成日: 2025-09-11
"""

import io
import threading
import time
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple, Union
from dataclasses import dataclass, field
import numpy as np

try:
    import pytesseract
    from pytesseract import Output
    PYTESSERACT_AVAILABLE = True
except ImportError:
    pytesseract = None
    Output = None
    PYTESSERACT_AVAILABLE = False

try:
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    PIL_AVAILABLE = True
except ImportError:
    Image = None
    ImageEnhance = None
    ImageFilter = None
    ImageOps = None
    PIL_AVAILABLE = False


class OCRError(Exception):
    """
    OCR関連のエラー
    
    OCR処理、画像処理で発生するエラーを表します。
    """
    pass


# エイリアス（互換性のため）
OCREngineError = OCRError


@dataclass
class OCRResult:
    """
    OCR処理結果を管理するデータクラス

    キーワード引数で初期化できるようdataclass化しています。
    """
    text: str = ""
    confidence: float = 0.0
    processing_time: float = 0.0
    preprocessed: bool = False
    language: str = ""
    word_count: int = 0
    char_count: int = 0
    page_boxes: List[Dict] = field(default_factory=list)
    error_message: Optional[str] = None

    @property
    def success(self) -> bool:
        """OCR処理が成功したかどうかを判定するプロパティ"""
        return self.error_message is None and len(self.text.strip()) > 0

    def __str__(self) -> str:
        return (
            f"OCRResult(text_length={len(self.text)}, "
            f"confidence={self.confidence:.1f}%, "
            f"time={self.processing_time:.3f}s)"
        )


@dataclass
class PreprocessingConfig:
    """
    画像前処理設定を管理するデータクラス
    
    Attributes:
        enabled (bool): 前処理を有効にするか
        resize_factor (float): リサイズ倍率（1.0で元サイズ）
        enhance_contrast (bool): コントラスト強化を行うか
        contrast_factor (float): コントラスト強化倍率
        enhance_sharpness (bool): シャープネス強化を行うか
        sharpness_factor (float): シャープネス強化倍率
        denoise (bool): ノイズ除去を行うか
        convert_to_grayscale (bool): グレースケール変換を行うか
        threshold_binarization (bool): 二値化を行うか
        threshold_value (int): 二値化閾値（0-255）
    """
    enabled: bool = True
    resize_factor: float = 2.0
    enhance_contrast: bool = True
    contrast_factor: float = 1.5
    enhance_sharpness: bool = True
    sharpness_factor: float = 2.0
    denoise: bool = True
    convert_to_grayscale: bool = True
    threshold_binarization: bool = True
    threshold_value: int = 128


class OCREngine:
    """
    OCR処理を行うメインクラス
    
    Tesseract OCRエンジンとPillowライブラリを使用して、
    画像からの高精度テキスト抽出を実現します。
    
    Attributes:
        _language (str): OCR言語設定
        _timeout (int): OCR処理のタイムアウト時間（秒）
        _preprocessing_config (PreprocessingConfig): 前処理設定
        _tesseract_config (str): Tesseract設定文字列
        _lock (threading.RLock): スレッドセーフ用のロック
        _tesseract_available (bool): Tesseractの利用可能性
        _cache_enabled (bool): 結果キャッシュの有効/無効
        _result_cache (Dict): 処理結果のキャッシュ
    """
    
    # デフォルト設定
    DEFAULT_LANGUAGE = "jpn+eng"
    DEFAULT_TIMEOUT = 30
    DEFAULT_PSM = 6  # Page Segmentation Mode: Uniform block of text
    DEFAULT_OEM = 3  # OCR Engine Mode: Default, based on what is available
    
    # 日本語OCR最適化設定
    JAPANESE_OPTIMIZED_CONFIG = "--psm 6 --oem 3 -c preserve_interword_spaces=1"
    
    # 利用可能な言語
    SUPPORTED_LANGUAGES = {
        "jpn": "日本語",
        "eng": "英語",
        "jpn+eng": "日本語+英語",
        "chi_sim": "中国語（簡体字）",
        "chi_tra": "中国語（繁体字）",
        "kor": "韓国語"
    }
    
    def __init__(
        self,
        language: str = DEFAULT_LANGUAGE,
        languages: Optional[List[str]] = None,  # テスト互換性のため
        timeout: int = DEFAULT_TIMEOUT,
        preprocessing_config: Optional[PreprocessingConfig] = None,
        tesseract_path: Optional[str] = None,
        cache_enabled: bool = True,
        skip_tesseract_check: bool = False,
        confidence_threshold: Optional[int] = None,  # テスト互換性のため
        enable_preprocessing: Optional[bool] = None  # テスト互換性のため
    ):
        """
        OCREngineを初期化する
        
        Args:
            language (str): OCR言語設定
            timeout (int): OCR処理のタイムアウト時間（秒）
            preprocessing_config (Optional[PreprocessingConfig]): 前処理設定
            tesseract_path (Optional[str]): Tesseract実行ファイルのパス
            cache_enabled (bool): 結果キャッシュを有効にするか
            skip_tesseract_check (bool): Tesseractの利用可能性チェックをスキップするか（テスト用）
            
        Raises:
            OCRError: OCRエンジンの初期化に失敗した場合
        """
        # 依存関係の確認
        if not PYTESSERACT_AVAILABLE:
            raise OCRError(
                "pytesseractライブラリが利用できません。\n"
                "pip install pytesseract でインストールしてください。"
            )
        
        if not PIL_AVAILABLE:
            raise OCRError(
                "Pillowライブラリが利用できません。\n"
                "pip install Pillow でインストールしてください。"
            )
        
        # スレッドセーフ用のロック
        self._lock = threading.RLock()
        
        # 言語設定の処理（互換性のため）
        if languages is not None:
            self._language = '+'.join(languages)
        else:
            self._language = language
            
        self._timeout = timeout
        self._cache_enabled = cache_enabled
        self._result_cache: Dict[str, OCRResult] = {}
        
        # 信頼度閾値の設定（互換性のため）
        self._confidence_threshold = confidence_threshold or 50
        
        # Tesseractパスの設定
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        # 前処理設定（互換性のため）
        if enable_preprocessing is not None:
            if preprocessing_config is None:
                preprocessing_config = PreprocessingConfig(enabled=enable_preprocessing)
        self._preprocessing_config = preprocessing_config or PreprocessingConfig()
        
        # Tesseract設定の構築
        self._tesseract_config = self._build_tesseract_config()
        
        # Tesseractの利用可能性確認（テスト時はスキップ可能）
        if not skip_tesseract_check:
            self._check_tesseract_availability()
        else:
            self._tesseract_available = True  # テスト時は利用可能とみなす
        
        # 言語の確認
        self._validate_language()
    
    def _build_tesseract_config(self) -> str:
        """Tesseract設定文字列を構築する"""
        config_parts = [
            f"--psm {self.DEFAULT_PSM}",
            f"--oem {self.DEFAULT_OEM}"
        ]
        
        # 日本語が含まれている場合の最適化
        if "jpn" in self._language:
            config_parts.append("-c preserve_interword_spaces=1")
            config_parts.append("-c textord_really_old_xheight=1")
        
        return " ".join(config_parts)
    
    def _check_tesseract_availability(self) -> None:
        """
        Tesseractの利用可能性を確認する
        
        Raises:
            OCRError: Tesseractが利用できない場合
        """
        try:
            version = pytesseract.get_tesseract_version()
            self._tesseract_available = True
        except Exception as e:
            raise OCRError(
                f"Tesseractエンジンが利用できません。\n"
                f"Tesseractをインストールしてパスを設定してください。\n"
                f"エラー: {e}"
            )
    
    def _validate_language(self) -> None:
        """
        指定された言語の利用可能性を確認する
        
        Raises:
            OCRError: 指定された言語が利用できない場合
        """
        try:
            available_languages = pytesseract.get_languages(config='')
            
            # 複数言語指定の場合の分離
            target_languages = self._language.split('+')
            
            for lang in target_languages:
                if lang not in available_languages:
                    raise OCRError(
                        f"指定された言語がサポートされていません: {lang}\n"
                        f"利用可能な言語: {', '.join(available_languages)}\n"
                        f"Tesseractの言語データをインストールしてください。"
                    )
        
        except Exception as e:
            if isinstance(e, OCRError):
                raise
            else:
                # 言語確認でエラーが発生した場合は警告として継続
                pass
    
    def is_available(self) -> bool:
        """
        OCRエンジンが利用可能かどうかを判定する
        
        Returns:
            bool: OCRエンジンが利用可能な場合True
        """
        return self._tesseract_available
    
    def _preprocess_image(self, image):
        """
        画像の前処理を行う
        
        Args:
            image (Image.Image): 前処理する画像
            
        Returns:
            Image.Image: 前処理済み画像
        """
        if not self._preprocessing_config.enabled:
            return image
        
        processed_image = image.copy()
        
        try:
            # グレースケール変換
            if self._preprocessing_config.convert_to_grayscale:
                if processed_image.mode != 'L':
                    processed_image = processed_image.convert('L')
            
            # リサイズ（解像度向上）
            if self._preprocessing_config.resize_factor != 1.0:
                new_size = (
                    int(processed_image.width * self._preprocessing_config.resize_factor),
                    int(processed_image.height * self._preprocessing_config.resize_factor)
                )
                processed_image = processed_image.resize(new_size, Image.Resampling.LANCZOS)
            
            # コントラスト強化
            if self._preprocessing_config.enhance_contrast:
                enhancer = ImageEnhance.Contrast(processed_image)
                processed_image = enhancer.enhance(self._preprocessing_config.contrast_factor)
            
            # シャープネス強化
            if self._preprocessing_config.enhance_sharpness:
                enhancer = ImageEnhance.Sharpness(processed_image)
                processed_image = enhancer.enhance(self._preprocessing_config.sharpness_factor)
            
            # ノイズ除去
            if self._preprocessing_config.denoise:
                processed_image = processed_image.filter(ImageFilter.MedianFilter(size=3))
            
            # 二値化
            if self._preprocessing_config.threshold_binarization:
                # グレースケールに変換されていない場合は変換
                if processed_image.mode != 'L':
                    processed_image = processed_image.convert('L')
                
                # 閾値による二値化
                threshold = self._preprocessing_config.threshold_value
                processed_image = processed_image.point(lambda x: 255 if x > threshold else 0, mode='1')
            
            return processed_image
        
        except Exception as e:
            # 前処理でエラーが発生した場合は元画像を返す
            return image
    
    def _generate_cache_key(self, image, detailed: bool = False) -> str:
        """
        キャッシュキーを生成する
        
        Args:
            image (Image.Image): 画像
            detailed (bool): 詳細情報を含めるか
            
        Returns:
            str: キャッシュキー
        """
        import hashlib
        
        # 画像のハッシュ値を計算
        image_bytes = io.BytesIO()
        image.save(image_bytes, format='PNG')
        image_hash = hashlib.md5(image_bytes.getvalue()).hexdigest()
        
        # 設定のハッシュ値を計算
        config_str = f"{self._language}_{self._tesseract_config}_{detailed}_{self._preprocessing_config}"
        config_hash = hashlib.md5(config_str.encode()).hexdigest()
        
        return f"{image_hash}_{config_hash}"
    
    def extract_text_from_image(
        self,
        image,
        detailed: bool = False,
        use_cache: bool = True
    ) -> OCRResult:
        """
        画像からテキストを抽出する
        
        Args:
            image (Union[Image.Image, str, Path]): 画像オブジェクトまたはファイルパス
            detailed (bool): 詳細情報（単語レベル）も取得するか
            use_cache (bool): キャッシュを使用するか
            
        Returns:
            OCRResult: OCR処理結果
        """
        start_time = time.time()
        
        try:
            with self._lock:
                # 画像の読み込み
                if isinstance(image, (str, Path)):
                    image_path = Path(image)
                    if not image_path.exists():
                        raise OCRError(f"画像ファイルが見つかりません: {image_path}")
                    
                    image_obj = Image.open(image_path)
                else:
                    image_obj = image
                
                # キャッシュの確認
                if use_cache and self._cache_enabled:
                    cache_key = self._generate_cache_key(image_obj, detailed)
                    if cache_key in self._result_cache:
                        return self._result_cache[cache_key]
                
                # 画像の前処理
                processed_image = self._preprocess_image(image_obj)
                
                # OCR処理の実行
                if detailed:
                    result = self._extract_detailed_text(processed_image)
                else:
                    result = self._extract_simple_text(processed_image)
                
                # 処理時間の設定
                result.processing_time = time.time() - start_time
                result.preprocessed = self._preprocessing_config.enabled
                result.language = self._language
                
                # キャッシュに保存
                if use_cache and self._cache_enabled:
                    self._result_cache[cache_key] = result
                    self._manage_cache()
                
                return result
        
        except Exception as e:
            # エラー時のOCRResultを返す
            return OCRResult(
                error_message=f"OCR処理中にエラーが発生しました: {e}",
                processing_time=time.time() - start_time,
                language=self._language
            )
    
    def _extract_simple_text(self, image) -> OCRResult:
        """
        シンプルなテキスト抽出を行う
        
        Args:
            image (Image.Image): 処理する画像
            
        Returns:
            OCRResult: OCR結果
        """
        try:
            # テキスト抽出
            text = pytesseract.image_to_string(
                image,
                lang=self._language,
                config=self._tesseract_config,
                timeout=self._timeout
            )
            
            # 基本統計の計算
            cleaned_text = text.strip()
            word_count = len(cleaned_text.split()) if cleaned_text else 0
            char_count = len(cleaned_text)
            
            # 信頼度の推定（シンプル版では固定値）
            confidence = 85.0 if cleaned_text else 0.0
            
            return OCRResult(
                text=cleaned_text,
                confidence=confidence,
                word_count=word_count,
                char_count=char_count
            )
        
        except Exception as e:
            raise OCRError(f"テキスト抽出に失敗しました: {e}")
    
    def _extract_detailed_text(self, image) -> OCRResult:
        """
        詳細情報付きテキスト抽出を行う
        
        Args:
            image (Image.Image): 処理する画像
            
        Returns:
            OCRResult: 詳細なOCR結果
        """
        try:
            # 詳細データの取得
            data = pytesseract.image_to_data(
                image,
                lang=self._language,
                config=self._tesseract_config,
                timeout=self._timeout,
                output_type=Output.DICT
            )
            
            # テキストと信頼度の計算
            words = []
            confidences = []
            page_boxes = []
            
            for i in range(len(data['text'])):
                text = data['text'][i].strip()
                conf = int(data['conf'][i])
                
                if text and conf > 0:
                    words.append(text)
                    confidences.append(conf)
                    
                    # 詳細情報の保存
                    page_boxes.append({
                        'text': text,
                        'confidence': conf,
                        'left': data['left'][i],
                        'top': data['top'][i],
                        'width': data['width'][i],
                        'height': data['height'][i],
                        'page_num': data['page_num'][i],
                        'block_num': data['block_num'][i],
                        'par_num': data['par_num'][i],
                        'line_num': data['line_num'][i],
                        'word_num': data['word_num'][i]
                    })
            
            # 統計の計算
            full_text = ' '.join(words)
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
            word_count = len(words)
            char_count = len(full_text)
            
            return OCRResult(
                text=full_text,
                confidence=avg_confidence,
                word_count=word_count,
                char_count=char_count,
                page_boxes=page_boxes
            )
        
        except Exception as e:
            raise OCRError(f"詳細テキスト抽出に失敗しました: {e}")
    
    def extract_text_from_multiple_images(
        self,
        images,
        detailed: bool = False,
        progress_callback: Optional[callable] = None
    ) -> List[OCRResult]:
        """
        複数の画像からテキストを抽出する
        
        Args:
            images (List[Union[Image.Image, str, Path]]): 画像のリスト
            detailed (bool): 詳細情報も取得するか
            progress_callback (Optional[callable]): 進捗コールバック関数
            
        Returns:
            List[OCRResult]: OCR結果のリスト
        """
        results = []
        total_images = len(images)
        
        for i, image in enumerate(images):
            # プログレス通知
            if progress_callback:
                try:
                    progress_callback(i + 1, total_images)
                except Exception:
                    pass  # コールバック関数のエラーは無視
            
            # OCR処理
            result = self.extract_text_from_image(image, detailed)
            results.append(result)
        
        return results

    # 互換性エイリアス: 既存のテストコードや古い呼び出しが `extract_text` を期待するため
    def extract_text(self, image, detailed: bool = False, use_cache: bool = True) -> OCRResult:
        """
        互換ラッパ: 古いAPI名 `extract_text` をサポートする
        """
        return self.extract_text_from_image(image, detailed=detailed, use_cache=use_cache)

    def extract_text_from_path(self, image_path: Union[str, Path], detailed: bool = False) -> OCRResult:
        """
        互換ラッパ: パス文字列から抽出する旧APIの互換メソッド
        """
        return self.extract_text_from_image(image_path, detailed=detailed)

    def extract_text_from_images(
        self,
        images,
        detailed: bool = False,
        progress_callback: Optional[callable] = None
    ) -> List[OCRResult]:
        """
        複数の画像からテキストを抽出する（エイリアス）
        
        Args:
            images (List[Union[Image.Image, str, Path]]): 画像のリスト
            detailed (bool): 詳細情報も取得するか
            progress_callback (Optional[callable]): 進捗コールバック関数
            
        Returns:
            List[OCRResult]: OCR結果のリスト
        """
        return self.extract_text_from_multiple_images(images, detailed, progress_callback)
    
    def _manage_cache(self) -> None:
        """キャッシュサイズを管理する"""
        max_cache_size = 1000  # 最大キャッシュサイズ
        
        if len(self._result_cache) > max_cache_size:
            # 古いエントリを削除（FIFO方式）
            items_to_remove = len(self._result_cache) - max_cache_size
            keys_to_remove = list(self._result_cache.keys())[:items_to_remove]
            
            for key in keys_to_remove:
                del self._result_cache[key]
    
    # 設定管理メソッド
    
    def set_language(self, language: str) -> None:
        """
        OCR言語を変更する
        
        Args:
            language (str): 新しい言語設定
            
        Raises:
            OCRError: 無効な言語が指定された場合
        """
        with self._lock:
            old_language = self._language
            self._language = language
            
            try:
                self._validate_language()
                self._tesseract_config = self._build_tesseract_config()
                self.clear_cache()  # 言語変更時はキャッシュをクリア
            except Exception as e:
                # エラーの場合は元の言語に戻す
                self._language = old_language
                self._tesseract_config = self._build_tesseract_config()
                raise OCRError(f"言語変更に失敗しました: {e}")
    
    def set_preprocessing_config(self, config: PreprocessingConfig) -> None:
        """
        前処理設定を変更する
        
        Args:
            config (PreprocessingConfig): 新しい前処理設定
        """
        with self._lock:
            self._preprocessing_config = config
            self.clear_cache()  # 前処理設定変更時はキャッシュをクリア
    
    def set_timeout(self, timeout: int) -> None:
        """
        タイムアウト時間を設定する
        
        Args:
            timeout (int): タイムアウト時間（秒）
        """
        with self._lock:
            self._timeout = max(1, timeout)  # 最小1秒
    
    def clear_cache(self) -> None:
        """結果キャッシュをクリアする"""
        with self._lock:
            self._result_cache.clear()
    
    def get_cache_info(self) -> Dict[str, Any]:
        """キャッシュ情報を取得する"""
        return {
            "enabled": self._cache_enabled,
            "size": len(self._result_cache),
            "keys": list(self._result_cache.keys())[:10]  # 最初の10件のみ
        }
    
    def get_available_languages(self) -> List[str]:
        """
        利用可能な言語のリストを取得する
        
        Returns:
            List[str]: 利用可能な言語コードのリスト
        """
        try:
            return pytesseract.get_languages(config='')
        except Exception:
            return list(self.SUPPORTED_LANGUAGES.keys())
    
    def get_tesseract_version(self) -> str:
        """
        Tesseractのバージョンを取得する
        
        Returns:
            str: Tesseractバージョン文字列
        """
        try:
            return str(pytesseract.get_tesseract_version())
        except Exception:
            return "Unknown"
    
    # プロパティアクセサー
    
    @property
    def language(self) -> str:
        """現在の言語設定を取得する"""
        return self._language
    
    @property
    def timeout(self) -> int:
        """現在のタイムアウト設定を取得する"""
        return self._timeout
    
    @property
    def preprocessing_config(self) -> PreprocessingConfig:
        """現在の前処理設定を取得する"""
        return self._preprocessing_config
    
    @property
    def tesseract_available(self) -> bool:
        """Tesseractが利用可能かどうかを確認する"""
        return self._tesseract_available
    
    def __str__(self) -> str:
        """OCREngineの文字列表現を返す"""
        return (
            f"OCREngine(\n"
            f"  language={self._language},\n"
            f"  timeout={self._timeout}s,\n"
            f"  preprocessing_enabled={self._preprocessing_config.enabled},\n"
            f"  cache_enabled={self._cache_enabled},\n"
            f"  tesseract_available={self._tesseract_available}\n"
            f")"
        )
    
    def __repr__(self) -> str:
        """OCREngineのデバッグ用文字列表現を返す"""
        return self.__str__()

    def extract_text_from_pdf_page(self, pdf_path: Union[str, Path], page_number: int) -> OCRResult:
        """
        PDFの指定ページからテキストを抽出する
        
        Args:
            pdf_path: PDFファイルのパス
            page_number: ページ番号（0ベース）
            
        Returns:
            OCRResult: OCR処理結果
        """
        try:
            # テスト環境でのpdf2imageモック用
            from pdf2image import convert_from_path
            
            # PDFをページ画像に変換
            images = convert_from_path(pdf_path, first_page=page_number+1, last_page=page_number+1)
            
            if not images:
                raise OCRError(f"PDFのページ {page_number} が見つかりません")
            
            # 最初の画像からテキストを抽出
            return self.extract_text_from_image(images[0])
            
        except Exception as e:
            return OCRResult(
                error_message=f"PDF OCR処理中にエラーが発生しました: {e}",
                language=self._language
            )
    
    def close(self) -> None:
        """
        OCRエンジンを閉じる（テスト互換性のため）
        """
        self.clear_cache()
    
    def is_initialized(self) -> bool:
        """
        OCRエンジンが初期化されているかを確認する（テスト互換性のため）
        
        Returns:
            bool: 初期化されている場合True
        """
        return self.tesseract_available
