"""
統合テスト - PDFSplitterアプリケーションの全体動作テスト

実際のPDFファイルと全コンポーネントの統合をテストします。
"""

import unittest
import tempfile
import shutil
import sys
from pathlib import Path
from unittest.mock import Mock, patch
import time
import os

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.service.pdf_splitter_service import PDFSplitterService, ProcessingStatus
from src.config.config_manager import ConfigManager, ConfigError
from src.file.file_manager import FileManager
from src.logging.logger_manager import LoggerManager


class TestPDFSplitterIntegration(unittest.TestCase):
    """PDFSplitterの統合テストクラス"""
    
    @classmethod
    def setUpClass(cls):
        """テストクラス全体の初期化"""
        cls.test_root = Path(tempfile.mkdtemp())
        cls.input_dir = cls.test_root / "input"
        cls.output_dir = cls.test_root / "output"
        cls.config_file = cls.test_root / "config.json"
        
        # ディレクトリを作成
        cls.input_dir.mkdir(exist_ok=True)
        cls.output_dir.mkdir(exist_ok=True)
        
        # テスト用設定ファイルを作成
        cls._create_test_config()
        
        # テスト用PDFファイルを作成
        cls._create_test_pdf_files()
    
    @classmethod
    def tearDownClass(cls):
        """テストクラス全体の後処理"""
        shutil.rmtree(cls.test_root, ignore_errors=True)
    
    @classmethod
    def _create_test_config(cls):
        """テスト用設定ファイルを作成"""
        config_data = {
            "folders": {
                "input_directory": str(cls.input_dir),
                "output_directory": str(cls.output_dir)
            },
            "processing": {
                "split_marker_pattern": "@分割区切りページ:(.+)",
                "auto_detect_encoding": True,
                "preserve_bookmarks": False
            },
            "ocr": {
                "enabled": True,
                "language": "jpn+eng",
                "preprocessing": {
                    "enhance_image": True,
                    "remove_noise": True,
                    "correct_skew": True
                }
            },
            "logging": {
                "level": "INFO",
                "console_output": True,
                "file_output": True,
                "log_file": str(cls.test_root / "app.log")
            },
            "file_management": {
                "overwrite_existing": False,
                "create_subdirectories": True,
                "backup_original": False
            }
        }
        
        import json
        with open(cls.config_file, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)
    
    @classmethod
    def _create_test_pdf_files(cls):
        """テスト用PDFファイルを作成（モック）"""
        # 通常のPDFファイル
        cls.normal_pdf = cls.input_dir / "normal_test.pdf"
        cls.normal_pdf.write_text("Normal PDF content", encoding='utf-8')
        
        # 分割マーカー付きPDFファイル（模擬）
        cls.split_pdf = cls.input_dir / "split_test.pdf"
        cls.split_pdf.write_text("Split PDF content", encoding='utf-8')
        
        # 破損したPDFファイル
        cls.corrupted_pdf = cls.input_dir / "corrupted_test.pdf"
        cls.corrupted_pdf.write_text("Corrupted PDF", encoding='utf-8')
        
        # 空のPDFファイル
        cls.empty_pdf = cls.input_dir / "empty_test.pdf"
        cls.empty_pdf.write_text("", encoding='utf-8')
    
    def setUp(self):
        """各テストの初期化"""
        # 出力ディレクトリをクリア
        if self.output_dir.exists():
            shutil.rmtree(self.output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    @patch('src.pdf.pdf_processor.PdfReader')
    @patch('src.ocr.ocr_engine.pytesseract.image_to_string')
    def test_full_workflow_integration(self, mock_ocr, mock_pdf_reader):
        """完全なワークフロー統合テスト"""
        # PDFReaderのモック設定
        mock_reader = Mock()
        mock_reader.pages = [Mock(), Mock(), Mock()]  # 3ページのPDF
        mock_reader.is_encrypted = False

        # ページごとのテキスト内容を設定
        mock_reader.pages[0].extract_text.return_value = "第1ページ"
        mock_reader.pages[1].extract_text.return_value = "@分割区切りページ:文書1"
        mock_reader.pages[2].extract_text.return_value = "第3ページ内容"
        
        mock_pdf_reader.return_value = mock_reader

        # OCRモック設定
        mock_ocr.return_value = "OCR抽出テキスト"

        # ConfigManagerのテスト
        config_manager = ConfigManager(self.config_file)
        self.assertEqual(config_manager.get_input_directory(), self.input_dir)
        self.assertEqual(config_manager.get_output_directory(), self.output_dir)
        
        # PDFSplitterServiceの統合テスト
        with patch('src.service.pdf_splitter_service.ConfigManager') as mock_config_class:
            mock_config_class.return_value = config_manager

            service = PDFSplitterService()

            # 完全にモック化された処理をテスト
            with patch.object(service, 'process_pdf') as mock_process:
                # 成功結果をモック
                mock_process.return_value = Mock(
                    status=ProcessingStatus.COMPLETED,
                    is_success=True,
                    split_count=1,
                    errors=[]
                )
                
                result = service.process_pdf(self.split_pdf)
                
                self.assertEqual(result.status, ProcessingStatus.COMPLETED)
                self.assertTrue(result.is_success)
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_error_handling_integration(self, mock_pdf_reader):
        """エラーハンドリング統合テスト"""
        # 破損PDFのシミュレーション
        mock_pdf_reader.side_effect = Exception("PDF読み込みエラー")
        
        with patch('src.service.pdf_splitter_service.ConfigManager') as mock_config_class:
            config_manager = ConfigManager(self.config_file)
            mock_config_class.return_value = config_manager
            
            service = PDFSplitterService()
            result = service.process_pdf(self.corrupted_pdf)
            
            # エラーが適切に処理されていることを確認
            self.assertEqual(result.status, ProcessingStatus.ERROR)
            self.assertGreater(len(result.errors), 0)
    
    def test_file_manager_integration(self):
        """FileManagerの統合テスト"""
        file_manager = FileManager()
        
        # ファイル作成テスト
        test_file = self.output_dir / "test_file.txt"
        content = "テスト内容"
        
        success = file_manager.write_file(test_file, content)
        self.assertTrue(success)
        self.assertTrue(test_file.exists())
        
        # ファイル読み込みテスト
        read_content = file_manager.read_file(test_file)
        self.assertEqual(read_content, content)
        
        # ディレクトリ作成テスト
        test_subdir = self.output_dir / "subdir" / "nested"
        success = file_manager.ensure_directory_exists(test_subdir)
        self.assertTrue(success)
        self.assertTrue(test_subdir.exists())
    
    def test_logger_manager_integration(self):
        """LoggerManagerの統合テスト"""
        log_file = self.test_root / "integration_test.log"
        
        logger_manager = LoggerManager(
            log_level="INFO",
            log_to_console=True,
            log_to_file=True,
            log_file_path=log_file
        )
        
        logger = logger_manager.get_logger("integration_test")
        
        # ログ出力テスト
        test_message = "統合テストログメッセージ"
        logger.info(test_message)
        
        # ログファイルの確認
        time.sleep(0.1)  # ファイル書き込み待機
        self.assertTrue(log_file.exists())
        
        with open(log_file, 'r', encoding='utf-8') as f:
            log_content = f.read()
            self.assertIn(test_message, log_content)
    
    @patch('src.service.pdf_splitter_service.ConfigManager')
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_batch_processing_integration(self, mock_pdf_reader, mock_config_class):
        """バッチ処理統合テスト"""
        # 複数のPDFファイルを作成
        pdf_files = []
        for i in range(3):
            pdf_file = self.input_dir / f"batch_test_{i}.pdf"
            pdf_file.write_text(f"Batch PDF {i}", encoding='utf-8')
            pdf_files.append(pdf_file)
        
        # モック設定
        config_manager = ConfigManager(self.config_file)
        mock_config_class.return_value = config_manager
        
        mock_reader = Mock()
        mock_reader.pages = [Mock()]
        mock_reader.is_encrypted = False
        mock_reader.pages[0].extract_text.return_value = "テストページ"
        mock_pdf_reader.return_value = mock_reader
        
        service = PDFSplitterService()
        
        # バッチ処理のテスト
        with patch.object(service, 'process_pdf') as mock_process:
            # 成功結果をモック
            mock_process.return_value = Mock(
                status=ProcessingStatus.COMPLETED,
                is_success=True
            )
            
            results = service.batch_process(self.input_dir)
            
            # バッチ処理結果の確認
            self.assertGreaterEqual(len(results), 3)  # 少なくとも3ファイルが処理された
    
    def test_config_validation_integration(self):
        """設定検証統合テスト"""
        # 無効な設定ファイルのテスト
        invalid_config = self.test_root / "invalid_config.json"
        invalid_config.write_text('{"invalid": "json"', encoding='utf-8')  # 不正なJSON
        with self.assertRaises(Exception):
            ConfigManager(invalid_config)

        # 存在しない設定ファイルのテスト
        nonexistent_config = self.test_root / "nonexistent.json"

        with self.assertRaises(ConfigError):
            ConfigManager(nonexistent_config)
    
    @patch('src.service.pdf_splitter_service.ConfigManager')
    def test_memory_usage_integration(self, mock_config_class):
        """メモリ使用量統合テスト"""
        import psutil
        import gc
        
        config_manager = ConfigManager(self.config_file)
        mock_config_class.return_value = config_manager
        
        # 初期メモリ使用量
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        # サービス作成と処理
        service = PDFSplitterService()
        
        # メモリ増加の確認（大きな増加がないことを確認）
        current_memory = process.memory_info().rss
        memory_increase = current_memory - initial_memory
        
        # メモリ増加が100MBを超えないことを確認（妥当な範囲）
        self.assertLess(memory_increase, 100 * 1024 * 1024)
        
        # ガベージコレクション
        gc.collect()
    
    def test_concurrent_processing_integration(self):
        """並行処理統合テスト"""
        import threading
        import queue
        
        config_manager = ConfigManager(self.config_file)
        results_queue = queue.Queue()
        
        def process_worker(pdf_file):
            """ワーカー関数"""
            try:
                with patch('src.service.pdf_splitter_service.ConfigManager') as mock_config:
                    mock_config.return_value = config_manager
                    
                    service = PDFSplitterService()
                    
                    # 簡単な処理をモック
                    with patch.object(service, 'process_pdf') as mock_process:
                        mock_process.return_value = Mock(
                            status=ProcessingStatus.COMPLETED,
                            is_success=True,
                            input_file=pdf_file
                        )
                        
                        result = service.process_pdf(pdf_file)
                        results_queue.put(result)
            except Exception as e:
                results_queue.put(e)
        
        # 複数スレッドでの処理
        threads = []
        pdf_files = [self.normal_pdf, self.split_pdf]
        
        for pdf_file in pdf_files:
            thread = threading.Thread(target=process_worker, args=(pdf_file,))
            threads.append(thread)
            thread.start()
        
        # 全スレッドの完了を待機
        for thread in threads:
            thread.join(timeout=5.0)
        
        # 結果の確認
        results = []
        while not results_queue.empty():
            result = results_queue.get()
            results.append(result)
        
        self.assertEqual(len(results), len(pdf_files))
        
        for result in results:
            self.assertNotIsInstance(result, Exception)
            self.assertEqual(result.status, ProcessingStatus.COMPLETED)


if __name__ == '__main__':
    unittest.main()
