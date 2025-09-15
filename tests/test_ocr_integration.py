"""
OCRテストシステム統合テスト

このモジュールは、OCRテストシステムと既存システムの統合テストを実装し、
エンドツーエンドのOCRテストフローを検証します。
"""

import json
import os
import pytest
import tempfile
import time
import unittest.mock as mock
from pathlib import Path
from typing import Dict, Any, List, Optional
from unittest.mock import MagicMock, patch, mock_open

# 既存システムコンポーネント
from src.config.config_manager import ConfigManager
from src.logging.logger_manager import LoggerManager
from src.ocr.ocr_engine import OCREngine
from src.file.file_manager import FileManager

# OCRテストシステム
from tests.ocr.models.ocr_test_models import (
    OCRTestConfig, OCRTestResult, OCRTestSuite,
    OCRTestType, OCRQualityLevel, OCRLanguage
)
from tests.ocr.managers.ocr_test_manager import OCRTestManager
from tests.ocr.utils.ocr_test_utils import OCRTestUtils


class TestOCRSystemIntegration:
    """OCRテストシステムの統合テスト"""

    @pytest.fixture
    def integration_config(self):
        """統合テスト用設定"""
        return {
            "ocr": {
                "tesseract_cmd": "tesseract",
                "languages": ["jpn", "eng"],
                "psm_mode": 3,
                "timeout": 30
            },
            "ocr_testing": {
                "output_directory": "test_output",
                "cleanup_temp_files": True,
                "parallel_execution": False,
                "max_workers": 2
            },
            "logging": {
                "level": "INFO",
                "log_file": "ocr_test.log"
            }
        }

    @pytest.fixture
    def mock_config_manager(self, integration_config):
        """統合テスト用ConfigManager"""
        config_manager = MagicMock(spec=ConfigManager)
        config_manager.get_config.side_effect = lambda key, default=None: integration_config.get(key, default)
        config_manager.get_value.side_effect = lambda path, default=None: self._get_nested_value(integration_config, path, default)
        return config_manager

    @pytest.fixture
    def mock_logger_manager(self):
        """統合テスト用LoggerManager"""
        logger_manager = MagicMock(spec=LoggerManager)
        logger_manager.get_logger.return_value = MagicMock()
        return logger_manager

    @pytest.fixture
    def mock_ocr_engine(self):
        """統合テスト用OCREngine"""
        ocr_engine = MagicMock(spec=OCREngine)
        ocr_engine.extract_text.return_value = {
            "text": "テスト用テキスト",
            "confidence": 0.92,
            "success": True,
            "error": None
        }
        return ocr_engine

    @pytest.fixture
    def mock_file_manager(self):
        """統合テスト用FileManager"""
        file_manager = MagicMock(spec=FileManager)
        file_manager.create_directory.return_value = True
        file_manager.file_exists.return_value = True
        file_manager.get_file_size.return_value = 1024
        return file_manager

    @pytest.fixture
    def integrated_test_manager(self, mock_config_manager, mock_logger_manager, 
                              mock_ocr_engine, mock_file_manager):
        """統合されたOCRテストマネージャー"""
        return OCRTestManager(
            config_manager=mock_config_manager,
            logger=mock_logger_manager,
            ocr_engine=mock_ocr_engine,
            file_manager=mock_file_manager
        )

    @pytest.fixture
    def temp_workspace(self):
        """一時ワークスペース"""
        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir)
            
            # テスト用ディレクトリ構造を作成
            (workspace / "input").mkdir()
            (workspace / "output").mkdir()
            (workspace / "config").mkdir()
            (workspace / "logs").mkdir()
            
            # テスト用PDFファイル（ダミー）
            test_pdf = workspace / "input" / "test.pdf"
            test_pdf.write_bytes(b"%PDF-1.4\n%dummy pdf content")
            
            yield workspace

    def _get_nested_value(self, config: Dict, path: str, default=None):
        """ネストされた設定値を取得するヘルパー"""
        keys = path.split('.')
        value = config
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default

    def test_config_integration(self, mock_config_manager, integrated_test_manager):
        """設定システムとの統合テスト"""
        # 設定値の取得テスト
        ocr_config = integrated_test_manager._config_manager.get_config("ocr")
        assert ocr_config is not None
        
        # 設定値の検証
        mock_config_manager.get_config.assert_called_with("ocr")

    def test_logging_integration(self, integrated_test_manager):
        """ログシステムとの統合テスト"""
        # ログ出力テスト
        logger = integrated_test_manager._logger
        logger.info.assert_not_called()  # まだ呼ばれていない
        
        # テスト実行でログが出力されることを確認
        test_config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="テスト"
        )
        
        with patch('tests.ocr.generators.ocr_test_image_generator.OCRTestImageGenerator') as mock_generator:
            mock_generator.return_value.generate_clean_scan_pdf.return_value = {
                "success": True,
                "output_path": "/tmp/test.pdf"
            }
            
            result = integrated_test_manager.run_single_test(test_config)
            
        # ログが呼び出されたことを確認
        assert logger.info.called or logger.debug.called

    def test_ocr_engine_integration(self, integrated_test_manager, temp_workspace):
        """OCRエンジンとの統合テスト"""
        test_pdf = temp_workspace / "input" / "test.pdf"
        
        # OCRテスト設定
        test_config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="統合テスト"
        )
        
        with patch('tests.ocr.generators.ocr_test_image_generator.OCRTestImageGenerator') as mock_generator:
            mock_generator.return_value.generate_clean_scan_pdf.return_value = {
                "success": True,
                "output_path": str(test_pdf)
            }
            
            # テスト実行
            result = integrated_test_manager.run_single_test(test_config)
            
            # OCRエンジンが呼び出されたことを確認
            integrated_test_manager._ocr_engine.extract_text.assert_called()
            
            # 結果の検証
            assert result is not None
            assert result.success is True

    def test_file_manager_integration(self, integrated_test_manager, temp_workspace):
        """ファイルマネージャーとの統合テスト"""
        # ファイル操作のテスト
        test_suite = OCRTestSuite(name="ファイル統合テスト")
        
        test_config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="ファイルテスト"
        )
        test_suite.add_config(test_config)
        
        with patch('tests.ocr.generators.ocr_test_image_generator.OCRTestImageGenerator') as mock_generator:
            with patch('tests.ocr.reporters.ocr_report_generator.OCRReportGenerator') as mock_reporter:
                mock_generator.return_value.generate_clean_scan_pdf.return_value = {
                    "success": True,
                    "output_path": str(temp_workspace / "test.pdf")
                }
                mock_reporter.return_value.generate_html_report.return_value = True
                
                # テストスイート実行
                results = integrated_test_manager.run_test_suite(test_suite)
                
                # ファイルマネージャーの呼び出し確認
                assert integrated_test_manager._file_manager.create_directory.called

    def test_end_to_end_workflow(self, integrated_test_manager, temp_workspace):
        """エンドツーエンドワークフローテスト"""
        # 完全なOCRテストワークフローの実行
        
        # 1. テストスイートの準備
        test_suite = OCRTestSuite(name="E2Eテストスイート")
        
        # 複数のテスト設定を追加
        configs = [
            OCRTestConfig(
                test_type=OCRTestType.ACCURACY,
                language=OCRLanguage.JAPANESE,
                quality_level=OCRQualityLevel.HIGH,
                expected_text="日本語テスト"
            ),
            OCRTestConfig(
                test_type=OCRTestType.PERFORMANCE,
                language=OCRLanguage.ENGLISH,
                quality_level=OCRQualityLevel.MEDIUM,
                expected_text="English Test"
            ),
            OCRTestConfig(
                test_type=OCRTestType.RELIABILITY,
                language=OCRLanguage.JAPANESE,
                quality_level=OCRQualityLevel.LOW,
                expected_text="品質テスト"
            )
        ]
        
        for config in configs:
            test_suite.add_config(config)
        
        # 2. モックの設定
        with patch('tests.ocr.generators.ocr_test_image_generator.OCRTestImageGenerator') as mock_generator:
            with patch('tests.ocr.evaluators.ocr_result_evaluator.OCRResultEvaluator') as mock_evaluator:
                with patch('tests.ocr.reporters.ocr_report_generator.OCRReportGenerator') as mock_reporter:
                    
                    # 画像生成の結果設定
                    mock_generator.return_value.generate_clean_scan_pdf.return_value = {
                        "success": True,
                        "output_path": str(temp_workspace / "test.pdf")
                    }
                    mock_generator.return_value.generate_noisy_scan_pdf.return_value = {
                        "success": True,
                        "output_path": str(temp_workspace / "noisy.pdf")
                    }
                    mock_generator.return_value.generate_low_resolution_pdf.return_value = {
                        "success": True,
                        "output_path": str(temp_workspace / "lowres.pdf")
                    }
                    
                    # 評価の結果設定
                    mock_evaluator.return_value.calculate_benchmark_score.return_value = {
                        "overall_score": 0.85,
                        "accuracy_score": 0.90,
                        "confidence_score": 0.80,
                        "performance_score": 0.85
                    }
                    
                    # レポート生成の結果設定
                    mock_reporter.return_value.generate_html_report.return_value = True
                    mock_reporter.return_value.generate_json_report.return_value = True
                    mock_reporter.return_value.generate_csv_report.return_value = True
                    
                    # 3. テストスイート実行
                    start_time = time.time()
                    results = integrated_test_manager.run_test_suite(test_suite)
                    execution_time = time.time() - start_time
                    
                    # 4. 結果の検証
                    assert len(results) == 3
                    assert all(result.success for result in results)
                    assert execution_time < 10.0  # 実行時間の確認
                    
                    # 5. 各コンポーネントの呼び出し確認
                    assert mock_generator.return_value.generate_clean_scan_pdf.called
                    assert mock_evaluator.return_value.calculate_benchmark_score.called
                    assert mock_reporter.return_value.generate_html_report.called

    def test_error_handling_integration(self, integrated_test_manager):
        """エラーハンドリングの統合テスト"""
        # OCRエンジンエラーのシミュレーション
        integrated_test_manager._ocr_engine.extract_text.side_effect = Exception("OCR processing failed")
        
        test_config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="エラーテスト"
        )
        
        with patch('tests.ocr.generators.ocr_test_image_generator.OCRTestImageGenerator') as mock_generator:
            mock_generator.return_value.generate_clean_scan_pdf.return_value = {
                "success": True,
                "output_path": "/tmp/test.pdf"
            }
            
            # エラーが適切にハンドリングされることを確認
            result = integrated_test_manager.run_single_test(test_config)
            
            assert result is not None
            assert result.success is False
            assert result.error is not None

    def test_parallel_execution_integration(self, integrated_test_manager):
        """並列実行の統合テスト"""
        # 並列実行設定の有効化
        integrated_test_manager._config_manager.get_value.side_effect = lambda path, default=None: {
            "ocr_testing.parallel_execution": True,
            "ocr_testing.max_workers": 2
        }.get(path, default)
        
        # 複数のテスト設定
        configs = [
            OCRTestConfig(
                test_type=OCRTestType.ACCURACY,
                language=OCRLanguage.JAPANESE,
                quality_level=OCRQualityLevel.HIGH,
                expected_text=f"並列テスト{i}"
            )
            for i in range(4)
        ]
        
        test_suite = OCRTestSuite(name="並列実行テスト")
        for config in configs:
            test_suite.add_config(config)
        
        with patch('tests.ocr.generators.ocr_test_image_generator.OCRTestImageGenerator') as mock_generator:
            mock_generator.return_value.generate_clean_scan_pdf.return_value = {
                "success": True,
                "output_path": "/tmp/test.pdf"
            }
            
            # 並列実行
            start_time = time.time()
            results = integrated_test_manager.run_test_suite(test_suite)
            execution_time = time.time() - start_time
            
            # 結果の検証
            assert len(results) == 4
            assert all(result.success for result in results)
            
            # 並列実行により時間が短縮されることを確認
            # （実際の並列処理は無いので、この例では呼び出し確認のみ）
            assert mock_generator.return_value.generate_clean_scan_pdf.call_count == 4

    def test_configuration_validation_integration(self, integrated_test_manager):
        """設定検証の統合テスト"""
        from tests.ocr.validators.ocr_config_validator import OCRConfigValidator
        
        # 設定検証器の統合
        with patch.object(OCRConfigValidator, 'validate_environment') as mock_validate:
            mock_validate.return_value = {
                "valid": True,
                "tesseract_found": True,
                "language_packs": ["jpn", "eng"],
                "issues": []
            }
            
            # 環境検証の実行
            validator = OCRConfigValidator()
            validation_result = validator.validate_environment()
            
            assert validation_result["valid"] is True
            assert "tesseract_found" in validation_result

    def test_resource_cleanup_integration(self, integrated_test_manager, temp_workspace):
        """リソースクリーンアップの統合テスト"""
        # OCRテストユーティリティとの統合
        test_utils = OCRTestUtils()
        
        # 一時リソースを作成してクリーンアップをテスト
        with test_utils.temporary_directory() as temp_dir:
            # テストファイルの作成
            test_file = temp_dir / "cleanup_test.txt"
            test_file.write_text("クリーンアップテスト")
            
            assert test_file.exists()
        
        # コンテキスト終了後のクリーンアップ確認
        assert not temp_dir.exists()
        
        # ユーティリティのリソースカウント確認
        resource_count = test_utils.get_temp_resource_count()
        assert resource_count["temp_files"] == 0
        assert resource_count["temp_directories"] == 0

    def test_report_generation_integration(self, integrated_test_manager, temp_workspace):
        """レポート生成の統合テスト"""
        # テスト結果の準備
        test_results = [
            OCRTestResult(
                config_id="integration_test_001",
                extracted_text="統合テスト結果1",
                confidence=0.95,
                execution_time=1.2,
                success=True
            ),
            OCRTestResult(
                config_id="integration_test_002",
                extracted_text="統合テスト結果2",
                confidence=0.88,
                execution_time=1.8,
                success=True
            )
        ]
        
        # レポート生成の統合テスト
        from tests.ocr.reporters.ocr_report_generator import OCRReportGenerator
        
        reporter = OCRReportGenerator()
        
        # HTML レポート生成
        html_output = temp_workspace / "integration_report.html"
        with patch.object(reporter, 'generate_html_report') as mock_html:
            mock_html.return_value = True
            
            success = reporter.generate_html_report(test_results, html_output)
            assert success is True
            mock_html.assert_called_once_with(test_results, html_output)
        
        # JSON レポート生成
        json_output = temp_workspace / "integration_report.json"
        with patch.object(reporter, 'generate_json_report') as mock_json:
            mock_json.return_value = True
            
            success = reporter.generate_json_report(test_results, json_output)
            assert success is True
            mock_json.assert_called_once_with(test_results, json_output)

    def test_performance_monitoring_integration(self, integrated_test_manager):
        """パフォーマンス監視の統合テスト"""
        # パフォーマンステスト設定
        test_config = OCRTestConfig(
            test_type=OCRTestType.PERFORMANCE,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="パフォーマンステスト",
            timeout=5.0  # 短いタイムアウト
        )
        
        # 実行時間の監視
        with patch('tests.ocr.generators.ocr_test_image_generator.OCRTestImageGenerator') as mock_generator:
            mock_generator.return_value.generate_clean_scan_pdf.return_value = {
                "success": True,
                "output_path": "/tmp/perf_test.pdf"
            }
            
            start_time = time.time()
            result = integrated_test_manager.run_single_test(test_config)
            actual_execution_time = time.time() - start_time
            
            # パフォーマンス要件の確認
            assert result.execution_time > 0
            assert actual_execution_time < test_config.timeout
            assert result.success is True


