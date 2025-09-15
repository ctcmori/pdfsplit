"""
PDFSplitterServiceクラスの単体テスト

サービス統合、ワークフロー、エラーハンドリングをテストします。
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
from pathlib import Path
import sys

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.service.pdf_splitter_service import (
    PDFSplitterService, 
    PDFSplitterServiceError, 
    ProcessingStatus, 
    ProcessingResult
)


class TestPDFSplitterService(unittest.TestCase):
    """PDFSplitterServiceのテストクラス"""
    
    def setUp(self):
        """各テストの前に実行される準備処理"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.test_pdf_path = self.temp_dir / "test.pdf"
        self.test_pdf_path.write_text("dummy pdf content", encoding='utf-8')
    
    def tearDown(self):
        """各テストの後に実行される後処理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('src.service.pdf_splitter_service.OCREngine')
    @patch('src.service.pdf_splitter_service.FileManager')
    @patch('src.service.pdf_splitter_service.LoggerManager')
    @patch('src.service.pdf_splitter_service.ConfigManager')
    def test_service_initialization(self, mock_config, mock_logger, mock_file, mock_ocr):
        """サービス初期化テスト"""
        # モックの設定
        mock_config.return_value = Mock()
        mock_logger.return_value = Mock()
        mock_file.return_value = Mock()
        mock_ocr.return_value = Mock()
        
        service = PDFSplitterService()
        
        # 初期化が正常に完了していることを確認
        self.assertEqual(service.current_status, ProcessingStatus.IDLE)
        mock_config.assert_called_once()
        mock_logger.assert_called_once()
        mock_file.assert_called_once()
        mock_ocr.assert_called_once()
    
    @patch('src.service.pdf_splitter_service.PDFProcessor')
    @patch('src.service.pdf_splitter_service.OCREngine')
    @patch('src.service.pdf_splitter_service.FileManager')
    @patch('src.service.pdf_splitter_service.LoggerManager')
    @patch('src.service.pdf_splitter_service.ConfigManager')
    def test_process_pdf_success(self, mock_config, mock_logger, mock_file, mock_ocr, mock_pdf):
        """PDFプロセス成功テスト"""
        # モック設定の詳細
        mock_config_instance = Mock()
        mock_config_instance.get_output_directory.return_value = self.temp_dir / "output"
        mock_config_instance.get_split_marker_pattern.return_value = "@分割区切りページ:(.+)"
        mock_config.return_value = mock_config_instance
        
        mock_logger_instance = Mock()
        mock_logger_instance.get_logger.return_value = Mock()
        mock_logger.return_value = mock_logger_instance
        
        mock_file.return_value = Mock()
        mock_ocr.return_value = Mock()
        
        # PDFProcessorのモック
        mock_pdf_instance = Mock()
        mock_pdf_instance.get_page_count.return_value = 5
        mock_pdf_instance.is_encrypted.return_value = False
        mock_pdf_instance.get_split_preview.return_value = [
            {'filename': 'file1.pdf', 'start_page': 1, 'end_page': 2, 'page_count': 2},
            {'filename': 'file2.pdf', 'start_page': 3, 'end_page': 5, 'page_count': 3}
        ]
        mock_pdf_instance.split_pdf_by_markers.return_value = [
            ('file1.pdf', 2),
            ('file2.pdf', 3)
        ]
        mock_pdf.return_value = mock_pdf_instance
        
        service = PDFSplitterService()
        result = service.process_pdf(self.test_pdf_path)
        
        # 処理結果の確認
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertTrue(result.is_success)
        self.assertEqual(result.total_pages, 5)
        self.assertEqual(len(result.split_files), 2)
    
    @patch('src.service.pdf_splitter_service.PDFProcessor')
    @patch('src.service.pdf_splitter_service.OCREngine')
    @patch('src.service.pdf_splitter_service.FileManager')
    @patch('src.service.pdf_splitter_service.LoggerManager')
    @patch('src.service.pdf_splitter_service.ConfigManager')
    def test_process_pdf_preview_only(self, mock_config, mock_logger, mock_file, mock_ocr, mock_pdf):
        """PDFプレビューのみテスト"""
        # モック設定
        mock_config_instance = Mock()
        mock_config_instance.get_output_directory.return_value = self.temp_dir / "output"
        mock_config_instance.get_split_marker_pattern.return_value = "@分割区切りページ:(.+)"
        mock_config.return_value = mock_config_instance
        
        mock_logger_instance = Mock()
        mock_logger_instance.get_logger.return_value = Mock()
        mock_logger.return_value = mock_logger_instance
        
        mock_file.return_value = Mock()
        mock_ocr.return_value = Mock()
        
        mock_pdf_instance = Mock()
        mock_pdf_instance.get_page_count.return_value = 3
        mock_pdf_instance.is_encrypted.return_value = False
        mock_pdf_instance.get_split_preview.return_value = [
            {'filename': 'preview.pdf', 'start_page': 1, 'end_page': 3, 'page_count': 3}
        ]
        mock_pdf.return_value = mock_pdf_instance
        
        service = PDFSplitterService()
        result = service.process_pdf(self.test_pdf_path, preview_only=True)
        
        # プレビュー結果の確認
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertEqual(result.split_count, 1)
        self.assertEqual(len(result.split_files), 0)  # プレビューなので実際のファイルは作成されない
    
    def test_process_nonexistent_file(self):
        """存在しないファイルの処理テスト"""
        nonexistent_path = self.temp_dir / "nonexistent.pdf"
        
        with patch('src.service.pdf_splitter_service.ConfigManager'), \
             patch('src.service.pdf_splitter_service.LoggerManager'), \
             patch('src.service.pdf_splitter_service.FileManager'), \
             patch('src.service.pdf_splitter_service.OCREngine'):
            
            service = PDFSplitterService()
            result = service.process_pdf(nonexistent_path)
            
            # エラー結果の確認
            self.assertEqual(result.status, ProcessingStatus.ERROR)
            self.assertFalse(result.is_success)
            self.assertGreater(len(result.errors), 0)
    
    @patch('src.service.pdf_splitter_service.PDFProcessor')
    @patch('src.service.pdf_splitter_service.OCREngine')
    @patch('src.service.pdf_splitter_service.FileManager')
    @patch('src.service.pdf_splitter_service.LoggerManager')
    @patch('src.service.pdf_splitter_service.ConfigManager')
    def test_encrypted_pdf_handling(self, mock_config, mock_logger, mock_file, mock_ocr, mock_pdf):
        """暗号化PDFの処理テスト"""
        # モック設定
        mock_config_instance = Mock()
        mock_config.return_value = mock_config_instance
        
        mock_logger_instance = Mock()
        mock_logger_instance.get_logger.return_value = Mock()
        mock_logger.return_value = mock_logger_instance
        
        mock_file.return_value = Mock()
        mock_ocr.return_value = Mock()
        
        # 暗号化されたPDFのモック
        mock_pdf_instance = Mock()
        mock_pdf_instance.is_encrypted.return_value = True
        mock_pdf.return_value = mock_pdf_instance
        
        service = PDFSplitterService()
        result = service.process_pdf(self.test_pdf_path)
        
        # エラー結果の確認
        self.assertEqual(result.status, ProcessingStatus.ERROR)
        self.assertFalse(result.is_success)
    
    @patch('src.service.pdf_splitter_service.OCREngine')
    @patch('src.service.pdf_splitter_service.FileManager')
    @patch('src.service.pdf_splitter_service.LoggerManager')
    @patch('src.service.pdf_splitter_service.ConfigManager')
    def test_batch_processing(self, mock_config, mock_logger, mock_file, mock_ocr):
        """バッチ処理テスト"""
        # 専用のテンポラリディレクトリを作成（setUpで作られたtest.pdfを避けるため）
        import tempfile
        batch_temp_dir = Path(tempfile.mkdtemp())
        
        try:
            # 複数のテストPDFファイルを作成
            pdf_files = []
            for i in range(3):
                pdf_path = batch_temp_dir / f"test_{i}.pdf"
                pdf_path.write_text(f"dummy pdf content {i}", encoding='utf-8')
                pdf_files.append(pdf_path)

            # モック設定
            mock_config_instance = Mock()
            mock_config_instance.get_output_directory.return_value = batch_temp_dir / "output"
            mock_config.return_value = mock_config_instance

            mock_logger_instance = Mock()
            mock_logger_instance.get_logger.return_value = Mock()
            mock_logger.return_value = mock_logger_instance

            mock_file.return_value = Mock()
            mock_ocr.return_value = Mock()

            # process_pdfメソッドをモック化
            def mock_process_pdf(input_file, **kwargs):
                return ProcessingResult(
                    status=ProcessingStatus.COMPLETED,
                    input_file=Path(input_file),
                    output_directory=batch_temp_dir / "output",
                    split_files=[('result.pdf', 1)],
                    processing_time=1.0,
                    total_pages=1,
                    split_count=1,
                    errors=[],
                    warnings=[]
                )

            service = PDFSplitterService()
            with patch.object(service, 'process_pdf', side_effect=mock_process_pdf):
                results = service.batch_process(batch_temp_dir)

            # バッチ処理結果の確認
            self.assertEqual(len(results), 3)
            for result in results:
                self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        
        finally:
            # 専用テンポラリディレクトリのクリーンアップ
            import shutil
            shutil.rmtree(batch_temp_dir, ignore_errors=True)
    
    @patch('src.service.pdf_splitter_service.OCREngine')
    @patch('src.service.pdf_splitter_service.FileManager')
    @patch('src.service.pdf_splitter_service.LoggerManager')
    @patch('src.service.pdf_splitter_service.ConfigManager')
    def test_get_processing_statistics(self, mock_config, mock_logger, mock_file, mock_ocr):
        """処理統計情報取得テスト"""
        # モック設定
        mock_config_instance = Mock()
        mock_config_instance.get_input_directory.return_value = Path("./input")
        mock_config_instance.get_output_directory.return_value = Path("./output")
        mock_config_instance.get_split_marker_pattern.return_value = "@分割区切りページ:(.+)"
        mock_config.return_value = mock_config_instance
        
        mock_logger_instance = Mock()
        mock_logger.return_value = mock_logger_instance
        
        mock_file.return_value = Mock()
        
        mock_ocr_instance = Mock()
        mock_ocr_instance.is_available.return_value = True
        mock_ocr_instance.get_available_languages.return_value = ['jpn', 'eng']
        mock_ocr.return_value = mock_ocr_instance
        
        service = PDFSplitterService()
        stats = service.get_processing_statistics()
        
        # 統計情報の確認
        self.assertEqual(stats['current_status'], ProcessingStatus.IDLE.value)
        self.assertIn('config_info', stats)
        self.assertIn('ocr_info', stats)
        self.assertTrue(stats['ocr_info']['available'])
    
    @patch('src.service.pdf_splitter_service.OCREngine')
    @patch('src.service.pdf_splitter_service.FileManager')
    @patch('src.service.pdf_splitter_service.LoggerManager')
    @patch('src.service.pdf_splitter_service.ConfigManager')
    def test_status_transitions(self, mock_config, mock_logger, mock_file, mock_ocr):
        """ステータス遷移テスト"""
        # モック設定
        mock_config.return_value = Mock()
        mock_logger.return_value = Mock()
        mock_file.return_value = Mock()
        mock_ocr.return_value = Mock()
        
        service = PDFSplitterService()
        
        # 初期状態の確認
        self.assertEqual(service.current_status, ProcessingStatus.IDLE)
        
        # ステータス更新のテスト
        service._update_status(ProcessingStatus.INITIALIZING)
        self.assertEqual(service.current_status, ProcessingStatus.INITIALIZING)
        
        service._update_status(ProcessingStatus.COMPLETED)
        self.assertEqual(service.current_status, ProcessingStatus.COMPLETED)
    
    @patch('src.service.pdf_splitter_service.OCREngine')
    @patch('src.service.pdf_splitter_service.FileManager')
    @patch('src.service.pdf_splitter_service.LoggerManager')
    @patch('src.service.pdf_splitter_service.ConfigManager')
    def test_context_manager(self, mock_config, mock_logger, mock_file, mock_ocr):
        """コンテキストマネージャーテスト"""
        # モック設定
        mock_config.return_value = Mock()
        mock_logger.return_value = Mock()
        mock_file.return_value = Mock()
        
        mock_ocr_instance = Mock()
        mock_ocr_instance.close = Mock()
        mock_ocr.return_value = mock_ocr_instance
        
        # with文での使用テスト
        with PDFSplitterService() as service:
            self.assertEqual(service.current_status, ProcessingStatus.IDLE)
        
        # クローズが呼ばれていることを確認
        mock_ocr_instance.close.assert_called_once()
    
    def test_processing_result_properties(self):
        """ProcessingResultのプロパティテスト"""
        # 成功結果
        success_result = ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            input_file=Path("test.pdf"),
            output_directory=Path("output"),
            split_files=[('file1.pdf', 2), ('file2.pdf', 3)],
            processing_time=5.0,
            total_pages=10,
            split_count=2,
            errors=[],
            warnings=[]
        )
        
        self.assertTrue(success_result.is_success)
        self.assertEqual(success_result.total_output_pages, 5)
        
        # エラー結果
        error_result = ProcessingResult(
            status=ProcessingStatus.ERROR,
            input_file=Path("test.pdf"),
            output_directory=Path("output"),
            split_files=[],
            processing_time=1.0,
            total_pages=0,
            split_count=0,
            errors=["エラーメッセージ"],
            warnings=[]
        )
        
        self.assertFalse(error_result.is_success)
        self.assertEqual(error_result.total_output_pages, 0)


if __name__ == '__main__':
    unittest.main()
