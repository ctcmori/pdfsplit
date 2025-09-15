"""
OCRテスト設定管理システム

このモジュールは、OCRテスト専用の設定ファイルシステムを実装し、
既存のConfigManagerと統合した設定管理機能を提供します。
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, Any, Optional, List, Union

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False
    yaml = None

from src.config.config_manager import ConfigManager


class OCRTestConfigError(Exception):
    """OCRテスト設定エラー"""
    pass


class OCRTestConfigManager:
    """
    OCRテスト設定管理システム
    
    既存のConfigManagerと統合し、OCRテスト専用の
    設定ファイル管理とカスタマイズ機能を提供します。
    """
    
    def __init__(self, config_manager: Optional[ConfigManager] = None):
        """
        OCRテスト設定マネージャーを初期化
        
        Args:
            config_manager: 既存の設定マネージャー
        """
        self._config_manager = config_manager or ConfigManager()
        self._ocr_test_config: Dict[str, Any] = {}
        self._config_file_path: Optional[Path] = None
        self._template_path = Path(__file__).parent / "ocr_test_config.yaml.template"
        
        # デフォルト設定の読み込み
        self._load_default_config()
    
    def _load_default_config(self):
        """デフォルト設定の読み込み"""
        try:
            # 既存の設定から基本OCR設定を取得
            base_ocr_config = self._config_manager.get_config("ocr", {})
            
            # デフォルトのOCRテスト設定
            default_config = {
                "ocr": {
                    "tesseract_cmd": base_ocr_config.get("tesseract_cmd", "tesseract"),
                    "default_language": base_ocr_config.get("language", "jpn"),
                    "available_languages": ["jpn", "eng", "jpn+eng"],
                    "default_psm_mode": 3,
                    "default_oem_mode": 1,
                    "default_timeout": 30.0,
                    "default_dpi": 300
                },
                "ocr_testing": {
                    "output_directory": "test_output",
                    "temp_directory": "temp",
                    "cleanup_temp_files": True,
                    "parallel_execution": {
                        "enabled": False,
                        "max_workers": 2
                    },
                    "timeouts": {
                        "image_generation": 60.0,
                        "ocr_processing": 30.0,
                        "evaluation": 10.0,
                        "report_generation": 30.0
                    }
                },
                "reporting": {
                    "default_formats": ["html", "json"],
                    "html": {
                        "template_name": "default",
                        "include_charts": True,
                        "responsive_design": True
                    },
                    "json": {
                        "pretty_print": True,
                        "include_metadata": True
                    }
                },
                "logging": {
                    "level": "INFO",
                    "file_logging": {
                        "enabled": True,
                        "log_file": "logs/ocr_test.log"
                    },
                    "console_logging": {
                        "enabled": True,
                        "colored_output": True
                    }
                }
            }
            
            self._ocr_test_config = default_config
            
        except Exception as e:
            raise OCRTestConfigError(f"デフォルト設定の読み込みに失敗しました: {str(e)}")
    
    def load_config_file(self, config_path: Union[str, Path]) -> bool:
        """
        設定ファイルの読み込み
        
        Args:
            config_path: 設定ファイルのパス
            
        Returns:
            bool: 読み込み成功フラグ
        """
        try:
            config_path = Path(config_path)
            
            if not config_path.exists():
                raise OCRTestConfigError(f"設定ファイルが見つかりません: {config_path}")
            
            if not YAML_AVAILABLE:
                # YAMLが利用できない場合はJSONフォールバック
                with open(config_path, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
            else:
                with open(config_path, 'r', encoding='utf-8') as f:
                    loaded_config = yaml.safe_load(f)
            
            if loaded_config is None:
                raise OCRTestConfigError("設定ファイルが空です")
            
            # 既存設定とマージ
            self._merge_config(self._ocr_test_config, loaded_config)
            self._config_file_path = config_path
            
            return True
            
        except Exception as e:
            if YAML_AVAILABLE and "yaml" in str(e).lower():
                raise OCRTestConfigError(f"YAML解析エラー: {str(e)}")
            else:
                raise OCRTestConfigError(f"設定ファイル読み込みエラー: {str(e)}")
    
    def save_config_file(self, config_path: Union[str, Path]) -> bool:
        """
        設定ファイルの保存
        
        Args:
            config_path: 保存先パス
            
        Returns:
            bool: 保存成功フラグ
        """
        try:
            config_path = Path(config_path)
            config_path.parent.mkdir(parents=True, exist_ok=True)
            
            if YAML_AVAILABLE:
                with open(config_path, 'w', encoding='utf-8') as f:
                    yaml.dump(
                        self._ocr_test_config,
                        f,
                        default_flow_style=False,
                        allow_unicode=True,
                        indent=2,
                        sort_keys=False
                    )
            else:
                # YAMLが利用できない場合はJSONで保存
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump(
                        self._ocr_test_config,
                        f,
                        ensure_ascii=False,
                        indent=2,
                        sort_keys=False
                    )
            
            self._config_file_path = config_path
            return True
            
        except Exception as e:
            raise OCRTestConfigError(f"設定ファイル保存エラー: {str(e)}")
    
    def create_config_from_template(self, output_path: Union[str, Path]) -> bool:
        """
        テンプレートから設定ファイルを作成
        
        Args:
            output_path: 出力先パス
            
        Returns:
            bool: 作成成功フラグ
        """
        try:
            output_path = Path(output_path)
            
            if not self._template_path.exists():
                raise OCRTestConfigError(f"テンプレートファイルが見つかりません: {self._template_path}")
            
            # テンプレートをコピー
            output_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self._template_path, output_path)
            
            return True
            
        except Exception as e:
            raise OCRTestConfigError(f"テンプレートからの設定ファイル作成エラー: {str(e)}")
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """
        設定値の取得
        
        Args:
            key: 設定キー（ドット区切りでネスト可能）
            default: デフォルト値
            
        Returns:
            Any: 設定値
        """
        try:
            keys = key.split('.')
            value = self._ocr_test_config
            
            for k in keys:
                if isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    return default
            
            return value
            
        except Exception:
            return default
    
    def set_config(self, key: str, value: Any):
        """
        設定値の設定
        
        Args:
            key: 設定キー（ドット区切りでネスト可能）
            value: 設定値
        """
        try:
            keys = key.split('.')
            config = self._ocr_test_config
            
            # ネストされたキーの場合、辞書を作成
            for k in keys[:-1]:
                if k not in config:
                    config[k] = {}
                elif not isinstance(config[k], dict):
                    config[k] = {}
                config = config[k]
            
            # 最終キーに値を設定
            config[keys[-1]] = value
            
        except Exception as e:
            raise OCRTestConfigError(f"設定値の設定エラー: {str(e)}")
    
    def get_test_suite_config(self, suite_name: str = "default") -> Dict[str, Any]:
        """
        テストスイート設定の取得
        
        Args:
            suite_name: テストスイート名
            
        Returns:
            Dict[str, Any]: テストスイート設定
        """
        test_suites = self.get_config("ocr_testing.test_suites", {})
        
        if suite_name not in test_suites:
            raise OCRTestConfigError(f"テストスイート '{suite_name}' が見つかりません")
        
        return test_suites[suite_name]
    
    def get_available_test_suites(self) -> List[str]:
        """
        利用可能なテストスイート一覧を取得
        
        Returns:
            List[str]: テストスイート名のリスト
        """
        test_suites = self.get_config("ocr_testing.test_suites", {})
        return list(test_suites.keys())
    
    def validate_config(self) -> Dict[str, Any]:
        """
        設定の検証
        
        Returns:
            Dict[str, Any]: 検証結果
        """
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        try:
            # 必須設定の確認
            required_configs = [
                "ocr.tesseract_cmd",
                "ocr_testing.output_directory",
                "reporting.default_formats"
            ]
            
            for config_key in required_configs:
                value = self.get_config(config_key)
                if value is None:
                    validation_result["errors"].append(f"必須設定が見つかりません: {config_key}")
                    validation_result["valid"] = False
            
            # テストスイートの検証
            test_suites = self.get_config("ocr_testing.test_suites", {})
            if not test_suites:
                validation_result["warnings"].append("テストスイートが定義されていません")
            else:
                for suite_name, suite_config in test_suites.items():
                    if "tests" not in suite_config:
                        validation_result["errors"].append(f"テストスイート '{suite_name}' にテスト定義がありません")
                        validation_result["valid"] = False
            
            # パス設定の検証
            output_dir = self.get_config("ocr_testing.output_directory")
            if output_dir:
                try:
                    Path(output_dir).mkdir(parents=True, exist_ok=True)
                except Exception as e:
                    validation_result["warnings"].append(f"出力ディレクトリ作成に失敗しました: {str(e)}")
            
            # タイムアウト設定の検証
            timeouts = self.get_config("ocr_testing.timeouts", {})
            for timeout_key, timeout_value in timeouts.items():
                if not isinstance(timeout_value, (int, float)) or timeout_value <= 0:
                    validation_result["errors"].append(f"無効なタイムアウト設定: {timeout_key} = {timeout_value}")
                    validation_result["valid"] = False
            
        except Exception as e:
            validation_result["errors"].append(f"設定検証中にエラーが発生しました: {str(e)}")
            validation_result["valid"] = False
        
        return validation_result
    
    def _merge_config(self, base: Dict[str, Any], update: Dict[str, Any]):
        """
        設定のマージ（深いマージ）
        
        Args:
            base: ベース設定
            update: 更新設定
        """
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value
    
    def get_ocr_config_for_engine(self) -> Dict[str, Any]:
        """
        OCRエンジン用の設定を取得
        
        Returns:
            Dict[str, Any]: OCRエンジン用設定
        """
        return {
            "tesseract_cmd": self.get_config("ocr.tesseract_cmd", "tesseract"),
            "language": self.get_config("ocr.default_language", "jpn"),
            "psm_mode": self.get_config("ocr.default_psm_mode", 3),
            "oem_mode": self.get_config("ocr.default_oem_mode", 1),
            "timeout": self.get_config("ocr.default_timeout", 30.0),
            "dpi": self.get_config("ocr.default_dpi", 300)
        }
    
    def get_test_execution_config(self) -> Dict[str, Any]:
        """
        テスト実行用の設定を取得
        
        Returns:
            Dict[str, Any]: テスト実行用設定
        """
        return {
            "output_directory": self.get_config("ocr_testing.output_directory", "test_output"),
            "temp_directory": self.get_config("ocr_testing.temp_directory", "temp"),
            "cleanup_temp_files": self.get_config("ocr_testing.cleanup_temp_files", True),
            "parallel_execution": self.get_config("ocr_testing.parallel_execution", {"enabled": False}),
            "timeouts": self.get_config("ocr_testing.timeouts", {}),
            "image_generation": self.get_config("ocr_testing.image_generation", {})
        }
    
    def get_reporting_config(self) -> Dict[str, Any]:
        """
        レポート生成用の設定を取得
        
        Returns:
            Dict[str, Any]: レポート生成用設定
        """
        return {
            "default_formats": self.get_config("reporting.default_formats", ["html"]),
            "html": self.get_config("reporting.html", {}),
            "json": self.get_config("reporting.json", {}),
            "csv": self.get_config("reporting.csv", {}),
            "charts": self.get_config("reporting.charts", {})
        }
    
    def get_logging_config(self) -> Dict[str, Any]:
        """
        ログ設定を取得
        
        Returns:
            Dict[str, Any]: ログ設定
        """
        return {
            "level": self.get_config("logging.level", "INFO"),
            "file_logging": self.get_config("logging.file_logging", {}),
            "console_logging": self.get_config("logging.console_logging", {}),
            "format": self.get_config("logging.format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
            "date_format": self.get_config("logging.date_format", "%Y-%m-%d %H:%M:%S")
        }
    
    def get_current_config_summary(self) -> Dict[str, Any]:
        """
        現在の設定のサマリーを取得
        
        Returns:
            Dict[str, Any]: 設定サマリー
        """
        return {
            "config_file": str(self._config_file_path) if self._config_file_path else "デフォルト設定",
            "tesseract_cmd": self.get_config("ocr.tesseract_cmd"),
            "default_language": self.get_config("ocr.default_language"),
            "output_directory": self.get_config("ocr_testing.output_directory"),
            "available_test_suites": self.get_available_test_suites(),
            "parallel_execution_enabled": self.get_config("ocr_testing.parallel_execution.enabled"),
            "default_report_formats": self.get_config("reporting.default_formats"),
            "log_level": self.get_config("logging.level")
        }
    
    def export_config(self, export_path: Union[str, Path], include_defaults: bool = True) -> bool:
        """
        設定のエクスポート
        
        Args:
            export_path: エクスポート先パス
            include_defaults: デフォルト値を含めるかどうか
            
        Returns:
            bool: エクスポート成功フラグ
        """
        try:
            if include_defaults:
                config_to_export = self._ocr_test_config
            else:
                # デフォルト値以外のみエクスポート
                config_to_export = self._get_non_default_config()
            
            return self.save_config_file(export_path)
            
        except Exception as e:
            raise OCRTestConfigError(f"設定エクスポートエラー: {str(e)}")
    
    def _get_non_default_config(self) -> Dict[str, Any]:
        """デフォルト値以外の設定を取得（実装は簡略化）"""
        # 実際の実装では、デフォルト設定と現在の設定を比較して差分を抽出
        return self._ocr_test_config


# 設定管理の便利関数
def load_ocr_test_config(config_path: Optional[Union[str, Path]] = None) -> OCRTestConfigManager:
    """
    OCRテスト設定の読み込み
    
    Args:
        config_path: 設定ファイルパス（指定しない場合はデフォルト設定）
        
    Returns:
        OCRTestConfigManager: 設定マネージャー
    """
    config_manager = OCRTestConfigManager()
    
    if config_path:
        config_manager.load_config_file(config_path)
    
    return config_manager


def create_default_config_file(output_path: Union[str, Path]) -> bool:
    """
    デフォルト設定ファイルの作成
    
    Args:
        output_path: 出力先パス
        
    Returns:
        bool: 作成成功フラグ
    """
    config_manager = OCRTestConfigManager()
    return config_manager.create_config_from_template(output_path)