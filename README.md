# PDF分割アプリケーション

スキャナーで読み込まれたPDFファイルを特定の文字列マーカーに基づいて自動分割するPythonアプリケーションです。OCR（光学文字認識）機能により、スキャン画像内のテキストからも分割マーカーを検出できます。

## 主な機能

- **自動PDF分割**: `@分割区切りページ:ファイル名` マーカーに基づく自動分割
- **OCR対応**: スキャン画像からのテキスト抽出（Tesseract使用）
- **警告機能**: 最初の分割マーカー前のページを警告ファイルとして自動出力
- **バッチ処理**: フォルダ内の複数PDFファイルの一括処理
- **日本語対応**: 日本語ファイル名とOCR処理に完全対応
- **設定管理**: JSON設定ファイルによる柔軟な設定管理
- **詳細ログ**: 処理状況の詳細ログ出力
- **プレビュー機能**: 実際の処理前に分割予定を確認

## 分割マーカーの仕様

PDFファイル内に以下の形式で分割マーカーを配置します：

```
@分割区切りページ:出力ファイル名
```

### 分割動作

1. **分割マーカーページ**: マーカー文字列のみが含まれるページ
2. **分割処理**: マーカーページの**次のページ**から新しいファイルとして分割
3. **警告機能**: 最初のマーカー前にページがある場合、`warning_yyyymmddhhmmss.pdf`として出力

### マーカー例

- `@分割区切りページ:契約書001` → `契約書001.pdf`として出力
- `@分割区切りページ:Section1` → `Section1.pdf`として出力

## インストール手順

### 1. プロジェクトのクローン
```bash
git clone https://github.com/ctcmori/pdfsplit.git
cd pdfsplit
```

### 2. 仮想環境の作成（推奨）
```bash
python -m venv test-env
# Windows
test-env\\Scripts\\activate
# macOS/Linux
source test-env/bin/activate
```

### 3. 依存関係のインストール
```bash
pip install -r requirements.txt
```

### 4. Tesseract OCRのインストール
- Windows: [GitHub Releases](https://github.com/UB-Mannheim/tesseract/wiki)からインストール
- macOS: `brew install tesseract tesseract-lang-jpn`
- Ubuntu: `sudo apt install tesseract-ocr tesseract-ocr-jpn`

### 5. 設定ファイルの準備
```bash
cp config.json.template config.json
# config.jsonを環境に合わせて編集
```

## 使用方法

### 基本的な使用方法

1. **設定ファイルの編集**
   ```json
   {
     "folders": {
       "input_folder": "C:\\\\Temp\\\\INPUT",
       "output_folder": "C:\\\\Temp\\\\OUTPUT"
     },
     "processing": {
       "split_marker": "@分割区切りページ:(.+)"
     }
   }
   ```

2. **PDFファイルの配置**
   - 分割したいPDFファイルを入力フォルダに配置

3. **アプリケーションの実行**
   ```bash
   python main.py
   ```

### コマンドラインオプション

```bash
# デフォルト設定で実行
python main.py

# カスタム設定ファイルを指定
python main.py -c custom_config.json

# 詳細ログ出力で実行
python main.py -v

# 特定のファイルのみ処理
python main.py -f input_file.pdf

# プレビューモード（実際の分割は行わない）
python main.py --preview
```

## テスト

### テスト用PDFファイルの生成

```bash
python create_test_pdfs.py
```

生成されるテストファイル：
- `基本分割テスト.pdf` - 基本的な分割動作のテスト
- `複数分割テスト.pdf` - 複数マーカーのテスト
- `長文書テスト.pdf` - パフォーマンステスト用
- `サンプル契約書.pdf` - 実際の文書に近い形式
- `warning_test.pdf` - 警告機能のテスト用

### テストの実行

```bash
# 単体テスト
python -m pytest tests/

# 統合テスト
python tests/test_integration.py

# 簡単な動作確認
python test_simple.py

# 警告機能テスト
python test_warning.py
```

## 出力ファイル

### 通常の分割ファイル
- マーカーで指定されたファイル名で出力
- 分割マーカーページは含まれない
- マーカーの次のページから開始

### 警告ファイル
- ファイル名: `warning_yyyymmddhhmmss.pdf`
- 内容: 最初の分割マーカー前のページ
- ログとコンソールに警告メッセージを出力

## 技術仕様

- **PDF処理**: pypdf ライブラリ
- **OCR**: Tesseract 4.x
- **対応言語**: 日本語、英語
- **ファイル形式**: PDF入力、PDF出力
- **文字エンコーディング**: UTF-8
- **ログ形式**: 構造化ログ

## プロジェクト構成

```
pdfsplit/
├── src/                    # ソースコード
│   ├── config/            # 設定管理
│   │   ├── __init__.py
│   │   └── config_manager.py
│   ├── file/              # ファイル操作
│   │   ├── __init__.py
│   │   └── file_manager.py
│   ├── logging/           # ログ管理
│   │   ├── __init__.py
│   │   └── logger_manager.py
│   ├── ocr/               # OCR処理
│   │   ├── __init__.py
│   │   └── ocr_engine.py
│   ├── pdf/               # PDF処理
│   │   ├── __init__.py
│   │   └── pdf_processor.py
│   └── service/           # サービス層
│       ├── __init__.py
│       └── pdf_splitter_service.py
├── tests/                 # テストコード
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_*.py
│   └── run_integration_tests.py
├── docs/                  # ドキュメント
│   ├── project_structure.md
│   └── setup.md
├── logs/                  # ログファイル
├── config.json           # 設定ファイル
├── config.json.template  # 設定テンプレート
├── requirements.txt      # 依存関係
├── requirements-test.txt # テスト用依存関係
├── pyproject.toml        # プロジェクト設定
├── setup.py             # セットアップスクリプト
├── main.py              # メインエントリーポイント
├── create_test_pdfs.py  # テストPDF生成
├── test_simple.py       # 簡単テスト
└── test_warning.py      # 警告機能テスト
```

## トラブルシューティング

### よくある問題

1. **OCRエラー**
   ```
   解決方法: Tesseractのインストールとパス設定を確認
   Windows: 環境変数PATHにTesseractのbinフォルダを追加
   ```

2. **日本語フォントエラー**
   ```
   解決方法: システムに日本語フォントがインストールされているか確認
   Windows: MS Gothic, Yu Gothic, Meiryoなど
   ```

3. **メモリエラー**
   ```
   解決方法: config.jsonでメモリ制限を調整
   "performance": { "memory_limit_mb": 4096 }
   ```

### ログの確認

```bash
# 最新のログを確認
tail -f logs/pdf_splitter.log

# エラーログのみ確認
grep ERROR logs/pdf_splitter.log
```

## ライセンス

MIT License

## 作成者

ctcmori

## バージョン履歴

- **v1.0.0**: 初期リリース
  - 基本的なPDF分割機能
  - 日本語・英語OCR対応
  - 警告機能の実装
  - 包括的なテスト環境
  - 詳細なログとエラーハンドリング