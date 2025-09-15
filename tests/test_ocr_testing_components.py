"""
OCRテストコンポーネント用単体テスト

このモジュールは、OCRテストシステムの各コンポーネントの包括的な
単体テストを実装し、システムの信頼性と品質を確保します。
"""

import json
import os
import pytest
import tempfile
import unittest.mock as mock
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import MagicMock, patch, mock_open

# OCRテストコンポーネントのインポート
from tests.ocr.models.ocr_test_models import (
    OCRTestConfig, OCRTestResult, OCRTestSuite,
    OCRTestType, OCRQualityLevel, OCRLanguage
)
from tests.ocr.generators.ocr_test_image_generator import OCRTestImageGenerator
from tests.ocr.executors.ocr_test_executor import OCRTestExecutor
from tests.ocr.evaluators.ocr_result_evaluator import OCRResultEvaluator
from tests.ocr.reporters.ocr_report_generator import OCRReportGenerator
from tests.ocr.managers.ocr_test_manager import OCRTestManager
from tests.ocr.validators.ocr_config_validator import OCRConfigValidator
from tests.ocr.utils.ocr_test_utils import OCRTestUtils


class TestOCRTestModels:
    """OCRテストデータモデルのテスト"""

    def test_ocr_test_config_creation(self):
        """OCRテスト設定の作成テスト"""
        config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="テストテキスト"
        )
        
        assert config.test_type == OCRTestType.ACCURACY
        assert config.language == OCRLanguage.JAPANESE
        assert config.quality_level == OCRQualityLevel.HIGH
        assert config.expected_text == "テストテキスト"
        assert config.timeout == 30.0
        assert config.psm_mode == 3

    def test_ocr_test_config_validation(self):
        """OCRテスト設定の検証テスト"""
        # 有効な設定
        config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="テスト"
        )
        assert config.is_valid()

        # 無効な設定（空のexpected_text）
        config_invalid = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text=""
        )
        assert not config_invalid.is_valid()

    def test_ocr_test_result_creation(self):
        """OCRテスト結果の作成テスト"""
        result = OCRTestResult(
            config_id="test_001",
            extracted_text="抽出されたテキスト",
            confidence=0.95,
            execution_time=1.5,
            success=True
        )
        
        assert result.config_id == "test_001"
        assert result.extracted_text == "抽出されたテキスト"
        assert result.confidence == 0.95
        assert result.execution_time == 1.5
        assert result.success is True

    def test_ocr_test_suite_creation(self):
        """OCRテストスイートの作成テスト"""
        suite = OCRTestSuite(name="テストスイート1")
        
        config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="テスト"
        )
        
        suite.add_config(config)
        assert len(suite.configs) == 1
        assert suite.configs[0] == config


