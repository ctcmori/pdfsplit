"""
OCRテスト CLI インターフェース

このモジュールは、OCRテスト機能を簡単に実行するための
コマンドラインインターフェースを提供します。
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Any

try:
    from rich.console import Console
    from rich.progress import Progress, TaskID, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    Console = None

# OCRテストシステムのインポート
from src.config.config_manager import ConfigManager
from src.logging.logger_manager import LoggerManager
from src.ocr.ocr_engine import OCREngine
from tests.ocr.models.ocr_test_models import (
    OCRTestConfig, OCRTestSuite, OCRTestType, 
    OCRQualityLevel, OCRLanguage
)
from tests.ocr.managers.ocr_test_manager import OCRTestManager
from tests.ocr.validators.ocr_config_validator import OCRConfigValidator


class OCRTestCLIError(Exception):
    """OCRテストCLIの例外"""
    pass


class OCRTestCLI:
    """
    OCRテストコマンドラインインターフェース
    
    OCRテスト機能への包括的なコマンドラインアクセスを提供し、
    進行状況表示、インタラクティブ機能、適切なエラーハンドリングを実現します。
    """
    
    def __init__(self):
        """OCRテストCLIを初期化"""
        self.console = Console() if RICH_AVAILABLE else None
        self.config_manager = None
        self.logger_manager = None
        self.ocr_engine = None
        self.test_manager = None
        self._setup_components()
    
    def _setup_components(self):
        """システムコンポーネントの初期化"""
        try:
            self.config_manager = ConfigManager()
            self.logger_manager = LoggerManager()
            self.ocr_engine = OCREngine(
                config_manager=self.config_manager,
                logger=self.logger_manager.get_logger("ocr_engine")
            )
            self.test_manager = OCRTestManager(
                config_manager=self.config_manager,
                logger=self.logger_manager.get_logger("ocr_test"),
                ocr_engine=self.ocr_engine
            )
        except Exception as e:
            self._error(f"システムコンポーネントの初期化に失敗しました: {str(e)}")
            sys.exit(1)
    
    def _print(self, message: str, style: Optional[str] = None):
        """メッセージ出力（Richが利用可能な場合は装飾付き）"""
        if self.console:
            self.console.print(message, style=style)
        else:
            print(message)
    
    def _error(self, message: str):
        """エラーメッセージ出力"""
        if self.console:
            self.console.print(f"❌ エラー: {message}", style="bold red")
        else:
            print(f"エラー: {message}", file=sys.stderr)
    
    def _success(self, message: str):
        """成功メッセージ出力"""
        if self.console:
            self.console.print(f"✅ {message}", style="bold green")
        else:
            print(f"成功: {message}")
    
    def _warning(self, message: str):
        """警告メッセージ出力"""
        if self.console:
            self.console.print(f"⚠️ 警告: {message}", style="bold yellow")
        else:
            print(f"警告: {message}")
    
    def _info(self, message: str):
        """情報メッセージ出力"""
        if self.console:
            self.console.print(f"ℹ️ {message}", style="blue")
        else:
            print(f"情報: {message}")
    
    def _create_progress(self) -> Optional[Any]:
        """プログレスバーの作成"""
        if not RICH_AVAILABLE:
            return None
        
        return Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            "[progress.percentage]{task.percentage:>3.0f}%",
            TimeElapsedColumn(),
            console=self.console
        )
    
    def validate_environment(self) -> bool:
        """OCRテスト環境の検証"""
        self._info("OCRテスト環境を検証しています...")
        
        try:
            validator = OCRConfigValidator()
            validation_result = validator.validate_environment()
            
            if validation_result.get("valid", False):
                self._success("OCRテスト環境は正常です")
                
                # 詳細情報の表示
                if self.console:
                    table = Table(title="環境情報")
                    table.add_column("項目", style="cyan")
                    table.add_column("ステータス", style="green")
                    table.add_column("詳細")
                    
                    table.add_row(
                        "Tesseract",
                        "✅ 検出" if validation_result.get("tesseract_found") else "❌ 未検出",
                        validation_result.get("tesseract_path", "N/A")
                    )
                    
                    language_packs = validation_result.get("language_packs", [])
                    table.add_row(
                        "言語パック",
                        f"✅ {len(language_packs)}個",
                        ", ".join(language_packs[:5]) + ("..." if len(language_packs) > 5 else "")
                    )
                    
                    self.console.print(table)
                
                return True
            else:
                self._error("OCRテスト環境に問題があります")
                
                issues = validation_result.get("issues", [])
                for issue in issues:
                    self._error(f"  - {issue}")
                
                return False
                
        except Exception as e:
            self._error(f"環境検証中にエラーが発生しました: {str(e)}")
            return False
    
    def run_single_test(self, args) -> bool:
        """単一OCRテストの実行"""
        try:
            # テスト設定の作成
            test_config = OCRTestConfig(
                test_type=OCRTestType(args.test_type),
                language=OCRLanguage(args.language),
                quality_level=OCRQualityLevel(args.quality),
                expected_text=args.expected_text,
                timeout=args.timeout,
                psm_mode=args.psm_mode
            )
            
            self._info(f"OCRテストを実行しています: {args.test_type}")
            
            # プログレスバーの作成
            progress = self._create_progress()
            
            if progress:
                with progress:
                    task = progress.add_task("テスト実行中...", total=100)
                    
                    # テスト実行（進行状況を更新）
                    progress.update(task, advance=30, description="画像生成中...")
                    time.sleep(0.5)  # 視覚的効果のための短い待機
                    
                    progress.update(task, advance=40, description="OCR処理中...")
                    result = self.test_manager.run_single_test(test_config)
                    
                    progress.update(task, advance=30, description="結果評価中...")
                    time.sleep(0.3)
                    
                    progress.update(task, completed=100, description="完了")
            else:
                # Richが利用できない場合の簡単な進行状況表示
                print("画像生成中...")
                print("OCR処理中...")
                result = self.test_manager.run_single_test(test_config)
                print("結果評価中...")
                print("完了")
            
            # 結果の表示
            self._display_test_result(result)
            
            return result.success
            
        except Exception as e:
            self._error(f"テスト実行中にエラーが発生しました: {str(e)}")
            return False
    
    def run_test_suite(self, args) -> bool:
        """テストスイートの実行"""
        try:
            # 設定ファイルの読み込み
            if args.config_file:
                suite = self._load_test_suite_from_config(args.config_file)
            else:
                suite = self._create_default_test_suite(args)
            
            self._info(f"テストスイート '{suite.name}' を実行しています ({len(suite.configs)}個のテスト)")
            
            # プログレスバーの作成
            progress = self._create_progress()
            
            if progress:
                with progress:
                    task = progress.add_task("テストスイート実行中...", total=len(suite.configs))
                    
                    results = []
                    for i, config in enumerate(suite.configs):
                        progress.update(task, advance=1, description=f"テスト {i+1}/{len(suite.configs)} 実行中...")
                        result = self.test_manager.run_single_test(config)
                        results.append(result)
            else:
                # Richが利用できない場合の進行状況表示
                results = []
                for i, config in enumerate(suite.configs):
                    print(f"テスト {i+1}/{len(suite.configs)} 実行中...")
                    result = self.test_manager.run_single_test(config)
                    results.append(result)
            
            # 結果の表示
            self._display_suite_results(results, suite.name)
            
            # レポート生成
            if args.output:
                self._generate_report(results, args.output, args.format)
            
            return all(result.success for result in results)
            
        except Exception as e:
            self._error(f"テストスイート実行中にエラーが発生しました: {str(e)}")
            return False
    
    def list_available_options(self):
        """利用可能なオプションの一覧表示"""
        if self.console:
            # テストタイプ
            test_types_table = Table(title="利用可能なテストタイプ")
            test_types_table.add_column("タイプ", style="cyan")
            test_types_table.add_column("説明")
            
            for test_type in OCRTestType:
                test_types_table.add_row(test_type.value, self._get_test_type_description(test_type))
            
            self.console.print(test_types_table)
            
            # 言語
            languages_table = Table(title="対応言語")
            languages_table.add_column("言語コード", style="cyan")
            languages_table.add_column("言語名")
            
            for language in OCRLanguage:
                languages_table.add_row(language.value, self._get_language_name(language))
            
            self.console.print(languages_table)
            
            # 品質レベル
            quality_table = Table(title="品質レベル")
            quality_table.add_column("レベル", style="cyan")
            quality_table.add_column("説明")
            
            for quality in OCRQualityLevel:
                quality_table.add_row(quality.value, self._get_quality_description(quality))
            
            self.console.print(quality_table)
        else:
            print("=== 利用可能なテストタイプ ===")
            for test_type in OCRTestType:
                print(f"  {test_type.value}: {self._get_test_type_description(test_type)}")
            
            print("\n=== 対応言語 ===")
            for language in OCRLanguage:
                print(f"  {language.value}: {self._get_language_name(language)}")
            
            print("\n=== 品質レベル ===")
            for quality in OCRQualityLevel:
                print(f"  {quality.value}: {self._get_quality_description(quality)}")
    
    def _get_test_type_description(self, test_type: OCRTestType) -> str:
        """テストタイプの説明を取得"""
        descriptions = {
            OCRTestType.ACCURACY: "OCR精度の測定",
            OCRTestType.PERFORMANCE: "処理性能の測定",
            OCRTestType.RELIABILITY: "信頼性の測定"
        }
        return descriptions.get(test_type, "説明なし")
    
    def _get_language_name(self, language: OCRLanguage) -> str:
        """言語名を取得"""
        names = {
            OCRLanguage.JAPANESE: "日本語",
            OCRLanguage.ENGLISH: "英語"
        }
        return names.get(language, "不明")
    
    def _get_quality_description(self, quality: OCRQualityLevel) -> str:
        """品質レベルの説明を取得"""
        descriptions = {
            OCRQualityLevel.HIGH: "高品質（クリーンスキャン）",
            OCRQualityLevel.MEDIUM: "中品質（軽微なノイズ）",
            OCRQualityLevel.LOW: "低品質（ノイズあり、低解像度）"
        }
        return descriptions.get(quality, "説明なし")
    
    def _load_test_suite_from_config(self, config_path: Path) -> OCRTestSuite:
        """設定ファイルからテストスイートを読み込み"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            suite = OCRTestSuite(name=config_data.get("name", "設定ファイルスイート"))
            
            for test_config in config_data.get("tests", []):
                config = OCRTestConfig(
                    test_type=OCRTestType(test_config["test_type"]),
                    language=OCRLanguage(test_config["language"]),
                    quality_level=OCRQualityLevel(test_config["quality_level"]),
                    expected_text=test_config["expected_text"],
                    timeout=test_config.get("timeout", 30.0),
                    psm_mode=test_config.get("psm_mode", 3)
                )
                suite.add_config(config)
            
            return suite
            
        except Exception as e:
            raise OCRTestCLIError(f"設定ファイルの読み込みに失敗しました: {str(e)}")
    
    def _create_default_test_suite(self, args) -> OCRTestSuite:
        """デフォルトテストスイートの作成"""
        suite = OCRTestSuite(name="デフォルトテストスイート")
        
        # 基本的なテスト設定を追加
        basic_tests = [
            (OCRTestType.ACCURACY, OCRLanguage.JAPANESE, OCRQualityLevel.HIGH, "日本語テスト"),
            (OCRTestType.ACCURACY, OCRLanguage.ENGLISH, OCRQualityLevel.HIGH, "English Test"),
            (OCRTestType.PERFORMANCE, OCRLanguage.JAPANESE, OCRQualityLevel.MEDIUM, "性能テスト"),
        ]
        
        for test_type, language, quality, text in basic_tests:
            config = OCRTestConfig(
                test_type=test_type,
                language=language,
                quality_level=quality,
                expected_text=text
            )
            suite.add_config(config)
        
        return suite
    
    def _display_test_result(self, result):
        """テスト結果の表示"""
        if self.console:
            # リッチ表示
            if result.success:
                panel_style = "green"
                status_icon = "✅"
            else:
                panel_style = "red"
                status_icon = "❌"
            
            content = f"""
{status_icon} ステータス: {'成功' if result.success else '失敗'}
📊 信頼度: {result.confidence:.2%}
⏱️ 実行時間: {result.execution_time:.2f}秒
📄 抽出テキスト: {result.extracted_text[:100]}{'...' if len(result.extracted_text) > 100 else ''}
            """.strip()
            
            if result.error:
                content += f"\n❌ エラー: {result.error}"
            
            panel = Panel(content, title="テスト結果", border_style=panel_style)
            self.console.print(panel)
        else:
            # 簡単な表示
            print(f"ステータス: {'成功' if result.success else '失敗'}")
            print(f"信頼度: {result.confidence:.2%}")
            print(f"実行時間: {result.execution_time:.2f}秒")
            print(f"抽出テキスト: {result.extracted_text}")
            if result.error:
                print(f"エラー: {result.error}")
    
    def _display_suite_results(self, results: List, suite_name: str):
        """テストスイート結果の表示"""
        success_count = sum(1 for r in results if r.success)
        total_count = len(results)
        
        if self.console:
            # サマリーテーブル
            summary_table = Table(title=f"テストスイート結果: {suite_name}")
            summary_table.add_column("項目", style="cyan")
            summary_table.add_column("値", style="green")
            
            summary_table.add_row("総テスト数", str(total_count))
            summary_table.add_row("成功", str(success_count))
            summary_table.add_row("失敗", str(total_count - success_count))
            summary_table.add_row("成功率", f"{success_count/total_count:.1%}")
            
            self.console.print(summary_table)
            
            # 詳細結果テーブル
            details_table = Table(title="詳細結果")
            details_table.add_column("No.", style="cyan")
            details_table.add_column("ステータス")
            details_table.add_column("信頼度")
            details_table.add_column("実行時間")
            details_table.add_column("テキスト（一部）")
            
            for i, result in enumerate(results, 1):
                status = "✅ 成功" if result.success else "❌ 失敗"
                confidence = f"{result.confidence:.1%}"
                exec_time = f"{result.execution_time:.2f}s"
                text_preview = result.extracted_text[:30] + "..." if len(result.extracted_text) > 30 else result.extracted_text
                
                details_table.add_row(str(i), status, confidence, exec_time, text_preview)
            
            self.console.print(details_table)
        else:
            print(f"\n=== テストスイート結果: {suite_name} ===")
            print(f"総テスト数: {total_count}")
            print(f"成功: {success_count}")
            print(f"失敗: {total_count - success_count}")
            print(f"成功率: {success_count/total_count:.1%}")
    
    def _generate_report(self, results: List, output_path: Path, format_type: str):
        """レポート生成"""
        try:
            from tests.ocr.reporters.ocr_report_generator import OCRReportGenerator
            
            reporter = OCRReportGenerator()
            
            if format_type.lower() == "html":
                success = reporter.generate_html_report(results, output_path)
            elif format_type.lower() == "json":
                success = reporter.generate_json_report(results, output_path)
            elif format_type.lower() == "csv":
                success = reporter.generate_csv_report(results, output_path)
            else:
                self._error(f"未対応のレポート形式: {format_type}")
                return
            
            if success:
                self._success(f"レポートを生成しました: {output_path}")
            else:
                self._error("レポート生成に失敗しました")
                
        except Exception as e:
            self._error(f"レポート生成中にエラーが発生しました: {str(e)}")


