# プロジェクト構造ドキュメント

PDF Splitter アプリケーションの完全なプロジェクト構造

## ディレクトリ構造

```
pdf-splitter/
│
├── README.md                   # プロジェクト概要とクイックスタート
├── LICENSE                     # MITライセンス
├── CHANGELOG.md               # バージョン履歴
├── pyproject.toml             # 現代的なPythonパッケージング設定
├── setup.py                   # 従来型パッケージング（互換性用）
├── MANIFEST.in                # パッケージ配布ファイル指定
├── requirements.txt           # 本番依存関係
├── requirements-test.txt      # テスト用依存関係
├── .gitignore                 # Git除外設定
│
├── config.json.template       # 設定ファイルテンプレート
├── config.json                # 実際の設定ファイル（ユーザー作成）
│
├── main.py                    # アプリケーションエントリーポイント
│
├── src/                       # メインソースコード
│   ├── __init__.py            # パッケージ初期化
│   ├── config/                # 設定管理
│   │   ├── __init__.py
│   │   └── config_manager.py  # ConfigManagerクラス
│   ├── logging/               # ログ管理
│   │   ├── __init__.py
│   │   └── logger_manager.py  # LoggerManagerクラス
│   ├── file/                  # ファイル操作
│   │   ├── __init__.py
│   │   └── file_manager.py    # FileManagerクラス
│   ├── pdf/                   # PDF処理
│   │   ├── __init__.py
│   │   └── pdf_processor.py   # PDFProcessorクラス
│   ├── ocr/                   # OCR処理
│   │   ├── __init__.py
│   │   └── ocr_engine.py      # OCREngineクラス
│   └── service/               # メインサービス
│       ├── __init__.py
│       └── pdf_splitter_service.py  # PDFSplitterServiceクラス
│
├── tests/                     # テストファイル
│   ├── conftest.py            # pytest設定と共有フィクスチャ
│   ├── test_config_manager.py # ConfigManager単体テスト
│   ├── test_logger_manager.py # LoggerManager単体テスト
│   ├── test_file_manager.py   # FileManager単体テスト
│   ├── test_pdf_processor.py  # PDFProcessor単体テスト
│   ├── test_ocr_engine.py     # OCREngine単体テスト
│   ├── test_pdf_splitter_service.py  # PDFSplitterService単体テスト
│   ├── test_integration.py    # 統合テスト
│   ├── test_e2e.py           # エンドツーエンドテスト
│   ├── test_performance.py   # パフォーマンステスト
│   └── run_integration_tests.py  # テストランナー
│
├── docs/                      # ドキュメント
│   ├── setup.md              # 詳細セットアップガイド
│   └── project_structure.md  # このファイル
│
├── logs/                      # ログファイル（実行時生成）
│   └── app.log               # アプリケーションログ
│
├── input/                     # 入力PDFファイル（ユーザー作成）
├── output/                    # 出力ファイル（実行時生成）
│
├── Dockerfile                 # Dockerコンテナ設定
├── docker-compose.yml        # Docker Compose設定
├── build_and_distribute.py   # 配布自動化スクリプト
└── install.py                # インストールスクリプト
```

## 主要コンポーネント

### 1. 設定管理 (src/config/)
- **ConfigManager**: JSON設定ファイルの読み込みと管理
- 入力/出力ディレクトリ、分割マーカー、OCR設定を管理

### 2. ログ管理 (src/logging/)
- **LoggerManager**: 統一されたログ出力
- コンソール出力とファイル出力の両方に対応
- ログレベルとフォーマットの管理

### 3. ファイル操作 (src/file/)
- **FileManager**: 安全なファイル・ディレクトリ操作
- ファイル名サニタイズと重複処理
- クロスプラットフォーム対応

### 4. PDF処理 (src/pdf/)
- **PDFProcessor**: PDF読み込み、分割、保存
- 分割マーカー検索とページ範囲抽出
- pypdfライブラリを使用

### 5. OCR処理 (src/ocr/)
- **OCREngine**: 画像からのテキスト抽出
- Tesseract OCRエンジンを使用
- 画像前処理による精度向上

### 6. メインサービス (src/service/)
- **PDFSplitterService**: 全コンポーネントの統合
- 処理ワークフローの管理
- エラーハンドリングと状態管理

## 設定ファイル

### config.json の主要設定項目
```json
{
  "folders": {
    "input_directory": "./input",
    "output_directory": "./output"
  },
  "processing": {
    "split_marker_pattern": "@分割区切りページ:(.+)",
    "auto_detect_encoding": true,
    "preserve_bookmarks": false
  },
  "ocr": {
    "enabled": true,
    "language": "jpn+eng"
  },
  "logging": {
    "level": "INFO",
    "console_output": true,
    "file_output": true
  }
}
```

## テスト構造

### テストタイプ
1. **単体テスト**: 各コンポーネントの個別テスト
2. **統合テスト**: コンポーネント間の統合テスト
3. **エンドツーエンドテスト**: 完全なワークフローテスト
4. **パフォーマンステスト**: 性能要件の検証

### テスト実行方法
```bash
# 全テスト実行
pytest tests/

# 単体テストのみ
pytest tests/test_*.py

# 統合テスト
python tests/run_integration_tests.py

# 特定のテスト
pytest tests/test_config_manager.py -v
```

## パッケージング

### 配布ファイル
- **Wheel パッケージ**: `dist/*.whl`
- **ソースアーカイブ**: `dist/*.tar.gz`
- **Docker イメージ**: `docker build`

### インストール方法
```bash
# 通常インストール
pip install pdf-splitter

# 開発用インストール
pip install -e .[dev]

# テスト用依存関係込み
pip install -e .[test]
```

## 開発ワークフロー

### 1. 開発環境セットアップ
```bash
git clone <repository>
cd pdf-splitter
python install.py --dev
```

### 2. 開発作業
```bash
# コード編集
# テスト実行
pytest tests/
# コード品質チェック
flake8 src/
black src/
```

### 3. 配布準備
```bash
python build_and_distribute.py
```

## システム要件

### 必須要件
- Python 3.8以上
- Tesseract OCRエンジン
- Poppler ライブラリ

### 推奨環境
- Windows 10/11, macOS 10.15+, Linux (Ubuntu 18.04+)
- メモリ: 4GB以上
- ディスク容量: 1GB以上の空き容量

## セキュリティ考慮事項

### 実装済み対策
- ファイル名サニタイズ
- ディレクトリトラバーサル防止
- 入力検証
- 安全なファイル操作

### 推奨事項
- 信頼できるPDFファイルのみ処理
- 定期的な依存関係更新
- ログファイルの適切な管理

## 拡張可能性

### 将来の拡張候補
- Web UIインターフェース
- API サーバー機能
- 複数言語OCR対応の拡張
- クラウドストレージ連携
- バッチ処理の高度化

### アーキテクチャの特徴
- モジュラー設計
- 依存性注入パターン
- 設定ベースの制御
- プラグイン可能な構造