class TestOCRTestImageGenerator:
    """OCRテスト画像生成器のテスト"""

    @pytest.fixture
    def generator(self):
        """テスト用の画像生成器"""
        return OCRTestImageGenerator()

    @pytest.fixture
    def temp_dir(self):
        """一時ディレクトリ"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    def test_generator_initialization(self, generator):
        """画像生成器の初期化テスト"""
        assert generator is not None
        assert hasattr(generator, 'generate_clean_scan_pdf')
        assert hasattr(generator, 'generate_noisy_scan_pdf')

    @patch('tests.ocr.generators.ocr_test_image_generator.Image')
    @patch('tests.ocr.generators.ocr_test_image_generator.Canvas')
    def test_clean_scan_pdf_generation(self, mock_canvas, mock_image, generator, temp_dir):
        """クリーンスキャンPDF生成テスト"""
        mock_canvas_instance = MagicMock()
        mock_canvas.return_value = mock_canvas_instance
        
        output_path = temp_dir / "clean_scan.pdf"
        
        # 生成メソッドの実行
        result = generator.generate_clean_scan_pdf(
            text="テストテキスト",
            output_path=output_path
        )
        
        # 結果の検証
        assert result["success"] is True
        assert "output_path" in result

    @patch('tests.ocr.generators.ocr_test_image_generator.Image')
    def test_noisy_scan_pdf_generation(self, mock_image, generator, temp_dir):
        """ノイズありスキャンPDF生成テスト"""
        mock_image_instance = MagicMock()
        mock_image.new.return_value = mock_image_instance
        
        output_path = temp_dir / "noisy_scan.pdf"
        
        result = generator.generate_noisy_scan_pdf(
            text="テストテキスト",
            noise_level=0.3,
            output_path=output_path
        )
        
        assert result["success"] is True

    def test_low_resolution_pdf_generation(self, generator, temp_dir):
        """低解像度PDF生成テスト"""
        output_path = temp_dir / "low_res.pdf"
        
        result = generator.generate_low_resolution_pdf(
            text="テストテキスト",
            dpi=72,
            output_path=output_path
        )
        
        assert result["success"] is True


class TestOCRTestExecutor:
    """OCRテスト実行エンジンのテスト"""

    @pytest.fixture
    def mock_ocr_engine(self):
        """モックOCRエンジン"""
        mock_engine = MagicMock()
        mock_engine.extract_text.return_value = {
            "text": "抽出されたテキスト",
            "confidence": 0.95,
            "success": True
        }
        return mock_engine

    @pytest.fixture
    def executor(self, mock_ocr_engine):
        """テスト用実行エンジン"""
        return OCRTestExecutor(ocr_engine=mock_ocr_engine)

    def test_executor_initialization(self, executor):
        """実行エンジンの初期化テスト"""
        assert executor is not None
        assert hasattr(executor, 'execute_single_test')
        assert hasattr(executor, 'execute_batch_tests')

    def test_single_test_execution(self, executor):
        """単一テスト実行テスト"""
        config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="テスト"
        )
        
        with patch('tempfile.NamedTemporaryFile'):
            result = executor.execute_single_test(config, Path("dummy.pdf"))
        
        assert result is not None
        assert hasattr(result, 'success')
        assert hasattr(result, 'extracted_text')

    def test_batch_test_execution(self, executor):
        """バッチテスト実行テスト"""
        configs = [
            OCRTestConfig(
                test_type=OCRTestType.ACCURACY,
                language=OCRLanguage.JAPANESE,
                quality_level=OCRQualityLevel.HIGH,
                expected_text="テスト1"
            ),
            OCRTestConfig(
                test_type=OCRTestType.PERFORMANCE,
                language=OCRLanguage.ENGLISH,
                quality_level=OCRQualityLevel.MEDIUM,
                expected_text="Test2"
            )
        ]
        
        with patch.object(executor, 'execute_single_test') as mock_single:
            mock_single.return_value = OCRTestResult(
                config_id="test",
                extracted_text="テスト",
                confidence=0.9,
                execution_time=1.0,
                success=True
            )
            
            results = executor.execute_batch_tests(configs, [Path("dummy1.pdf"), Path("dummy2.pdf")])
        
        assert len(results) == 2
        assert mock_single.call_count == 2


class TestOCRResultEvaluator:
    """OCR結果評価システムのテスト"""

    @pytest.fixture
    def evaluator(self):
        """テスト用評価器"""
        return OCRResultEvaluator()

    @pytest.fixture
    def sample_results(self):
        """サンプルテスト結果"""
        return [
            OCRTestResult(
                config_id="test_001",
                extracted_text="こんにちは",
                confidence=0.95,
                execution_time=1.2,
                success=True
            ),
            OCRTestResult(
                config_id="test_002",
                extracted_text="こんにちわ",  # 誤認識
                confidence=0.88,
                execution_time=1.5,
                success=True
            )
        ]

    def test_evaluator_initialization(self, evaluator):
        """評価器の初期化テスト"""
        assert evaluator is not None
        assert hasattr(evaluator, 'calculate_accuracy')
        assert hasattr(evaluator, 'analyze_confidence')

    def test_accuracy_calculation(self, evaluator):
        """精度計算テスト"""
        expected_text = "こんにちは"
        extracted_text = "こんにちは"
        
        accuracy = evaluator.calculate_accuracy(expected_text, extracted_text)
        assert accuracy == 1.0
        
        # 部分一致の場合
        extracted_text_partial = "こんにちわ"
        accuracy_partial = evaluator.calculate_accuracy(expected_text, extracted_text_partial)
        assert 0.0 < accuracy_partial < 1.0

    def test_confidence_analysis(self, evaluator, sample_results):
        """信頼度分析テスト"""
        analysis = evaluator.analyze_confidence(sample_results)
        
        assert "mean_confidence" in analysis
        assert "min_confidence" in analysis
        assert "max_confidence" in analysis
        assert analysis["mean_confidence"] == pytest.approx(0.915, abs=0.01)

    def test_benchmark_scoring(self, evaluator, sample_results):
        """ベンチマーク評価テスト"""
        expected_texts = ["こんにちは", "こんにちは"]
        
        benchmark = evaluator.calculate_benchmark_score(sample_results, expected_texts)
        
        assert "overall_score" in benchmark
        assert "accuracy_score" in benchmark
        assert "confidence_score" in benchmark
        assert 0.0 <= benchmark["overall_score"] <= 1.0


class TestOCRReportGenerator:
    """OCRレポート生成器のテスト"""

    @pytest.fixture
    def generator(self):
        """テスト用レポート生成器"""
        return OCRReportGenerator()

    @pytest.fixture
    def sample_results(self):
        """サンプルテスト結果"""
        return [
            OCRTestResult(
                config_id="test_001",
                extracted_text="テスト結果1",
                confidence=0.95,
                execution_time=1.2,
                success=True
            ),
            OCRTestResult(
                config_id="test_002",
                extracted_text="テスト結果2",
                confidence=0.88,
                execution_time=1.5,
                success=True
            )
        ]

    @pytest.fixture
    def temp_dir(self):
        """一時ディレクトリ"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    def test_generator_initialization(self, generator):
        """レポート生成器の初期化テスト"""
        assert generator is not None
        assert hasattr(generator, 'generate_html_report')
        assert hasattr(generator, 'generate_json_report')

    def test_json_report_generation(self, generator, sample_results, temp_dir):
        """JSONレポート生成テスト"""
        output_path = temp_dir / "report.json"
        
        success = generator.generate_json_report(sample_results, output_path)
        
        assert success is True
        assert output_path.exists()
        
        # JSONファイルの内容確認
        with open(output_path, 'r', encoding='utf-8') as f:
            report_data = json.load(f)
        
        assert "results" in report_data
        assert len(report_data["results"]) == 2

    def test_csv_report_generation(self, generator, sample_results, temp_dir):
        """CSVレポート生成テスト"""
        output_path = temp_dir / "report.csv"
        
        success = generator.generate_csv_report(sample_results, output_path)
        
        assert success is True
        assert output_path.exists()

    @patch('matplotlib.pyplot.savefig')
    def test_html_report_generation(self, mock_savefig, generator, sample_results, temp_dir):
        """HTMLレポート生成テスト"""
        output_path = temp_dir / "report.html"
        
        success = generator.generate_html_report(sample_results, output_path)
        
        assert success is True


