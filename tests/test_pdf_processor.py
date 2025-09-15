"""
PDFProcessorクラスの単体テスト

PDF読み込み、テキスト抽出、分割機能をテストします。
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
from pathlib import Path
import sys

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.pdf.pdf_processor import PDFProcessor, PDFProcessorError, PDFPageInfo


class TestPDFProcessor(unittest.TestCase):
    """PDFProcessorのテストクラス"""
    
    def setUp(self):
        """各テストの前に実行される準備処理"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.test_pdf_path = self.temp_dir / "test.pdf"
        
        # テスト用PDFファイルを作成（実際にはダミーファイル）
        self.test_pdf_path.write_text("dummy pdf content", encoding='utf-8')
    
    def tearDown(self):
        """各テストの後に実行される後処理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_pdf_processor_initialization(self, mock_pdf_reader):
        """PDFProcessor初期化テスト"""
        # モックPdfReaderの設定
        mock_reader = Mock()
        mock_reader.pages = [Mock(), Mock(), Mock()]
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        # PDFProcessorを初期化
        processor = PDFProcessor(self.test_pdf_path)
        
        # 初期化が正常に完了していることを確認
        self.assertEqual(processor._file_path, self.test_pdf_path)
        self.assertTrue(processor._cache_enabled)
        mock_pdf_reader.assert_called_once()
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_get_page_count(self, mock_pdf_reader):
        """ページ数取得テスト"""
        # 5ページのPDFをモック
        mock_reader = Mock()
        mock_reader.pages = [Mock() for _ in range(5)]
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        processor = PDFProcessor(self.test_pdf_path)
        page_count = processor.get_page_count()
        
        self.assertEqual(page_count, 5)
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_extract_text_from_page(self, mock_pdf_reader):
        """ページからのテキスト抽出テスト"""
        # モックページの設定
        mock_page = Mock()
        mock_page.extract_text.return_value = "テストページのテキスト"
        
        mock_reader = Mock()
        mock_reader.pages = [mock_page, Mock(), Mock()]
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        processor = PDFProcessor(self.test_pdf_path)
        text = processor.extract_text_from_page(0)
        
        self.assertEqual(text, "テストページのテキスト")
        mock_page.extract_text.assert_called_once()
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_find_split_markers(self, mock_pdf_reader):
        """分割マーカー検索テスト"""
        # モックページの設定
        pages_text = [
            "通常のページ1",
            "@分割区切りページ:契約書_田中太郎\nページ2の内容",
            "通常のページ3",
            "@分割区切りページ:請求書_2024年9月\nページ4の内容",
            "通常のページ5"
        ]
        
        mock_pages = []
        for text in pages_text:
            mock_page = Mock()
            mock_page.extract_text.return_value = text
            mock_pages.append(mock_page)
        
        mock_reader = Mock()
        mock_reader.pages = mock_pages
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        processor = PDFProcessor(self.test_pdf_path)
        markers = processor.find_split_markers()
        
        # 2つのマーカーが検出されることを確認
        self.assertEqual(len(markers), 2)
        self.assertEqual(markers[0], (2, "契約書_田中太郎"))  # 1ベースのページ番号
        self.assertEqual(markers[1], (4, "請求書_2024年9月"))
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_get_page_info(self, mock_pdf_reader):
        """ページ情報取得テスト"""
        # モックページの設定
        mock_page = Mock()
        mock_page.extract_text.return_value = "ページテキスト"
        mock_page.mediabox = Mock()
        mock_page.mediabox.width = 595.0
        mock_page.mediabox.height = 842.0
        mock_page.rotation = 0
        
        mock_reader = Mock()
        mock_reader.pages = [mock_page]
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        processor = PDFProcessor(self.test_pdf_path)
        page_info = processor.get_page_info(0)
        
        # ページ情報が正しく取得されていることを確認
        self.assertEqual(page_info.page_number, 1)  # 1ベースのページ番号
        self.assertEqual(page_info.text_content, "ページテキスト")
        self.assertEqual(page_info.width, 595.0)
        self.assertEqual(page_info.height, 842.0)
        self.assertEqual(page_info.rotation, 0)
    
    @patch('src.pdf.pdf_processor.PdfWriter')
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_split_page_range(self, mock_pdf_reader, mock_pdf_writer):
        """ページ範囲分割テスト"""
        # モックPdfReaderの設定
        mock_pages = [Mock() for _ in range(5)]
        mock_reader = Mock()
        mock_reader.pages = mock_pages
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        # モックPdfWriterの設定
        mock_writer_instance = Mock()
        mock_pdf_writer.return_value = mock_writer_instance
        
        processor = PDFProcessor(self.test_pdf_path)
        output_path = self.temp_dir / "split_output.pdf"
        
        # ページ範囲2-4を分割
        pages_written = processor._split_page_range(2, 4, output_path)
        
        # 正しい数のページが追加されていることを確認
        self.assertEqual(pages_written, 3)  # ページ2, 3, 4
        self.assertEqual(mock_writer_instance.add_page.call_count, 3)
        mock_writer_instance.write.assert_called_once()
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_is_encrypted(self, mock_pdf_reader):
        """暗号化PDF検出テスト"""
        mock_reader = Mock()
        mock_reader.is_encrypted = True
        mock_reader.pages = []
        mock_reader.decrypt.return_value = True  # パスワード復号化成功をモック
        mock_pdf_reader.return_value = mock_reader
        
        processor = PDFProcessor(self.test_pdf_path, password="test_password")
        
        self.assertTrue(processor.is_encrypted())
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_get_metadata(self, mock_pdf_reader):
        """メタデータ取得テスト"""
        # モックメタデータの設定
        mock_metadata = {
            '/Title': 'テストPDF',
            '/Author': '作成者',
            '/Creator': 'テストアプリ',
            '/Producer': 'PDFライブラリ'
        }
        
        mock_reader = Mock()
        mock_reader.metadata = mock_metadata
        mock_reader.pages = [Mock()]
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        processor = PDFProcessor(self.test_pdf_path)
        metadata = processor.get_metadata()
        
        # メタデータが正しく取得されていることを確認
        self.assertEqual(metadata.title, 'テストPDF')
        self.assertEqual(metadata.author, '作成者')
        self.assertEqual(metadata.creator, 'テストアプリ')
        self.assertEqual(metadata.producer, 'PDFライブラリ')
    
    def test_nonexistent_file_error(self):
        """存在しないファイルのエラーテスト"""
        nonexistent_path = self.temp_dir / "nonexistent.pdf"
        
        with self.assertRaises(PDFProcessorError):
            PDFProcessor(nonexistent_path)
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_invalid_page_index(self, mock_pdf_reader):
        """無効なページインデックスのエラーテスト"""
        mock_reader = Mock()
        mock_reader.pages = [Mock(), Mock()]  # 2ページのPDF
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        processor = PDFProcessor(self.test_pdf_path)
        
        # 存在しないページのアクセス
        with self.assertRaises(PDFProcessorError):
            processor.extract_text_from_page(5)  # 0-2が有効範囲
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_cache_functionality(self, mock_pdf_reader):
        """キャッシュ機能テスト"""
        mock_page = Mock()
        mock_page.extract_text.return_value = "キャッシュテスト"
        
        mock_reader = Mock()
        mock_reader.pages = [mock_page]
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        processor = PDFProcessor(self.test_pdf_path, cache_enabled=True)
        
        # 同じページを2回読み込み
        text1 = processor.extract_text_from_page(0)
        text2 = processor.extract_text_from_page(0)
        
        # 結果が同じであることを確認
        self.assertEqual(text1, text2)
        
        # extract_textが1回だけ呼ばれていることを確認（キャッシュが効いている）
        self.assertEqual(mock_page.extract_text.call_count, 1)
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_clear_cache(self, mock_pdf_reader):
        """キャッシュクリア機能テスト"""
        mock_page = Mock()
        mock_page.extract_text.return_value = "キャッシュクリアテスト"
        
        mock_reader = Mock()
        mock_reader.pages = [mock_page]
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        processor = PDFProcessor(self.test_pdf_path, cache_enabled=True)
        
        # ページを読み込み（キャッシュに保存）
        processor.extract_text_from_page(0)
        
        # キャッシュをクリア
        processor.clear_cache()
        
        # 再度読み込み
        processor.extract_text_from_page(0)
        
        # extract_textが2回呼ばれていることを確認（キャッシュがクリアされている）
        self.assertEqual(mock_page.extract_text.call_count, 2)
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_close_processor(self, mock_pdf_reader):
        """プロセッサークローズテスト"""
        mock_reader = Mock()
        mock_reader.pages = [Mock()]
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        processor = PDFProcessor(self.test_pdf_path)
        
        # クローズ処理を実行
        processor.close()
        
        # リソースが解放されていることを確認
        self.assertIsNone(processor._reader)
        self.assertIsNone(processor._metadata)


if __name__ == '__main__':
    unittest.main()