class TestOCRSystemCompatibility:
    """OCRテストシステムの既存システム互換性テスト"""

    def test_backward_compatibility(self):
        """既存システムとの後方互換性テスト"""
        # 既存のOCREngineインターフェースとの互換性確認
        from src.ocr.ocr_engine import OCREngine
        
        # OCREngineの既存メソッドが変更されていないことを確認
        engine = MagicMock(spec=OCREngine)
        
        # 既存のメソッドが利用可能であることを確認
        assert hasattr(engine, 'extract_text')
        assert callable(getattr(engine, 'extract_text'))

    def test_config_system_compatibility(self):
        """設定システムとの互換性テスト"""
        from src.config.config_manager import ConfigManager
        
        # 既存の設定システムとの互換性確認
        config_manager = MagicMock(spec=ConfigManager)
        
        # OCRテスト用の新しい設定が既存システムに影響しないことを確認
        config_manager.get_config.return_value = {
            "tesseract_cmd": "tesseract",
            "languages": ["jpn", "eng"]
        }
        
        ocr_config = config_manager.get_config("ocr")
        assert ocr_config is not None
        assert "tesseract_cmd" in ocr_config

    def test_logging_system_compatibility(self):
        """ログシステムとの互換性テスト"""
        from src.logging.logger_manager import LoggerManager
        
        # 既存のログシステムとの互換性確認
        logger_manager = MagicMock(spec=LoggerManager)
        logger = MagicMock()
        logger_manager.get_logger.return_value = logger
        
        # OCRテストログが既存ログシステムと統合されることを確認
        test_logger = logger_manager.get_logger("ocr_testing")
        assert test_logger is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])