class TestOCRTestManager:
    """OCRテストマネージャーのテスト"""

    @pytest.fixture
    def mock_dependencies(self):
        """依存関係のモック"""
        return {
            'config_manager': MagicMock(),
            'logger_manager': MagicMock(),
            'ocr_engine': MagicMock()
        }

    @pytest.fixture
    def manager(self, mock_dependencies):
        """テスト用マネージャー"""
        return OCRTestManager(
            config_manager=mock_dependencies['config_manager'],
            logger=mock_dependencies['logger_manager'],
            ocr_engine=mock_dependencies['ocr_engine']
        )

    def test_manager_initialization(self, manager):
        """マネージャーの初期化テスト"""
        assert manager is not None
        assert hasattr(manager, 'run_test_suite')
        assert hasattr(manager, 'run_single_test')

    def test_test_suite_execution(self, manager):
        """テストスイート実行テスト"""
        suite = OCRTestSuite(name="テストスイート")
        config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="テスト"
        )
        suite.add_config(config)
        
        with patch.object(manager, '_executor') as mock_executor:
            mock_executor.execute_batch_tests.return_value = [
                OCRTestResult(
                    config_id="test",
                    extracted_text="テスト",
                    confidence=0.9,
                    execution_time=1.0,
                    success=True
                )
            ]
            
            results = manager.run_test_suite(suite)
        
        assert len(results) == 1
        assert results[0].success is True


