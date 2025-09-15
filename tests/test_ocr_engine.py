"""
OCREngineクラスの単体テスト

OCR処理、画像前処理、言語設定をテストします。
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
from pathlib import Path
import sys

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.ocr.ocr_engine import OCREngine, OCREngineError


class TestOCREngine(unittest.TestCase):
    """OCREngineのテストクラス"""
    
    def setUp(self):
        """各テストの前に実行される準備処理"""
        self.temp_dir = Path(tempfile.mkdtemp())
    
    def tearDown(self):
        """各テストの後に実行される後処理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('pytesseract.get_tesseract_version')
    def test_ocr_engine_initialization(self, mock_version):
        """OCREngine初期化テスト"""
        mock_version.return_value = "tesseract 5.0.0"
        
        ocr_engine = OCREngine(skip_tesseract_check=True)
        
        # 初期化が正常に完了していることを確認
        self.assertTrue(ocr_engine.is_available())
    
    @patch('pytesseract.get_tesseract_version')
    def test_tesseract_not_available(self, mock_version):
        """Tesseractが利用できない場合のテスト"""
        mock_version.side_effect = Exception("Tesseract not found")
        
        with self.assertRaises(OCREngineError):
            OCREngine()
    
    @patch('src.ocr.ocr_engine.Image.open')
    @patch('pytesseract.image_to_string')
    @patch('pytesseract.get_tesseract_version')
    def test_extract_text_from_image_basic(self, mock_version, mock_image_to_string, mock_image_open):
        """画像からの基本テキスト抽出テスト"""
        mock_version.return_value = "tesseract 5.0.0"
        mock_image_to_string.return_value = "抽出されたテキスト"
        
        # モック画像の設定
        mock_image = Mock()
        mock_image_open.return_value = mock_image
        
        # テスト用画像ファイルを作成
        image_path = self.temp_dir / "test_image.png"
        image_path.write_text("dummy image", encoding='utf-8')
        
        ocr_engine = OCREngine(skip_tesseract_check=True)
        result = ocr_engine.extract_text_from_image(image_path)
        
        self.assertEqual(result.text, "抽出されたテキスト")
        mock_image_to_string.assert_called_once()
    
    @patch('src.ocr.ocr_engine.Image.open')
    @patch('pytesseract.image_to_string')
    @patch('pytesseract.get_tesseract_version')
    def test_extract_text_with_languages(self, mock_version, mock_image_to_string, mock_image_open):
        """指定言語でのテキスト抽出テスト"""
        mock_version.return_value = "tesseract 5.0.0"
        mock_image_to_string.return_value = "日本語テキスト"
        
        # モック画像の設定
        mock_image = Mock()
        mock_image_open.return_value = mock_image
        
        image_path = self.temp_dir / "japanese_text.png"
        image_path.write_text("dummy image", encoding='utf-8')
        
        ocr_engine = OCREngine(languages=['jpn', 'eng'], skip_tesseract_check=True)
        result = ocr_engine.extract_text_from_image(image_path)
        
        self.assertEqual(result.text, "日本語テキスト")
        
        # 適切な言語設定で呼ばれていることを確認
        args, kwargs = mock_image_to_string.call_args
        self.assertIn('jpn+eng', str(kwargs.get('lang', '')))
    
    @patch('src.ocr.ocr_engine.Image.open')
    @patch('pytesseract.image_to_string')
    @patch('pytesseract.get_tesseract_version')
    def test_extract_text_with_confidence(self, mock_version, mock_image_to_string, mock_image_open):
        """信頼度設定でのテキスト抽出テスト"""
        mock_version.return_value = "tesseract 5.0.0"
        mock_image_to_string.return_value = "信頼度テスト"
        
        # モック画像の設定
        mock_image = Mock()
        mock_image_open.return_value = mock_image
        
        image_path = self.temp_dir / "confidence_test.png"
        image_path.write_text("dummy image", encoding='utf-8')
        
        ocr_engine = OCREngine(confidence_threshold=70, skip_tesseract_check=True)
        result = ocr_engine.extract_text_from_image(image_path)
        
        self.assertEqual(result.text, "信頼度テスト")
    
    def test_nonexistent_image_file(self):
        """存在しない画像ファイルのエラーテスト"""
        nonexistent_path = self.temp_dir / "nonexistent.png"
        
        ocr_engine = OCREngine(skip_tesseract_check=True)
        
        result = ocr_engine.extract_text_from_image(nonexistent_path)
        self.assertIsNotNone(result.error_message)
    
    @patch('pytesseract.get_tesseract_version')
    @patch('pytesseract.get_languages')
    def test_get_available_languages(self, mock_get_languages, mock_version):
        """利用可能言語取得テスト"""
        mock_version.return_value = "tesseract 5.0.0"
        mock_get_languages.return_value = ['eng', 'jpn', 'chi_sim']
        
        ocr_engine = OCREngine(skip_tesseract_check=True)
        languages = ocr_engine.get_available_languages()
        
        self.assertIn('eng', languages)
        self.assertIn('jpn', languages)
        self.assertIn('chi_sim', languages)
    
    @patch('pdf2image.convert_from_path')
    @patch('pytesseract.image_to_string')
    @patch('pytesseract.get_tesseract_version')
    def test_extract_text_from_pdf_page(self, mock_version, mock_image_to_string, mock_convert):
        """PDFページからのテキスト抽出テスト"""
        mock_version.return_value = "tesseract 5.0.0"
        mock_image_to_string.return_value = "PDFから抽出されたテキスト"
        
        # モック画像の設定
        mock_image = Mock()
        mock_convert.return_value = [mock_image]  # 1ページ分の画像
        
        pdf_path = self.temp_dir / "test.pdf"
        pdf_path.write_text("dummy pdf", encoding='utf-8')
        
        ocr_engine = OCREngine(skip_tesseract_check=True)
        result = ocr_engine.extract_text_from_pdf_page(pdf_path, 0)
        
        self.assertEqual(result.text, "PDFから抽出されたテキスト")
        mock_convert.assert_called_once()
        mock_image_to_string.assert_called_once()
    
    @patch('pdf2image.convert_from_path')
    @patch('pytesseract.get_tesseract_version')
    def test_extract_text_from_pdf_invalid_page(self, mock_version, mock_convert):
        """PDFの無効なページ指定テスト"""
        mock_version.return_value = "tesseract 5.0.0"
        mock_convert.return_value = []  # ページなし
        
        pdf_path = self.temp_dir / "test.pdf"
        pdf_path.write_text("dummy pdf", encoding='utf-8')
        
        ocr_engine = OCREngine(skip_tesseract_check=True)
        
        result = ocr_engine.extract_text_from_pdf_page(pdf_path, 0)
        self.assertIsNotNone(result.error_message)
    
    @patch('src.ocr.ocr_engine.Image.open')
    @patch('pytesseract.image_to_string')
    @patch('pytesseract.get_tesseract_version')
    def test_empty_text_extraction(self, mock_version, mock_image_to_string, mock_image_open):
        """空テキストの抽出テスト"""
        mock_version.return_value = "tesseract 5.0.0"
        mock_image_to_string.return_value = ""  # 空のテキスト
        
        # モック画像の設定
        mock_image = Mock()
        mock_image_open.return_value = mock_image
        
        image_path = self.temp_dir / "empty_text.png"
        image_path.write_text("dummy image", encoding='utf-8')
        
        ocr_engine = OCREngine(skip_tesseract_check=True)
        result = ocr_engine.extract_text_from_image(image_path)
        
        self.assertEqual(result.text, "")
    
    @patch('src.ocr.ocr_engine.Image.open')
    @patch('pytesseract.image_to_string')
    @patch('pytesseract.get_tesseract_version')
    def test_unicode_text_extraction(self, mock_version, mock_image_to_string, mock_image_open):
        """Unicode文字を含むテキスト抽出テスト"""
        mock_version.return_value = "tesseract 5.0.0"
        mock_image_to_string.return_value = "日本語テキスト：契約書①"
        
        # モック画像の設定
        mock_image = Mock()
        mock_image_open.return_value = mock_image
        
        image_path = self.temp_dir / "unicode_text.png"
        image_path.write_text("dummy image", encoding='utf-8')
        
        ocr_engine = OCREngine(skip_tesseract_check=True)
        result = ocr_engine.extract_text_from_image(image_path)
        
        self.assertEqual(result.text, "日本語テキスト：契約書①")


if __name__ == '__main__':
    unittest.main()
