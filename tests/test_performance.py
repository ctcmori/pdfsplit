"""
パフォーマンステスト - PDFSplitterアプリケーションのパフォーマンス検証

処理速度、メモリ使用量、スループットなどをテストします。
"""

import unittest
import tempfile
import shutil
import sys
import time
import threading
import psutil
import os
from pathlib import Path
from unittest.mock import Mock, patch
import gc

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.service.pdf_splitter_service import PDFSplitterService, ProcessingStatus
from src.config.config_manager import ConfigManager


class TestPDFSplitterPerformance(unittest.TestCase):
    """PDFSplitterのパフォーマンステストクラス"""
    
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
        
        # パフォーマンステスト用設定
        cls._create_performance_config()
        cls._create_performance_test_files()
    
    @classmethod
    def tearDownClass(cls):
        """テストクラス全体の後処理"""
        shutil.rmtree(cls.test_root, ignore_errors=True)
    
    @classmethod
    def _create_performance_config(cls):
        """パフォーマンステスト用設定の作成"""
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
                    "enhance_image": False,  # パフォーマンス重視
                    "remove_noise": False,
                    "correct_skew": False
                }
            },
            "logging": {
                "level": "ERROR",  # 最小限のログ
                "console_output": False,
                "file_output": True,
                "log_file": str(cls.test_root / "performance.log")
            },
            "file_management": {
                "overwrite_existing": True,
                "create_subdirectories": False,
                "backup_original": False
            },
            "performance": {
                "max_memory_mb": 256,
                "processing_timeout_seconds": 60,
                "batch_size": 50
            }
        }
        
        import json
        with open(cls.config_file, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)
    
    @classmethod
    def _create_performance_test_files(cls):
        """パフォーマンステスト用ファイルの作成"""
        # 小さなファイル（1KB）
        cls.small_pdf = cls.input_dir / "small.pdf"
        cls.small_pdf.write_text("Small PDF content", encoding='utf-8')
        
        # 中程度のファイル（100KB模擬）
        cls.medium_pdf = cls.input_dir / "medium.pdf"
        medium_content = "Medium PDF content " * 1000
        cls.medium_pdf.write_text(medium_content, encoding='utf-8')
        
        # 大きなファイル（1MB模擬）
        cls.large_pdf = cls.input_dir / "large.pdf"
        large_content = "Large PDF content " * 10000
        cls.large_pdf.write_text(large_content, encoding='utf-8')
        
        # バッチ処理用ファイル群
        cls.batch_files = []
        for i in range(10):
            batch_file = cls.input_dir / f"batch_{i:03d}.pdf"
            batch_file.write_text(f"Batch file {i} content", encoding='utf-8')
            cls.batch_files.append(batch_file)
    
    def setUp(self):
        """各テストの初期化"""
        # 出力ディレクトリをクリア
        if self.output_dir.exists():
            shutil.rmtree(self.output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # メモリ使用量をリセット
        gc.collect()
    
    def _get_memory_usage(self):
        """現在のメモリ使用量を取得（MB）"""
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    
    def _create_mock_pdf_reader(self, page_count=1):
        """指定されたページ数のモックPDFReaderを作成"""
        mock_reader = Mock()
        mock_pages = []
        
        for i in range(page_count):
            mock_page = Mock()
            mock_page.extract_text.return_value = f"ページ {i+1} の内容"
            mock_pages.append(mock_page)
        
        mock_reader.pages = mock_pages
        mock_reader.is_encrypted = False
        return mock_reader
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_single_file_processing_performance(self, mock_pdf_reader):
        """単一ファイル処理のパフォーマンステスト"""
        # 小さなPDFのモック（10ページ）
        mock_pdf_reader.return_value = self._create_mock_pdf_reader(10)
        
        service = PDFSplitterService()
        
        # 処理時間の測定
        start_time = time.time()
        initial_memory = self._get_memory_usage()
        
        result = service.process_pdf(self.small_pdf)
        
        end_time = time.time()
        final_memory = self._get_memory_usage()
        
        processing_time = end_time - start_time
        memory_increase = final_memory - initial_memory
        
        # パフォーマンス要件の確認
        self.assertLess(processing_time, 5.0, "10ページの処理は5秒以内に完了する必要があります")
        self.assertLess(memory_increase, 50.0, "メモリ増加は50MB以下である必要があります")
        
        # 結果の正常性確認
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertGreater(result.processing_time, 0)
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_large_file_processing_performance(self, mock_pdf_reader):
        """大きなファイル処理のパフォーマンステスト"""
        # 大きなPDFのモック（100ページ）
        mock_pdf_reader.return_value = self._create_mock_pdf_reader(100)
        
        service = PDFSplitterService()
        
        # 処理時間の測定
        start_time = time.time()
        initial_memory = self._get_memory_usage()
        
        result = service.process_pdf(self.large_pdf)
        
        end_time = time.time()
        final_memory = self._get_memory_usage()
        
        processing_time = end_time - start_time
        memory_increase = final_memory - initial_memory
        
        # パフォーマンス要件の確認
        self.assertLess(processing_time, 30.0, "100ページの処理は30秒以内に完了する必要があります")
        self.assertLess(memory_increase, 200.0, "メモリ増加は200MB以下である必要があります")
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_batch_processing_performance(self, mock_pdf_reader):
        """バッチ処理のパフォーマンステスト"""
        # 各ファイル5ページのモック
        mock_pdf_reader.return_value = self._create_mock_pdf_reader(5)
        
        service = PDFSplitterService()
        
        # バッチ処理時間の測定
        start_time = time.time()
        initial_memory = self._get_memory_usage()
        
        results = service.batch_process(self.input_dir)
        
        end_time = time.time()
        final_memory = self._get_memory_usage()
        
        processing_time = end_time - start_time
        memory_increase = final_memory - initial_memory
        
        # パフォーマンス要件の確認
        files_processed = len([r for r in results if r.status == ProcessingStatus.COMPLETED])
        avg_time_per_file = processing_time / max(files_processed, 1)
        
        self.assertLess(avg_time_per_file, 2.0, "ファイル1つあたりの平均処理時間は2秒以下である必要があります")
        self.assertLess(memory_increase, 300.0, "バッチ処理でのメモリ増加は300MB以下である必要があります")
        self.assertGreater(files_processed, 0, "少なくとも1つのファイルが正常に処理される必要があります")
    
    def test_concurrent_processing_performance(self):
        """並行処理のパフォーマンステスト"""
        import queue
        
        results_queue = queue.Queue()
        start_time = time.time()
        
        def worker_function(worker_id):
            """ワーカー関数"""
            with patch('src.pdf.pdf_processor.PdfReader') as mock_reader:
                mock_reader.return_value = self._create_mock_pdf_reader(5)
                
                service = PDFSplitterService()
                result = service.process_pdf(self.small_pdf)
                results_queue.put((worker_id, result, time.time()))
        
        # 5つの並行スレッドを開始
        threads = []
        thread_count = 5
        
        for i in range(thread_count):
            thread = threading.Thread(target=worker_function, args=(i,))
            threads.append(thread)
            thread.start()
        
        # 全スレッドの完了を待機
        for thread in threads:
            thread.join(timeout=30.0)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # 結果の収集
        results = []
        while not results_queue.empty():
            results.append(results_queue.get())
        
        # パフォーマンス要件の確認
        self.assertEqual(len(results), thread_count, "全スレッドが正常に完了する必要があります")
        self.assertLess(total_time, 15.0, "5つの並行処理は15秒以内に完了する必要があります")
        
        # 各スレッドの結果確認
        for worker_id, result, completion_time in results:
            self.assertEqual(result.status, ProcessingStatus.COMPLETED)
    
    def test_memory_usage_stability(self):
        """メモリ使用量の安定性テスト"""
        initial_memory = self._get_memory_usage()
        memory_readings = [initial_memory]
        
        # 複数回の処理を実行
        for i in range(10):
            with patch('src.pdf.pdf_processor.PdfReader') as mock_reader:
                mock_reader.return_value = self._create_mock_pdf_reader(10)
                
                service = PDFSplitterService()
                result = service.process_pdf(self.medium_pdf)
                
                # メモリ使用量を記録
                current_memory = self._get_memory_usage()
                memory_readings.append(current_memory)
                
                # ガベージコレクション
                del service
                gc.collect()
        
        # メモリ使用量の分析
        max_memory = max(memory_readings)
        final_memory = memory_readings[-1]
        memory_growth = final_memory - initial_memory
        
        # メモリリークのチェック
        self.assertLess(memory_growth, 100.0, "メモリ増加は100MB以下である必要があります")
        self.assertLess(max_memory - initial_memory, 150.0, "最大メモリ使用量は150MB以下である必要があります")
    
    def test_processing_throughput(self):
        """処理スループットのテスト"""
        with patch('src.pdf.pdf_processor.PdfReader') as mock_reader:
            mock_reader.return_value = self._create_mock_pdf_reader(3)
            
            service = PDFSplitterService()
            
            # 複数ファイルの連続処理
            start_time = time.time()
            processed_files = 0
            
            for pdf_file in self.batch_files[:5]:  # 5ファイルを処理
                result = service.process_pdf(pdf_file)
                if result.status == ProcessingStatus.COMPLETED:
                    processed_files += 1
            
            end_time = time.time()
            total_time = end_time - start_time
            
            # スループットの計算
            throughput = processed_files / total_time  # ファイル/秒
            
            # スループット要件の確認
            self.assertGreater(throughput, 0.5, "スループットは0.5ファイル/秒以上である必要があります")
            self.assertGreater(processed_files, 0, "少なくとも1つのファイルが処理される必要があります")
    
    def test_cpu_usage_efficiency(self):
        """CPU使用効率のテスト"""
        process = psutil.Process(os.getpid())
        
        # CPU使用率の監視開始
        cpu_percent_start = process.cpu_percent()
        
        with patch('src.pdf.pdf_processor.PdfReader') as mock_reader:
            mock_reader.return_value = self._create_mock_pdf_reader(20)
            
            service = PDFSplitterService()
            
            # 処理実行
            start_time = time.time()
            result = service.process_pdf(self.large_pdf)
            processing_time = time.time() - start_time
            
            # CPU使用率の測定
            time.sleep(0.1)  # CPU使用率の安定化待機
            cpu_percent_end = process.cpu_percent()
        
        # CPU効率の確認
        # 処理が実際に実行されたことを確認
        self.assertGreater(processing_time, 0.01, "処理時間が記録されている必要があります")
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
    
    @patch('src.pdf.pdf_processor.PdfReader')
    def test_error_handling_performance(self, mock_pdf_reader):
        """エラーハンドリングのパフォーマンステスト"""
        # エラーを発生させるモック
        mock_pdf_reader.side_effect = Exception("テストエラー")
        
        service = PDFSplitterService()
        
        # エラー処理時間の測定
        start_time = time.time()
        result = service.process_pdf(self.small_pdf)
        error_handling_time = time.time() - start_time
        
        # エラーハンドリングの効率性確認
        self.assertLess(error_handling_time, 1.0, "エラーハンドリングは1秒以内に完了する必要があります")
        self.assertEqual(result.status, ProcessingStatus.ERROR)
        self.assertGreater(len(result.errors), 0)
    
    def test_service_initialization_performance(self):
        """サービス初期化のパフォーマンステスト"""
        initialization_times = []
        
        # 複数回の初期化時間を測定
        for i in range(5):
            start_time = time.time()
            service = PDFSplitterService()
            initialization_time = time.time() - start_time
            initialization_times.append(initialization_time)
            
            # 統計情報の取得も含める
            stats = service.get_processing_statistics()
            self.assertIsNotNone(stats)
        
        # 平均初期化時間の確認
        avg_init_time = sum(initialization_times) / len(initialization_times)
        max_init_time = max(initialization_times)
        
        self.assertLess(avg_init_time, 1.0, "平均初期化時間は1秒以下である必要があります")
        self.assertLess(max_init_time, 2.0, "最大初期化時間は2秒以下である必要があります")
    
    def test_configuration_loading_performance(self):
        """設定読み込みのパフォーマンステスト"""
        loading_times = []
        
        # 複数回の設定読み込み時間を測定
        for i in range(10):
            start_time = time.time()
            config_manager = ConfigManager(self.config_file)
            loading_time = time.time() - start_time
            loading_times.append(loading_time)
            
            # 設定値の取得も含める
            input_dir = config_manager.get_input_directory()
            self.assertIsNotNone(input_dir)
        
        # 平均読み込み時間の確認
        avg_loading_time = sum(loading_times) / len(loading_times)
        max_loading_time = max(loading_times)
        
        self.assertLess(avg_loading_time, 0.1, "平均設定読み込み時間は0.1秒以下である必要があります")
        self.assertLess(max_loading_time, 0.5, "最大設定読み込み時間は0.5秒以下である必要があります")


if __name__ == '__main__':
    # パフォーマンステストの実行
    unittest.main(verbosity=2)
