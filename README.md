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

## 必要な環境

### システム要件
- Python 3.8 以上
- Windows / macOS / Linux

### 必須ソフトウェア
- **Tesseract OCR**: 文字認識エンジン
  - Windows: [GitHub Releases](https://github.com/UB-Mannheim/tesseract/wiki)からインストール
  - macOS: `brew install tesseract tesseract-lang-jpn`
  - Ubuntu: `sudo apt install tesseract-ocr tesseract-ocr-jpn`

- **Poppler**: PDFからPNG変換ライブラリ（OCR処理に必要）
  - Windows: [Poppler for Windows](https://github.com/oschwartz10612/poppler-windows/releases)から最新版をダウンロード
  - macOS: `brew install poppler`
  - Ubuntu: `sudo apt install poppler-utils`

### Pythonライブラリ
```bash
pip install -r requirements.txt
```

## インストール手順

### 1. プロジェクトのダウンロード
```bash
git clone <repository-url>
cd pdfsplit
```

### 2. 仮想環境の作成（推奨）
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. 依存関係のインストール
```bash
pip install -r requirements.txt
```

### 4. Tesseract OCRのインストール
#### Windows
1. [Tesseract Windows版](https://github.com/UB-Mannheim/tesseract/wiki)をダウンロード
2. インストール時に日本語言語パックを選択
3. 環境変数PATHにTesseractのパスを追加

#### macOS
```bash
brew install tesseract tesseract-lang-jpn
```

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install tesseract-ocr tesseract-ocr-jpn
```

### 5. Poppler ライブラリのインストール
#### Windows
1. [Poppler for Windows](https://github.com/oschwartz10612/poppler-windows/releases)から最新版をダウンロード
2. 適当なディレクトリに展開（例：`C:\Dev\poppler-25.07.0`）
3. 環境変数PATHに `C:\Dev\poppler-25.07.0\Library\bin` を追加
   または、設定ファイル内で `poppler_path` を指定

#### macOS
```bash
brew install poppler
```

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install poppler-utils
```

### 6. 設定ファイルの作成
```bash
cp config.json.template config.json
```

設定ファイルを環境に合わせて編集してください。

## 使用方法

### 基本的な使用手順

1. **入力フォルダの準備**
   ```bash
   mkdir input output
   ```

2. **PDFファイルの配置**
   - 分割したいPDFファイルを `input` フォルダに配置
   - PDFファイル内に分割マーカーを配置

3. **分割マーカーの設定**
   PDFファイル内の分割したい箇所に以下の形式でマーカーを配置：
   ```
   @分割区切りページ:出力ファイル名
   ```

4. **アプリケーションの実行**
   ```bash
   python main.py
   ```

### コマンドラインオプション

```bash
# 基本実行
python main.py

# 詳細ログ出力
python main.py -v

# プレビューモード（実際の分割は行わない）
python main.py --dry-run

# カスタム設定ファイルを使用
python main.py -c custom-config.json

# ヘルプ表示
python main.py -h

# バージョン表示
python main.py --version
```

## 設定ファイル

`config.json` ファイルで詳細な設定が可能です：

```json
{
  "folders": {
    "input_directory": "./input",
    "output_directory": "./output"
  },
  "processing": {
    "split_marker_pattern": "@分割区切りページ:(.+)",
    "enable_ocr": true,
    "ocr_languages": ["jpn", "eng"]
  },
  "ocr_engine": {
    "tesseract_path": "tesseract",
    "poppler_path": "C:\\Dev\\poppler-25.07.0\\Library\\bin"
  },
  "logging": {
    "level": "INFO",
    "console_output": true,
    "file_output": true
  }
}
```

詳細な設定項目については `config.json.template` を参照してください。

## 分割マーカーの例

### 基本的な例
```
@分割区切りページ:契約書_田中太郎
@分割区切りページ:請求書_2024年9月
@分割区切りページ:報告書_第1四半期
```

### スキャン文書での注意点
- マーカーテキストは読みやすいフォントで記載
- 十分なサイズ（12pt以上推奨）
- 背景とのコントラストを確保
- ページの余白部分に配置

## トラブルシューティング

### よくある問題と解決方法

#### 1. Tesseractが見つからないエラー
```
エラー: Tesseract OCRエンジンが見つかりません
```

**解決方法:**
- Tesseractが正しくインストールされているか確認
- 環境変数PATHにTesseractのパスが追加されているか確認
- コマンドラインで `tesseract --version` が実行できるか確認

#### 2. 日本語OCRが機能しない
```
警告: 日本語テキストが認識されません
```

**解決方法:**
- 日本語言語パック（tesseract-ocr-jpn）がインストールされているか確認
- `tesseract --list-langs` で `jpn` が表示されるか確認

#### 3. 分割マーカーが検出されない
```
警告: 分割マーカーが見つかりませんでした
```

**解決方法:**
- マーカーの記載形式が正しいか確認（`@分割区切りページ:`）
- スキャン品質が十分か確認
- OCRが有効になっているか確認（`enable_ocr: true`）
- `-v` オプションで詳細ログを確認

#### 4. メモリ不足エラー
```
エラー: メモリ不足です
```

**解決方法:**
- 大きなPDFファイルを小さく分割
- `max_file_size_mb` の設定値を下げる
- `cache_enabled` を false に設定

#### 5. ファイル名の文字化け
```
警告: ファイル名に無効な文字が含まれています
```

**解決方法:**
- `filename_sanitization: true` を設定
- マーカー内のファイル名に使用不可文字（`<>:"/\|?*`）を避ける

### ログファイルの確認

詳細な情報は `logs` フォルダのログファイルを確認してください：
```bash
# 最新のログファイルを表示
tail -f logs/pdf_splitter_*.log
```

### デバッグモード

問題が解決しない場合は、デバッグモードで実行してください：
```bash
python main.py -v --dry-run
```

## プロジェクト構造
```
pdfsplit/
├── src/
│   ├── config/          # 設定管理
│   ├── file/            # ファイル操作
│   ├── logging/         # ログ管理
│   ├── ocr/             # OCR処理
│   ├── pdf/             # PDF処理
│   └── service/         # メインサービス
├── tests/               # テストファイル
├── docs/                # ドキュメント
├── input/               # 入力フォルダ
├── output/              # 出力フォルダ
├── logs/                # ログファイル
├── config.json          # 設定ファイル
├── main.py              # メインエントリポイント
└── requirements.txt     # 依存関係
```

## 開発・貢献

### 開発環境のセットアップ
```bash
# 開発用依存関係のインストール
pip install -e .[dev]

# テストの実行
python -m pytest tests/

# コード品質チェック
python -m flake8 src/
python -m black src/
```

## ライセンス

このプロジェクトはMITライセンスの下で公開されています。

## サポート

問題が発生した場合は、以下の情報を含めてIssueを作成してください：
- 使用OS
- Pythonバージョン
- エラーメッセージ
- 実行したコマンド
- ログファイルの内容（該当部分）

## 更新履歴

### v1.0.0 (2024-09-11)
- 初回リリース
- PDF自動分割機能
- OCR対応
- 日本語サポート
- バッチ処理機能

```bash
# コードフォーマット
black src/

# 構文チェック
flake8 src/

# 型チェック
mypy src/
```

## ライセンス

このプロジェクトは [ライセンス名] ライセンスの下で公開されています。

## サポート

問題や質問がある場合は、以下の方法でお問い合わせください：
- Issues: [GitHubのIssuesページ]
- Email: [サポートメールアドレス]

---

© 2025 PDF分割アプリケーション開発チーム