class TestOCRConfigValidator:
    """OCRテスト設定検証システムのテスト"""

    @pytest.fixture
    def validator(self):
        """テスト用検証器"""
        return OCRConfigValidator()

    def test_validator_initialization(self, validator):
        """検証器の初期化テスト"""
        assert validator is not None
        assert hasattr(validator, 'validate_environment')
        assert hasattr(validator, 'check_tesseract_installation')

    @patch('shutil.which')
    def test_tesseract_detection(self, mock_which, validator):
        """Tesseract検出テスト"""
        # Tesseractが見つかる場合
        mock_which.return_value = "/usr/bin/tesseract"
        
        result = validator.check_tesseract_installation()
        
        assert result["tesseract_found"] is True
        assert result["tesseract_path"] == "/usr/bin/tesseract"

        # Tesseractが見つからない場合
        mock_which.return_value = None
        
        result = validator.check_tesseract_installation()
        
        assert result["tesseract_found"] is False

    @patch('subprocess.run')
    def test_tesseract_version_check(self, mock_run, validator):
        """Tesseractバージョンチェックテスト"""
        mock_run.return_value.stdout = "tesseract 4.1.1"
        mock_run.return_value.returncode = 0
        
        result = validator.get_tesseract_version()
        
        assert "4.1.1" in result

    def test_environment_validation(self, validator):
        """環境検証テスト"""
        with patch.object(validator, 'check_tesseract_installation') as mock_tesseract:
            mock_tesseract.return_value = {"tesseract_found": True}
            
            validation = validator.validate_environment()
        
        assert "tesseract_validation" in validation