def create_argument_parser() -> argparse.ArgumentParser:
    """コマンドライン引数パーサーの作成"""
    parser = argparse.ArgumentParser(
        description="OCRテストシステム - コマンドラインインターフェース",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  # 環境検証
  python -m tests.ocr.cli.ocr_test_cli validate

  # 単一テスト実行
  python -m tests.ocr.cli.ocr_test_cli single --test-type accuracy --language japanese --expected-text "テスト文書"

  # テストスイート実行
  python -m tests.ocr.cli.ocr_test_cli suite --output report.html --format html

  # 利用可能なオプション一覧
  python -m tests.ocr.cli.ocr_test_cli list-options
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="利用可能なコマンド")
    
    # 環境検証コマンド
    validate_parser = subparsers.add_parser("validate", help="OCRテスト環境の検証")
    
    # 単一テストコマンド
    single_parser = subparsers.add_parser("single", help="単一OCRテストの実行")
    single_parser.add_argument("--test-type", required=True, choices=[t.value for t in OCRTestType],
                              help="テストタイプ")
    single_parser.add_argument("--language", required=True, choices=[l.value for l in OCRLanguage],
                              help="対象言語")
    single_parser.add_argument("--quality", default="high", choices=[q.value for q in OCRQualityLevel],
                              help="画質レベル")
    single_parser.add_argument("--expected-text", required=True, help="期待するテキスト")
    single_parser.add_argument("--timeout", type=float, default=30.0, help="タイムアウト（秒）")
    single_parser.add_argument("--psm-mode", type=int, default=3, help="TesseractのPSMモード")
    
    # テストスイートコマンド
    suite_parser = subparsers.add_parser("suite", help="テストスイートの実行")
    suite_parser.add_argument("--config-file", type=Path, help="テスト設定ファイル")
    suite_parser.add_argument("--output", type=Path, help="レポート出力ファイル")
    suite_parser.add_argument("--format", default="html", choices=["html", "json", "csv"],
                             help="レポート形式")
    
    # オプション一覧コマンド
    list_parser = subparsers.add_parser("list-options", help="利用可能なオプションの一覧表示")
    
    return parser


def main():
    """メイン関数"""
    parser = create_argument_parser()
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        return
    
    # OCRテストCLIの初期化
    try:
        cli = OCRTestCLI()
    except Exception as e:
        print(f"CLI初期化エラー: {e}", file=sys.stderr)
        sys.exit(1)
    
    # コマンドの実行
    try:
        if args.command == "validate":
            success = cli.validate_environment()
            sys.exit(0 if success else 1)
        
        elif args.command == "single":
            success = cli.run_single_test(args)
            sys.exit(0 if success else 1)
        
        elif args.command == "suite":
            success = cli.run_test_suite(args)
            sys.exit(0 if success else 1)
        
        elif args.command == "list-options":
            cli.list_available_options()
            sys.exit(0)
        
        else:
            cli._error(f"未知のコマンド: {args.command}")
            sys.exit(1)
    
    except KeyboardInterrupt:
        cli._info("ユーザーによって中断されました")
        sys.exit(130)
    except Exception as e:
        cli._error(f"予期しないエラー: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()