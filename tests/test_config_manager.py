"""
ConfigManagerクラスの単体テスト

設定ファイルの読み込み、検証、エラーハンドリングをテストします。
"""

import unittest
from unittest.mock import patch, mock_open
import json
import tempfile
from pathlib import Path
import sys
import os

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.config.config_manager import ConfigManager, ConfigError


class TestConfigManager(unittest.TestCase):
    """ConfigManagerのテストクラス"""
    
    def setUp(self):
        """各テストの前に実行される準備処理"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.valid_config = {
            "folders": {
                "input_directory": "./input",
                "output_directory": "./output"
            },
            "processing": {
                "split_marker_pattern": "@分割区切りページ:(.+)",
                "enable_ocr": True,
                "ocr_languages": ["jpn", "eng"],
                "max_file_size_mb": 100,
                "cache_enabled": True
            },
            "ocr": {
                "tesseract_command": "tesseract",
                "confidence_threshold": 50,
                "preprocessing": {
                    "enable_noise_removal": True,
                    "enable_deskew": True,
                    "enable_contrast_enhancement": True
                }
            },
            "logging": {
                "level": "INFO",
                "console_output": True,
                "file_output": True,
                "log_directory": "./logs",
                "max_log_files": 10,
                "max_log_size_mb": 10
            },
            "file_management": {
                "duplicate_handling": "rename",
                "filename_sanitization": True,
                "create_backup": False
            }
        }
    
    def tearDown(self):
        """各テストの後に実行される後処理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def _create_config_file(self, config_data):
        """テスト用設定ファイルを作成"""
        config_file = self.temp_dir / "test_config.json"
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)
        return config_file
    
    def test_load_valid_config(self):
        """有効な設定ファイルの読み込みテスト"""
        config_file = self._create_config_file(self.valid_config)
        manager = ConfigManager(config_file)
        
        # 基本的な読み込み確認
        self.assertEqual(manager.get_input_directory(), Path("input"))
        self.assertEqual(manager.get_output_directory(), Path("output"))
        self.assertEqual(manager.get_split_marker_pattern(), "@分割区切りページ:(.+)")
        self.assertTrue(manager.is_ocr_enabled())
    
    def test_load_nonexistent_config(self):
        """存在しない設定ファイルのテスト"""
        nonexistent_file = self.temp_dir / "nonexistent.json"
        
        with self.assertRaises(ConfigError):
            ConfigManager(nonexistent_file)
    
    def test_load_invalid_json(self):
        """無効なJSON形式の設定ファイルテスト"""
        config_file = self.temp_dir / "invalid.json"
        with open(config_file, 'w') as f:
            f.write("{ invalid json }")
        
        with self.assertRaises(ConfigError):
            ConfigManager(config_file)
    
    def test_missing_required_sections(self):
        """必須セクションが不足している設定のテスト"""
        incomplete_config = {
            "folders": {
                "input_directory": "./input"
                # output_directory が不足
            }
        }
        
        config_file = self._create_config_file(incomplete_config)
        
        with self.assertRaises(ConfigError):
            ConfigManager(config_file)
    
    def test_default_config_creation(self):
        """デフォルト設定ファイルなしでの初期化テスト"""
        manager = ConfigManager()
        
        # デフォルト値の確認
        self.assertEqual(manager.get_input_directory(), Path("input"))
        self.assertEqual(manager.get_output_directory(), Path("output"))
        self.assertTrue(manager.is_ocr_enabled())
    
    def test_get_ocr_languages(self):
        """OCR言語設定の取得テスト"""
        config_file = self._create_config_file(self.valid_config)
        manager = ConfigManager(config_file)
        
        languages = manager.get_ocr_languages()
        self.assertEqual(languages, ["jpn", "eng"])
    
    def test_get_max_file_size(self):
        """最大ファイルサイズ設定の取得テスト"""
        config_file = self._create_config_file(self.valid_config)
        manager = ConfigManager(config_file)
        
        max_size = manager.get_max_file_size_mb()
        self.assertEqual(max_size, 100)
    
    def test_get_logging_config(self):
        """ログ設定の取得テスト"""
        config_file = self._create_config_file(self.valid_config)
        manager = ConfigManager(config_file)
        
        log_config = manager.get_logging_config()
        self.assertEqual(log_config.level, "INFO")
        self.assertTrue(log_config.console_output)
        self.assertTrue(log_config.file_output)
        self.assertEqual(log_config.log_directory, Path("./logs"))
    
    def test_thread_safety(self):
        """スレッドセーフ性のテスト"""
        config_file = self._create_config_file(self.valid_config)
        manager = ConfigManager(config_file)
        
        import threading
        import time
        results = []
        
        def read_config():
            """設定読み込み処理"""
            for _ in range(10):
                input_dir = manager.get_input_directory()
                results.append(str(input_dir))
                time.sleep(0.001)
        
        # 複数スレッドで同時実行
        threads = []
        for _ in range(3):
            thread = threading.Thread(target=read_config)
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        # すべての結果が同じであることを確認
        expected = "input"  # Pathクラスは./inputをinputに正規化する
        for result in results:
            self.assertEqual(result, expected)
    
    def test_config_validation(self):
        """設定値の検証テスト"""
        # 無効な最大ファイルサイズ
        invalid_config = self.valid_config.copy()
        invalid_config["processing"]["max_file_size_mb"] = -1
        
        config_file = self._create_config_file(invalid_config)
        
        with self.assertRaises(ConfigError):
            ConfigManager(config_file)
    
    def test_path_normalization(self):
        """パスの正規化テスト"""
        config_with_paths = self.valid_config.copy()
        config_with_paths["folders"]["input_directory"] = "input/test/../test"
        config_with_paths["folders"]["output_directory"] = "./output//test/"
        
        config_file = self._create_config_file(config_with_paths)
        manager = ConfigManager(config_file)
        
        input_dir = manager.get_input_directory()
        output_dir = manager.get_output_directory()
        
        # パスが正規化されていることを確認
        self.assertEqual(input_dir, Path("input/test"))
        self.assertEqual(output_dir, Path("output/test"))
    
    def test_config_reload(self):
        """設定ファイルの再読み込みテスト"""
        config_file = self._create_config_file(self.valid_config)
        manager = ConfigManager(config_file)
        
        # 初期値の確認
        self.assertEqual(manager.get_input_directory(), Path("input"))
        
        # 設定ファイルを更新
        updated_config = self.valid_config.copy()
        updated_config["folders"]["input_directory"] = "./new_input"
        
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(updated_config, f, ensure_ascii=False, indent=2)
        
        # 再読み込み
        manager.reload()
        
        # 更新された値の確認
        self.assertEqual(manager.get_input_directory(), Path("./new_input"))
    
    def test_ocr_config_details(self):
        """OCR詳細設定のテスト"""
        config_file = self._create_config_file(self.valid_config)
        manager = ConfigManager(config_file)
        
        ocr_config = manager.get_ocr_config()
        self.assertEqual(ocr_config.tesseract_command, "tesseract")
        self.assertEqual(ocr_config.confidence_threshold, 50)
        self.assertTrue(ocr_config.preprocessing.enable_noise_removal)
        self.assertTrue(ocr_config.preprocessing.enable_deskew)
        self.assertTrue(ocr_config.preprocessing.enable_contrast_enhancement)
    
    def test_file_management_config(self):
        """ファイル管理設定のテスト"""
        config_file = self._create_config_file(self.valid_config)
        manager = ConfigManager(config_file)
        
        file_config = manager.get_file_management_config()
        self.assertEqual(file_config.duplicate_handling, "rename")
        self.assertTrue(file_config.filename_sanitization)
        self.assertFalse(file_config.create_backup)
    
    def test_config_with_unicode(self):
        """Unicode文字を含む設定のテスト"""
        unicode_config = self.valid_config.copy()
        unicode_config["folders"]["input_directory"] = "./入力フォルダ"
        unicode_config["folders"]["output_directory"] = "./出力フォルダ"
        
        config_file = self._create_config_file(unicode_config)
        manager = ConfigManager(config_file)
        
        self.assertEqual(manager.get_input_directory(), Path("./入力フォルダ"))
        self.assertEqual(manager.get_output_directory(), Path("./出力フォルダ"))
    
    def test_config_error_handling(self):
        """設定エラーの詳細テスト"""
        # 型が間違っている設定
        wrong_type_config = self.valid_config.copy()
        wrong_type_config["processing"]["enable_ocr"] = "yes"  # booleanでなくstring
        
        config_file = self._create_config_file(wrong_type_config)
        
        with self.assertRaises(ConfigError) as context:
            ConfigManager(config_file)
        
        self.assertIn("enable_ocr", str(context.exception))


if __name__ == '__main__':
    unittest.main()