class TestOCRTestUtils:
    """OCRテスト用ユーティリティのテスト"""

    @pytest.fixture
    def mock_file_manager(self):
        """モックファイルマネージャー"""
        return MagicMock()

    @pytest.fixture
    def utils(self, mock_file_manager):
        """テスト用ユーティリティ"""
        return OCRTestUtils(file_manager=mock_file_manager)

    def test_utils_initialization(self, utils):
        """ユーティリティの初期化テスト"""
        assert utils is not None
        assert hasattr(utils, 'temporary_directory')
        assert hasattr(utils, 'temporary_file')

    def test_temporary_directory_context(self, utils):
        """一時ディレクトリコンテキストテスト"""
        with utils.temporary_directory() as temp_dir:
            assert temp_dir.exists()
            assert temp_dir.is_dir()
            
            # テストファイル作成
            test_file = temp_dir / "test.txt"
            test_file.write_text("test content")
            assert test_file.exists()
        
        # コンテキスト終了後はディレクトリが削除される
        assert not temp_dir.exists()

    def test_temporary_file_context(self, utils):
        """一時ファイルコンテキストテスト"""
        with utils.temporary_file(suffix=".txt", content="test content") as temp_file:
            assert temp_file.exists()
            assert temp_file.is_file()
            assert temp_file.read_text() == "test content"
        
        # コンテキスト終了後はファイルが削除される
        assert not temp_file.exists()

    def test_file_hash_calculation(self, utils):
        """ファイルハッシュ計算テスト"""
        with utils.temporary_file(content="test content") as temp_file:
            hash1 = utils.calculate_file_hash(temp_file)
            assert hash1 is not None
            assert len(hash1) == 64  # SHA256ハッシュの長さ
            
            # 同じ内容なら同じハッシュ
            hash2 = utils.calculate_file_hash(temp_file)
            assert hash1 == hash2

    def test_file_comparison(self, utils):
        """ファイル比較テスト"""
        with utils.temporary_file(content="content1") as file1:
            with utils.temporary_file(content="content1") as file2:
                comparison = utils.compare_files(file1, file2)
                assert comparison["files_identical"] is True
                assert comparison["size_match"] is True
            
            with utils.temporary_file(content="content2") as file3:
                comparison = utils.compare_files(file1, file3)
                assert comparison["files_identical"] is False

    def test_test_environment_validation(self, utils):
        """テスト環境検証テスト"""
        validation = utils.validate_test_environment()
        
        assert "disk_space" in validation
        assert "write_permission" in validation
        assert "temp_directory" in validation

    def test_cleanup_temp_resources(self, utils):
        """一時リソースクリーンアップテスト"""
        # 一時リソースを作成
        with utils.temporary_directory() as temp_dir:
            pass
        
        with utils.temporary_file() as temp_file:
            pass
        
        # クリーンアップ実行
        utils.cleanup_temp_resources()
        
        # リソースカウントの確認
        counts = utils.get_temp_resource_count()
        assert counts["temp_files"] == 0
        assert counts["temp_directories"] == 0


class TestOCRTestIntegration:
    """OCRテストシステム統合テスト"""

    @pytest.fixture
    def full_system_mocks(self):
        """システム全体のモック"""
        mocks = {
            'config_manager': MagicMock(),
            'logger_manager': MagicMock(),
            'ocr_engine': MagicMock(),
            'file_manager': MagicMock()
        }
        
        mocks['ocr_engine'].extract_text.return_value = {
            "text": "テスト結果",
            "confidence": 0.95,
            "success": True
        }
        
        return mocks

    def test_end_to_end_workflow(self, full_system_mocks):
        """エンドツーエンドワークフローテスト"""
        # テストマネージャーの作成
        manager = OCRTestManager(
            config_manager=full_system_mocks['config_manager'],
            logger=full_system_mocks['logger_manager'],
            ocr_engine=full_system_mocks['ocr_engine']
        )
        
        # テストスイートの準備
        suite = OCRTestSuite(name="統合テスト")
        config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.HIGH,
            expected_text="テスト"
        )
        suite.add_config(config)
        
        # モックの設定
        with patch.object(manager, '_executor') as mock_executor:
            with patch.object(manager, '_image_generator') as mock_generator:
                with patch.object(manager, '_evaluator') as mock_evaluator:
                    with patch.object(manager, '_reporter') as mock_reporter:
                        
                        # モックの戻り値設定
                        mock_generator.generate_clean_scan_pdf.return_value = {
                            "success": True,
                            "output_path": "/tmp/test.pdf"
                        }
                        
                        mock_executor.execute_batch_tests.return_value = [
                            OCRTestResult(
                                config_id="test",
                                extracted_text="テスト",
                                confidence=0.95,
                                execution_time=1.0,
                                success=True
                            )
                        ]
                        
                        mock_evaluator.calculate_benchmark_score.return_value = {
                            "overall_score": 0.95
                        }
                        
                        mock_reporter.generate_html_report.return_value = True
                        
                        # テスト実行
                        results = manager.run_test_suite(suite)
                        
                        # 結果の検証
                        assert len(results) == 1
                        assert results[0].success is True
                        
                        # 各コンポーネントが適切に呼び出されたことを確認
                        assert mock_generator.generate_clean_scan_pdf.called
                        assert mock_executor.execute_batch_tests.called


if __name__ == "__main__":
    pytest.main([__file__, "-v"])