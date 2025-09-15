# OCRテストシステム ユーザーガイド

## 目次

1. [概要](#概要)
2. [環境セットアップ](#環境セットアップ)
3. [基本的な使用方法](#基本的な使用方法)
4. [コマンドラインインターフェース](#コマンドラインインターフェース)
5. [設定ファイルのカスタマイズ](#設定ファイルのカスタマイズ)
6. [テストスイートの作成](#テストスイートの作成)
7. [レポートの理解と活用](#レポートの理解と活用)
8. [トラブルシューティング](#トラブルシューティング)
9. [ベストプラクティス](#ベストプラクティス)
10. [API リファレンス](#apiリファレンス)

---

## 概要

OCRテストシステムは、PDF分割アプリケーションのOCR機能の品質を継続的に監視・評価するための包括的なテストフレームワークです。

### 主な機能

- **多様なテスト実行**: 精度、性能、信頼性の3つの観点からOCR機能をテスト
- **自動画像生成**: 様々な品質レベルのテスト用PDF画像を自動生成
- **包括的な評価**: 統計的分析とベンチマーク評価による詳細な結果分析
- **豊富なレポート**: HTML、JSON、CSVでの多形式レポート出力
- **環境検証**: Tesseract環境の自動検証と問題診断
- **柔軟な設定**: YAML設定ファイルによるカスタマイズ対応

### システム要件

- Python 3.8以上
- Tesseract OCR 4.0以上
- 日本語および英語言語パック
- 推奨メモリ: 512MB以上
- 推奨ディスク容量: 100MB以上

---

## 環境セットアップ

### 1. Tesseractのインストール

#### Windows

```powershell
# Chocolateyを使用する場合
choco install tesseract

# 手動インストール
# https://github.com/UB-Mannheim/tesseract/wiki からダウンロード
```

#### macOS

```bash
# Homebrewを使用
brew install tesseract tesseract-lang
```

#### Linux (Ubuntu/Debian)

```bash
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-jpn tesseract-ocr-eng
```

### 2. Python依存関係のインストール

```bash
# 必須依存関係
pip install Pillow pytest

# オプション依存関係（推奨）
pip install reportlab pdf2image matplotlib rich pyyaml
```

### 3. 環境検証

```bash
# 環境が正しく設定されているかチェック
python -m tests.ocr.cli.ocr_test_cli validate
```

---

## 基本的な使用方法

### 1. Pythonコードでの実行

```python
from tests.ocr.managers.ocr_test_manager import OCRTestManager
from tests.ocr.models.ocr_test_models import OCRTestConfig, OCRTestType, OCRLanguage, OCRQualityLevel
from src.config.config_manager import ConfigManager
from src.logging.logger_manager import LoggerManager
from src.ocr.ocr_engine import OCREngine

# 必要なコンポーネントを初期化
config_manager = ConfigManager()
logger_manager = LoggerManager()
ocr_engine = OCREngine(config_manager=config_manager, logger=logger_manager.get_logger("ocr"))

# OCRテストマネージャーの作成
test_manager = OCRTestManager(
    config_manager=config_manager,
    logger=logger_manager.get_logger("ocr_test"),
    ocr_engine=ocr_engine
)

# 単一テストの実行
test_config = OCRTestConfig(
    test_type=OCRTestType.ACCURACY,
    language=OCRLanguage.JAPANESE,
    quality_level=OCRQualityLevel.HIGH,
    expected_text="これはテスト文書です。"
)

result = test_manager.run_single_test(test_config)
print(f"テスト結果: 成功={result.success}, 信頼度={result.confidence:.2%}")
```

### 2. テストスイートの実行

```python
from tests.ocr.models.ocr_test_models import OCRTestSuite

# テストスイートの作成
suite = OCRTestSuite(name="基本テストスイート")

# 複数のテスト設定を追加
configs = [
    OCRTestConfig(OCRTestType.ACCURACY, OCRLanguage.JAPANESE, OCRQualityLevel.HIGH, "日本語テスト"),
    OCRTestConfig(OCRTestType.ACCURACY, OCRLanguage.ENGLISH, OCRQualityLevel.HIGH, "English Test"),
    OCRTestConfig(OCRTestType.PERFORMANCE, OCRLanguage.JAPANESE, OCRQualityLevel.MEDIUM, "性能テスト")
]

for config in configs:
    suite.add_config(config)

# テストスイート実行
results = test_manager.run_test_suite(suite)
print(f"実行完了: {len(results)}個のテストが実行されました")
```

---

## コマンドラインインターフェース

### 1. 環境検証

```bash
# OCRテスト環境の検証
python -m tests.ocr.cli.ocr_test_cli validate
```

### 2. 単一テストの実行

```bash
# 基本的な精度テスト
python -m tests.ocr.cli.ocr_test_cli single \
    --test-type accuracy \
    --language japanese \
    --quality high \
    --expected-text "これは日本語のテストです。"

# 英語の性能テスト（タイムアウト設定）
python -m tests.ocr.cli.ocr_test_cli single \
    --test-type performance \
    --language english \
    --quality medium \
    --expected-text "This is a performance test." \
    --timeout 15.0
```

### 3. テストスイートの実行

```bash
# デフォルトテストスイートの実行
python -m tests.ocr.cli.ocr_test_cli suite

# 設定ファイルを使用したテストスイート実行
python -m tests.ocr.cli.ocr_test_cli suite \
    --config-file tests/ocr/config/my_test_suite.json \
    --output test_report.html \
    --format html

# JSON形式でのレポート出力
python -m tests.ocr.cli.ocr_test_cli suite \
    --output results.json \
    --format json
```

### 4. 利用可能なオプションの確認

```bash
# 使用可能なテストタイプ、言語、品質レベルを表示
python -m tests.ocr.cli.ocr_test_cli list-options
```

---

## 設定ファイルのカスタマイズ

### 1. 設定ファイルテンプレートの作成

```bash
# デフォルト設定ファイルテンプレートをコピー
cp tests/ocr/config/ocr_test_config.yaml.template my_config.yaml
```

### 2. 設定ファイルの編集例

```yaml
# カスタム設定例
ocr:
  tesseract_cmd: "/usr/local/bin/tesseract"  # カスタムパス
  default_language: "jpn+eng"  # 日本語+英語
  default_timeout: 45.0  # タイムアウト延長

ocr_testing:
  output_directory: "custom_output"
  parallel_execution:
    enabled: true
    max_workers: 4  # 並列実行数を増加
  
  # カスタムテストスイート
  test_suites:
    my_custom_suite:
      name: "カスタムテストスイート"
      tests:
        - test_type: "accuracy"
          language: "japanese"
          quality_level: "high"
          expected_text: "カスタムテスト文書"
          timeout: 20.0

reporting:
  default_formats: ["html", "json", "csv"]  # 全形式で出力
  html:
    include_charts: true
    responsive_design: true
```

### 3. プログラムでの設定利用

```python
from tests.ocr.config.ocr_test_config_manager import load_ocr_test_config

# カスタム設定の読み込み
config = load_ocr_test_config("my_config.yaml")

# 設定値の取得
tesseract_cmd = config.get_config("ocr.tesseract_cmd")
max_workers = config.get_config("ocr_testing.parallel_execution.max_workers")

# テストスイート設定の取得
suite_config = config.get_test_suite_config("my_custom_suite")
```

---

## テストスイートの作成

### 1. JSON形式でのテストスイート定義

```json
{
  "name": "包括的品質テストスイート",
  "description": "OCR機能の全面的な品質チェック",
  "tests": [
    {
      "test_type": "accuracy",
      "language": "japanese",
      "quality_level": "high",
      "expected_text": "高品質日本語文書のテスト",
      "timeout": 30.0,
      "psm_mode": 3
    },
    {
      "test_type": "accuracy",
      "language": "english",
      "quality_level": "high",  
      "expected_text": "High quality English document test",
      "timeout": 30.0
    },
    {
      "test_type": "performance",
      "language": "japanese",
      "quality_level": "medium",
      "expected_text": "性能測定用の長い文書です。この文書はOCR処理の性能を測定するために使用されます。",
      "timeout": 60.0
    },
    {
      "test_type": "reliability",
      "language": "japanese",
      "quality_level": "low",
      "expected_text": "ノイズを含む低品質文書での信頼性テスト",
      "timeout": 45.0
    }
  ]
}
```

### 2. プログラムでのテストスイート作成

```python
from tests.ocr.models.ocr_test_models import OCRTestSuite, OCRTestConfig

def create_regression_test_suite():
    """回帰テスト用のテストスイートを作成"""
    suite = OCRTestSuite(name="回帰テストスイート")
    
    # 以前のバージョンで成功していたテストケース
    known_good_cases = [
        ("日本語基本テスト", "japanese", "high"),
        ("English basic test", "english", "high"),
        ("数字と記号: 123-456-7890", "japanese", "medium"),
        ("Mixed 日本語 and English", "japanese", "medium")
    ]
    
    for text, language, quality in known_good_cases:
        config = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage(language.upper()),
            quality_level=OCRQualityLevel(quality.upper()),
            expected_text=text
        )
        suite.add_config(config)
    
    return suite

# 使用例
regression_suite = create_regression_test_suite()
results = test_manager.run_test_suite(regression_suite)
```

---

## レポートの理解と活用

### 1. HTMLレポートの読み方

HTMLレポートには以下の情報が含まれています：

- **実行サマリー**: 全体的な成功率、平均信頼度、実行時間
- **詳細結果テーブル**: 各テストの個別結果
- **チャートとグラフ**: 視覚的な分析結果
- **ベンチマーク分析**: 性能比較と傾向分析

### 2. JSONレポートの構造

```json
{
  "metadata": {
    "test_suite_name": "基本テストスイート",
    "execution_time": "2024-01-15 10:30:00",
    "total_tests": 5,
    "success_rate": 0.8
  },
  "summary": {
    "successful_tests": 4,
    "failed_tests": 1,
    "average_confidence": 0.92,
    "total_execution_time": 45.2
  },
  "results": [
    {
      "config_id": "test_001",
      "test_type": "accuracy",
      "language": "japanese",
      "expected_text": "テスト文書",
      "extracted_text": "テスト文書",
      "confidence": 0.98,
      "execution_time": 2.1,
      "success": true,
      "accuracy_score": 1.0,
      "error": null
    }
  ],
  "evaluation": {
    "overall_score": 0.85,
    "accuracy_score": 0.90,
    "confidence_score": 0.88,
    "performance_score": 0.78
  }
}
```

### 3. レポートデータの活用

```python
import json
from pathlib import Path

def analyze_test_trends(report_files):
    """複数のレポートファイルから傾向を分析"""
    trends = {
        "success_rates": [],
        "confidence_scores": [],
        "execution_times": []
    }
    
    for report_file in report_files:
        with open(report_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        trends["success_rates"].append(data["metadata"]["success_rate"])
        trends["confidence_scores"].append(data["summary"]["average_confidence"])
        trends["execution_times"].append(data["summary"]["total_execution_time"])
    
    # 傾向分析
    print(f"成功率の平均: {sum(trends['success_rates'])/len(trends['success_rates']):.2%}")
    print(f"信頼度の平均: {sum(trends['confidence_scores'])/len(trends['confidence_scores']):.2%}")
    
    return trends
```

---

## トラブルシューティング

### よくある問題と解決方法

#### 1. Tesseractが見つからない

**エラー**: `tesseract command not found`

**解決方法**:
```bash
# Tesseractがインストールされているか確認
tesseract --version

# パスが通っているか確認
which tesseract

# 設定ファイルで絶対パスを指定
# config.yaml
ocr:
  tesseract_cmd: "/usr/local/bin/tesseract"  # フルパスを指定
```

#### 2. 言語パックが見つからない

**エラー**: `Language 'jpn' not found`

**解決方法**:
```bash
# インストールされている言語パックを確認
tesseract --list-langs

# 日本語言語パックのインストール
# Ubuntu/Debian
sudo apt-get install tesseract-ocr-jpn

# macOS
brew install tesseract-lang

# Windows（手動インストール）
# https://github.com/tesseract-ocr/tessdata から jpn.traineddata をダウンロード
```

#### 3. メモリ不足エラー

**エラー**: `MemoryError during image generation`

**解決方法**:
```yaml
# 設定ファイルで画像サイズを調整
ocr_testing:
  image_generation:
    default_width: 600  # デフォルト800から削減
    default_height: 450  # デフォルト600から削減
    high_quality_dpi: 200  # デフォルト300から削減

  parallel_execution:
    enabled: false  # 並列実行を無効化
    max_workers: 1
```

#### 4. テストが時間切れになる

**エラー**: `Test timeout after 30 seconds`

**解決方法**:
```python
# 個別テストのタイムアウト延長
config = OCRTestConfig(
    test_type=OCRTestType.ACCURACY,
    language=OCRLanguage.JAPANESE,
    quality_level=OCRQualityLevel.HIGH,
    expected_text="長い文書のテスト",
    timeout=60.0  # 30秒から60秒に延長
)

# または設定ファイルでデフォルト値を変更
# config.yaml
ocr:
  default_timeout: 60.0
```

#### 5. 依存関係のインポートエラー

**エラー**: `ImportError: No module named 'PIL'`

**解決方法**:
```bash
# 必須依存関係のインストール
pip install Pillow pytest

# オプション依存関係のインストール
pip install reportlab pdf2image matplotlib rich pyyaml

# 仮想環境を使用している場合は、正しい環境でインストール
python -m venv ocr_test_env
source ocr_test_env/bin/activate  # Windowsの場合: ocr_test_env\\Scripts\\activate
pip install -r requirements.txt
```

### デバッグ手法

#### 1. 詳細ログの有効化

```yaml
# config.yaml
debug:
  enabled: true
  verbose_logging: true
  save_intermediate_files: true

logging:
  level: "DEBUG"
  module_levels:
    "tests.ocr": "DEBUG"
```

#### 2. 中間ファイルの確認

```python
# 中間ファイルを保存してデバッグ
test_manager.run_single_test(config, save_intermediate=True)

# 生成された画像ファイルを手動確認
# temp/ ディレクトリ内のファイルをチェック
```

#### 3. ステップバイステップ実行

```python
# 各ステップを個別に実行してデバッグ
from tests.ocr.generators.ocr_test_image_generator import OCRTestImageGenerator
from tests.ocr.executors.ocr_test_executor import OCRTestExecutor

# 1. 画像生成のテスト
generator = OCRTestImageGenerator()
result = generator.generate_clean_scan_pdf("テスト", Path("debug_test.pdf"))
print(f"画像生成: {result}")

# 2. OCR実行のテスト
executor = OCRTestExecutor(ocr_engine)
test_result = executor.execute_single_test(config, Path("debug_test.pdf"))
print(f"OCR実行: {test_result}")
```

---

## ベストプラクティス

### 1. テスト設計のベストプラクティス

#### テストケースの選択
```python
# 良い例：段階的なテストケース
def create_comprehensive_test_suite():
    suite = OCRTestSuite(name="段階的品質テスト")
    
    # 基本ケース（高品質）
    suite.add_config(OCRTestConfig(
        test_type=OCRTestType.ACCURACY,
        language=OCRLanguage.JAPANESE,
        quality_level=OCRQualityLevel.HIGH,
        expected_text="基本的な日本語文書"
    ))
    
    # 困難ケース（低品質）
    suite.add_config(OCRTestConfig(
        test_type=OCRTestType.RELIABILITY,
        language=OCRLanguage.JAPANESE,
        quality_level=OCRQualityLevel.LOW,
        expected_text="ノイズを含む文書"
    ))
    
    # 境界ケース（特殊文字）
    suite.add_config(OCRTestConfig(
        test_type=OCRTestType.ACCURACY,
        language=OCRLanguage.JAPANESE,
        quality_level=OCRQualityLevel.MEDIUM,
        expected_text="数字123と記号@#$を含む文書"
    ))
    
    return suite
```

#### テスト頻度の設定
```bash
# 継続的インテグレーションでの実行例
# 毎日実行: 基本的なテストスイート
0 9 * * * python -m tests.ocr.cli.ocr_test_cli suite --config basic_daily.yaml

# 週次実行: 包括的なテストスイート  
0 9 * * 1 python -m tests.ocr.cli.ocr_test_cli suite --config comprehensive_weekly.yaml
```

### 2. 性能最適化

#### 並列実行の活用
```yaml
# 高性能マシンでの設定例
ocr_testing:
  parallel_execution:
    enabled: true
    max_workers: 4  # CPUコア数に応じて調整
  
  timeouts:
    ocr_processing: 15.0  # 並列実行時は短縮可能
```

#### メモリ使用量の最適化
```python
# 大量テスト実行時のメモリ管理
def run_large_test_suite_optimized(test_configs):
    batch_size = 10  # バッチサイズを制限
    
    for i in range(0, len(test_configs), batch_size):
        batch = test_configs[i:i+batch_size]
        
        # バッチ実行
        results = test_manager.run_batch_tests(batch)
        
        # 結果を保存して中間結果をクリア
        save_batch_results(results, batch_number=i//batch_size)
        
        # メモリクリーンアップ
        test_manager.cleanup_temp_resources()
```

### 3. 継続的品質監視

#### 品質しきい値の設定
```python
def validate_ocr_quality(results, thresholds=None):
    """OCR品質の検証"""
    if thresholds is None:
        thresholds = {
            "min_success_rate": 0.90,  # 90%以上の成功率
            "min_confidence": 0.85,    # 85%以上の信頼度
            "max_execution_time": 30.0  # 30秒以内の実行時間
        }
    
    success_rate = sum(1 for r in results if r.success) / len(results)
    avg_confidence = sum(r.confidence for r in results) / len(results)
    avg_execution_time = sum(r.execution_time for r in results) / len(results)
    
    violations = []
    
    if success_rate < thresholds["min_success_rate"]:
        violations.append(f"成功率が基準を下回りました: {success_rate:.2%}")
    
    if avg_confidence < thresholds["min_confidence"]:
        violations.append(f"信頼度が基準を下回りました: {avg_confidence:.2%}")
    
    if avg_execution_time > thresholds["max_execution_time"]:
        violations.append(f"実行時間が基準を上回りました: {avg_execution_time:.1f}秒")
    
    return len(violations) == 0, violations
```

#### 異常検知
```python
def detect_quality_regression(current_results, historical_results):
    """品質回帰の検知"""
    current_score = calculate_overall_score(current_results)
    historical_avg = sum(calculate_overall_score(r) for r in historical_results) / len(historical_results)
    
    # 5%以上の性能低下を回帰と判定
    regression_threshold = 0.05
    
    if current_score < historical_avg - regression_threshold:
        return True, f"品質回帰を検出: {current_score:.2%} < {historical_avg:.2%}"
    
    return False, None
```

---

## API リファレンス

### 主要クラス

#### OCRTestManager
OCRテストシステムの中心となるマネージャークラス。

```python
class OCRTestManager:
    def __init__(self, config_manager, logger, ocr_engine, file_manager=None):
        """OCRテストマネージャーを初期化"""
    
    def run_single_test(self, config: OCRTestConfig) -> OCRTestResult:
        """単一テストの実行"""
    
    def run_test_suite(self, suite: OCRTestSuite) -> List[OCRTestResult]:
        """テストスイートの実行"""
    
    def validate_environment(self) -> Dict[str, Any]:
        """環境検証の実行"""
```

#### OCRTestConfig
個別テストの設定を定義するデータクラス。

```python
@dataclass
class OCRTestConfig:
    test_type: OCRTestType
    language: OCRLanguage  
    quality_level: OCRQualityLevel
    expected_text: str
    timeout: float = 30.0
    psm_mode: int = 3
    oem_mode: int = 1
    
    def is_valid(self) -> bool:
        """設定の妥当性を検証"""
```

#### OCRTestResult
テスト実行結果を格納するデータクラス。

```python
@dataclass  
class OCRTestResult:
    config_id: str
    extracted_text: str
    confidence: float
    execution_time: float
    success: bool
    error: Optional[str] = None
    accuracy_score: Optional[float] = None
```

### ユーティリティ関数

#### 設定管理
```python
from tests.ocr.config import load_ocr_test_config, create_default_config_file

# 設定の読み込み
config = load_ocr_test_config("my_config.yaml")

# デフォルト設定ファイルの作成
create_default_config_file("new_config.yaml")
```

#### レポート生成
```python
from tests.ocr.reporters.ocr_report_generator import OCRReportGenerator

reporter = OCRReportGenerator()

# HTMLレポート生成
reporter.generate_html_report(results, "report.html")

# JSONレポート生成
reporter.generate_json_report(results, "report.json")

# CSVレポート生成
reporter.generate_csv_report(results, "report.csv")
```

### コマンドライン引数

#### 基本コマンド
```bash
# 環境検証
python -m tests.ocr.cli.ocr_test_cli validate

# 単一テスト
python -m tests.ocr.cli.ocr_test_cli single [OPTIONS]

# テストスイート
python -m tests.ocr.cli.ocr_test_cli suite [OPTIONS]

# オプション一覧
python -m tests.ocr.cli.ocr_test_cli list-options
```

#### 単一テストオプション
- `--test-type`: テストタイプ（accuracy, performance, reliability）
- `--language`: 言語（japanese, english）
- `--quality`: 品質レベル（high, medium, low）
- `--expected-text`: 期待するテキスト
- `--timeout`: タイムアウト（秒）
- `--psm-mode`: TesseractのPSMモード

#### テストスイートオプション
- `--config-file`: 設定ファイルパス
- `--output`: 出力ファイルパス
- `--format`: レポート形式（html, json, csv）

---

## まとめ

このガイドでは、OCRテストシステムの基本的な使用方法から高度な活用法まで、包括的に説明しました。

### 次のステップ

1. **環境セットアップ**: まず`validate`コマンドで環境を確認
2. **基本テスト実行**: 単一テストから始めて操作に慣れる
3. **設定カスタマイズ**: 要件に応じて設定ファイルを調整
4. **継続的監視**: CI/CDパイプラインに組み込んで品質を継続監視
5. **高度な活用**: カスタムテストスイートやレポート分析の実装

### サポート

- **問題報告**: GitHubのissueで報告
- **機能要望**: discussions での提案
- **ドキュメント**: このガイドの改善提案も歓迎

OCRテストシステムを活用して、より高品質なOCR機能の開発を実現しましょう！