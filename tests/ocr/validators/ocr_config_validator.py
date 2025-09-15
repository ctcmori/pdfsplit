"""
OCR設定検証システム - Tesseract環境の包括的な検証

このモジュールは、Tesseract実行ファイル検証、言語パック確認、設定妥当性チェックを提供し、
システム環境の検証と診断機能を実現します。
"""

import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass

from src.config.config_manager import ConfigManager
import shutil


class OCRConfigValidatorError(Exception):
    """OCR設定検証システムの例外"""
    pass


@dataclass
class ValidationResult:
    """検証結果"""
    is_valid: bool
    message: str
    details: Dict[str, Any]
    severity: str  # "error", "warning", "info"
    solutions: List[str]


@dataclass
class SystemInfo:
    """システム情報"""
    platform: str
    python_version: str
    tesseract_version: Optional[str]
    tesseract_path: Optional[str]
    available_languages: List[str]
    pytesseract_available: bool
    pil_available: bool


class OCRConfigValidator:
    """
    OCR設定検証システム
    
    Tesseract環境の包括的な検証を行い、問題の診断と解決策を提供します。
    """
    
    REQUIRED_LANGUAGES = ["eng", "jpn"]
    MIN_TESSERACT_VERSION = "4.0.0"
    
    def __init__(self, config_manager: Optional[ConfigManager] = None):
        """
        OCR設定検証システムを初期化
        
        Args:
            config_manager: 設定マネージャー
        """
        self._config_manager = config_manager or ConfigManager()
        self._system_info: Optional[SystemInfo] = None
    
    def validate_complete_environment(self) -> Dict[str, ValidationResult]:
        """
        完全な環境検証
        
        Returns:
            Dict[str, ValidationResult]: 検証項目と結果のマッピング
        """
        results = {}
        
        # システム情報の収集
        self._system_info = self._collect_system_info()
        
        # 各種検証の実行
        results["tesseract_installation"] = self._validate_tesseract_installation()
        results["tesseract_version"] = self._validate_tesseract_version()
        results["language_packs"] = self._validate_language_packs()
        results["python_dependencies"] = self._validate_python_dependencies()
        results["permissions"] = self._validate_permissions()
        results["configuration"] = self._validate_configuration()
        
        return results
    
    def _collect_system_info(self) -> SystemInfo:
        """システム情報の収集"""
        # Tesseract検証
        tesseract_path, tesseract_version = self._find_tesseract()
        
        # 言語パック検証
        available_languages = self._get_available_languages(tesseract_path)
        
        # Python依存関係検証
        pytesseract_available = self._check_pytesseract()
        pil_available = self._check_pil()
        
        return SystemInfo(
            platform=platform.system(),
            python_version=sys.version,
            tesseract_version=tesseract_version,
            tesseract_path=tesseract_path,
            available_languages=available_languages,
            pytesseract_available=pytesseract_available,
            pil_available=pil_available
        )
    
    def _find_tesseract(self) -> Tuple[Optional[str], Optional[str]]:
        """Tesseractの検索"""
        try:
            # 一般的なパスをチェック
            possible_paths = [
                "tesseract",
                "/usr/bin/tesseract",
                "/usr/local/bin/tesseract",
                "C:\\Program Files\\Tesseract-OCR\\tesseract.exe",
                "C:\\Program Files (x86)\\Tesseract-OCR\\tesseract.exe"
            ]
            
            for path in possible_paths:
                try:
                    result = subprocess.run(
                        [path, "--version"],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    if result.returncode == 0:
                        version_line = result.stdout.split('\n')[0]
                        version = version_line.split()[1] if len(version_line.split()) > 1 else None
                        return path, version
                except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
                    continue
            
            return None, None
            
        except Exception:
            return None, None
    
    def _get_available_languages(self, tesseract_path: Optional[str]) -> List[str]:
        """利用可能な言語パックの取得"""
        if not tesseract_path:
            return []
        
        try:
            result = subprocess.run(
                [tesseract_path, "--list-langs"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                languages = result.stdout.strip().split('\n')[1:]  # 最初の行はヘッダー
                return [lang.strip() for lang in languages if lang.strip()]
            
            return []
            
        except Exception:
            return []
    
    def _check_pytesseract(self) -> bool:
        """pytesseractの確認"""
        try:
            import pytesseract
            return True
        except ImportError:
            return False
    
    def _check_pil(self) -> bool:
        """PILの確認"""
        try:
            from PIL import Image
            return True
        except ImportError:
            return False
    
    def _validate_tesseract_installation(self) -> ValidationResult:
        """Tesseractインストール検証"""
        if not self._system_info or not self._system_info.tesseract_path:
            return ValidationResult(
                is_valid=False,
                message="Tesseractが見つかりません",
                details={"searched_paths": ["tesseract", "/usr/bin/tesseract", "C:\\Program Files\\Tesseract-OCR\\tesseract.exe"]},
                severity="error",
                solutions=[
                    "Tesseract-OCRをインストールしてください",
                    "https://github.com/tesseract-ocr/tesseract からダウンロード可能です",
                    "インストール後、PATHに追加してください"
                ]
            )
        
        return ValidationResult(
            is_valid=True,
            message=f"Tesseractが見つかりました: {self._system_info.tesseract_path}",
            details={"path": self._system_info.tesseract_path},
            severity="info",
            solutions=[]
        )
    
    def _validate_tesseract_version(self) -> ValidationResult:
        """Tesseractバージョン検証"""
        if not self._system_info or not self._system_info.tesseract_version:
            return ValidationResult(
                is_valid=False,
                message="Tesseractバージョンを取得できません",
                details={},
                severity="error",
                solutions=["Tesseractの再インストールを検討してください"]
            )
        
        version = self._system_info.tesseract_version
        if self._compare_versions(version, self.MIN_TESSERACT_VERSION) < 0:
            return ValidationResult(
                is_valid=False,
                message=f"Tesseractバージョンが古すぎます: {version} (最小要件: {self.MIN_TESSERACT_VERSION})",
                details={"current_version": version, "minimum_version": self.MIN_TESSERACT_VERSION},
                severity="error",
                solutions=[
                    f"Tesseract {self.MIN_TESSERACT_VERSION}以上にアップグレードしてください",
                    "最新版のダウンロード: https://github.com/tesseract-ocr/tesseract"
                ]
            )
        
        return ValidationResult(
            is_valid=True,
            message=f"Tesseractバージョン: {version}",
            details={"version": version},
            severity="info",
            solutions=[]
        )
    
    def _validate_language_packs(self) -> ValidationResult:
        """言語パック検証"""
        if not self._system_info:
            return ValidationResult(
                is_valid=False,
                message="システム情報を取得できません",
                details={},
                severity="error",
                solutions=[]
            )
        
        available = self._system_info.available_languages
        missing_languages = [lang for lang in self.REQUIRED_LANGUAGES if lang not in available]
        
        if missing_languages:
            return ValidationResult(
                is_valid=False,
                message=f"必要な言語パックが不足しています: {missing_languages}",
                details={
                    "available_languages": available,
                    "required_languages": self.REQUIRED_LANGUAGES,
                    "missing_languages": missing_languages
                },
                severity="error",
                solutions=[
                    f"不足している言語パックをインストールしてください: {', '.join(missing_languages)}",
                    "言語パックのダウンロード: https://github.com/tesseract-ocr/tessdata"
                ]
            )
        
        return ValidationResult(
            is_valid=True,
            message="すべての必要な言語パックが利用可能です",
            details={"available_languages": available},
            severity="info",
            solutions=[]
        )
    
    def _validate_python_dependencies(self) -> ValidationResult:
        """Python依存関係検証"""
        if not self._system_info:
            return ValidationResult(
                is_valid=False,
                message="システム情報を取得できません",
                details={},
                severity="error",
                solutions=[]
            )
        
        missing_deps = []
        
        if not self._system_info.pytesseract_available:
            missing_deps.append("pytesseract")
        
        if not self._system_info.pil_available:
            missing_deps.append("Pillow")
        
        if missing_deps:
            return ValidationResult(
                is_valid=False,
                message=f"必要なPythonパッケージが不足しています: {missing_deps}",
                details={"missing_dependencies": missing_deps},
                severity="error",
                solutions=[
                    f"pip install {' '.join(missing_deps)} を実行してください",
                    "requirements.txtを確認してください"
                ]
            )
        
        return ValidationResult(
            is_valid=True,
            message="すべての必要なPython依存関係が利用可能です",
            details={"pytesseract": True, "pil": True},
            severity="info",
            solutions=[]
        )
    
    def _validate_permissions(self) -> ValidationResult:
        """権限検証"""
        if not self._system_info or not self._system_info.tesseract_path:
            return ValidationResult(
                is_valid=False,
                message="Tesseractパスが不明のため権限を確認できません",
                details={},
                severity="warning",
                solutions=[]
            )
        
        tesseract_path = Path(self._system_info.tesseract_path)
        
        if not tesseract_path.exists():
            return ValidationResult(
                is_valid=False,
                message="Tesseract実行ファイルが見つかりません",
                details={"path": str(tesseract_path)},
                severity="error",
                solutions=["Tesseractの再インストールを検討してください"]
            )
        
        if not os.access(tesseract_path, os.X_OK):
            return ValidationResult(
                is_valid=False,
                message="Tesseract実行ファイルに実行権限がありません",
                details={"path": str(tesseract_path)},
                severity="error",
                solutions=[
                    "実行権限を付与してください (chmod +x)",
                    "管理者権限で実行してください"
                ]
            )
        
        return ValidationResult(
            is_valid=True,
            message="適切な権限でTesseractにアクセス可能です",
            details={"path": str(tesseract_path)},
            severity="info",
            solutions=[]
        )
    
    def _validate_configuration(self) -> ValidationResult:
        """設定検証"""
        try:
            # 設定の基本検証
            config_data = self._config_manager.get_config()
            
            # OCR関連設定の確認
            ocr_config = config_data.get("ocr", {})
            
            validation_issues = []
            
            # 基本設定項目の確認
            if "language" not in ocr_config:
                validation_issues.append("OCR言語設定が見つかりません")
            
            if "timeout" not in ocr_config:
                validation_issues.append("OCRタイムアウト設定が見つかりません")
            
            if validation_issues:
                return ValidationResult(
                    is_valid=False,
                    message="設定に問題があります",
                    details={"issues": validation_issues, "config": ocr_config},
                    severity="warning",
                    solutions=[
                        "config.jsonでOCR設定を確認してください",
                        "設定テンプレートを参照してください"
                    ]
                )
            
            return ValidationResult(
                is_valid=True,
                message="設定は正常です",
                details={"config": ocr_config},
                severity="info",
                solutions=[]
            )
            
        except Exception as e:
            return ValidationResult(
                is_valid=False,
                message=f"設定検証中にエラーが発生しました: {str(e)}",
                details={"error": str(e)},
                severity="error",
                solutions=[
                    "設定ファイルの構文を確認してください",
                    "設定ファイルの権限を確認してください"
                ]
            )

    # Compatibility methods expected by tests
    def check_tesseract_installation(self) -> Dict[str, Any]:
        """テスト互換: Tesseract が PATH にあるか確認し、パスを返す

        Returns:
            Dict[str, Any]: {"tesseract_found": bool, "tesseract_path": Optional[str]}
        """
        t_path = shutil.which('tesseract')
        return {"tesseract_found": bool(t_path), "tesseract_path": t_path}

    def get_tesseract_version(self) -> Optional[str]:
        """テスト互換: Tesseract のバージョン文字列を返す（無ければ None）"""
        try:
            result = subprocess.run(["tesseract", "--version"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                first_line = result.stdout.splitlines()[0]
                parts = first_line.split()
                for part in parts:
                    if part[0].isdigit():
                        return part
                return first_line
        except Exception:
            return None
    
    def _compare_versions(self, version1: str, version2: str) -> int:
        """バージョン比較"""
        try:
            def version_tuple(v):
                return tuple(map(int, (v.split("."))))
            
            v1 = version_tuple(version1)
            v2 = version_tuple(version2)
            
            if v1 < v2:
                return -1
            elif v1 > v2:
                return 1
            else:
                return 0
                
        except ValueError:
            return 0
    
    def get_system_info(self) -> Optional[SystemInfo]:
        """システム情報を取得"""
        if not self._system_info:
            self._system_info = self._collect_system_info()
        return self._system_info

    # 互換メソッド: テストが期待する簡易的なAPI
    def validate_environment(self) -> Dict[str, Any]:
        """互換: 環境検証のエントリポイント（テスト互換）"""
        report = self.generate_diagnostic_report()
        report["tesseract_validation"] = self.check_tesseract_installation()
        return report

    def check_tesseract_installation(self) -> Dict[str, Any]:
        """互換: Tesseract の検出結果を辞書で返す（テスト互換）"""
        # Tests patch shutil.which; respect that directly and do not fallback here
        import shutil
        t_path = shutil.which('tesseract')
        return {"tesseract_found": bool(t_path), "tesseract_path": t_path}

    def get_tesseract_version(self) -> Optional[str]:
        """互換: Tesseract のバージョン文字列を返す"""
        info = self.get_system_info()
        return info.tesseract_version if info else None
    
    def generate_diagnostic_report(self) -> Dict[str, Any]:
        """診断レポート生成"""
        validation_results = self.validate_complete_environment()
        
        # 問題のサマリー
        errors = [name for name, result in validation_results.items() if not result.is_valid and result.severity == "error"]
        warnings = [name for name, result in validation_results.items() if not result.is_valid and result.severity == "warning"]
        
        # 推奨アクション
        all_solutions = []
        for result in validation_results.values():
            if not result.is_valid:
                all_solutions.extend(result.solutions)
        
        return {
            "system_info": self._system_info.__dict__ if self._system_info else {},
            "validation_results": {
                name: {
                    "is_valid": result.is_valid,
                    "message": result.message,
                    "severity": result.severity,
                    "solutions": result.solutions
                }
                for name, result in validation_results.items()
            },
            "summary": {
                "total_checks": len(validation_results),
                "passed_checks": len([r for r in validation_results.values() if r.is_valid]),
                "failed_checks": len([r for r in validation_results.values() if not r.is_valid]),
                "error_count": len(errors),
                "warning_count": len(warnings),
                "errors": errors,
                "warnings": warnings
            },
            "recommended_actions": list(set(all_solutions))
        }