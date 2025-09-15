# PDF分割アプリケーション セットアップガイド

このドキュメントでは、PDF分割アプリケーションの詳細なセットアップ手順とトラブルシューティングについて説明します。

## 目次

1. [システム要件](#システム要件)
2. [詳細インストール手順](#詳細インストール手順)
3. [Tesseract OCRの設定](#tesseract-ocrの設定)
4. [設定ファイルの詳細](#設定ファイルの詳細)
5. [初回実行とテスト](#初回実行とテスト)
6. [トラブルシューティング](#トラブルシューティング)
7. [パフォーマンス最適化](#パフォーマンス最適化)

## システム要件

### 最小要件
- **OS**: Windows 10/11, macOS 10.14+, Ubuntu 18.04+
- **Python**: 3.8以上
- **メモリ**: 4GB RAM（8GB推奨）
- **ディスク**: 500MB空き容量（ログとキャッシュ用に追加容量推奨）

### 推奨環境
- **OS**: Windows 11, macOS 12+, Ubuntu 20.04+
- **Python**: 3.10以上
- **メモリ**: 8GB RAM以上
- **ディスク**: 2GB空き容量
- **CPU**: マルチコア（OCR処理の高速化）

## 詳細インストール手順

### 1. Python環境の準備

#### Windowsの場合
```powershell
# Python 3.10のインストール（Microsoft Store版推奨）
# または python.org からダウンロード

# インストール確認
python --version
pip --version
```

#### macOSの場合
```bash
# Homebrewを使用（推奨）
brew install python@3.10

# または pyenvを使用
brew install pyenv
pyenv install 3.10.12
pyenv global 3.10.12
```

#### Linuxの場合
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3.10 python3.10-pip python3.10-venv

# CentOS/RHEL
sudo dnf install python3.10 python3.10-pip
```

### 2. プロジェクトのセットアップ

```bash
# プロジェクトディレクトリの作成
mkdir pdf-splitter
cd pdf-splitter

# プロジェクトファイルの配置（GitやZIPから）
# git clone <repository-url> .

# 仮想環境の作成
python -m venv venv

# 仮想環境の有効化
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# 依存関係のインストール
pip install --upgrade pip
pip install -r requirements.txt
```

## Tesseract OCRの設定

### Windows

#### 1. Tesseractのダウンロードとインストール
```powershell
# 公式サイトからダウンロード
# https://github.com/UB-Mannheim/tesseract/wiki

# インストール時の注意点：
# - 日本語言語パック（Japanese）を選択
# - インストール先をメモ（通常：C:\Program Files\Tesseract-OCR）
```

#### 2. 環境変数の設定
```powershell
# システム環境変数PATHにTesseractのパスを追加
# 例：C:\Program Files\Tesseract-OCR

# PowerShellで設定する場合
$env:PATH += ";C:\Program Files\Tesseract-OCR"

# 永続的に設定する場合はシステムのプロパティから設定
```

#### 3. インストール確認
```powershell
tesseract --version
tesseract --list-langs
# jpn, eng が表示されることを確認
```

### macOS

#### 1. Homebrewでのインストール
```bash
# Tesseract本体と日本語言語パックのインストール
brew install tesseract tesseract-lang-jpn

# 追加の言語パックが必要な場合
brew install tesseract-lang-eng tesseract-lang-chi-sim
```

#### 2. インストール確認
```bash
tesseract --version
tesseract --list-langs
which tesseract
```

### Linux (Ubuntu/Debian)

#### 1. パッケージのインストール
```bash
sudo apt update
sudo apt install tesseract-ocr tesseract-ocr-jpn tesseract-ocr-eng

# 開発ツールも必要な場合
sudo apt install libtesseract-dev
```

#### 2. インストール確認
```bash
tesseract --version
tesseract --list-langs
dpkg -l | grep tesseract
```

### Linux (CentOS/RHEL)

#### 1. EPELリポジトリの有効化とインストール
```bash
sudo dnf install epel-release
sudo dnf install tesseract tesseract-langpack-jpn tesseract-langpack-eng
```

## Popplerライブラリの設定

Popplerは、PDFからPNG画像への変換を行うライブラリで、OCR処理において必要不可欠です。

### Windows

#### 1. Popplerのダウンロードとインストール
```powershell
# 公式リポジトリからダウンロード
# https://github.com/oschwartz10612/poppler-windows/releases

# 最新版（poppler-24.08.0-windowsなど）をダウンロード
# 適当なディレクトリに展開（例：C:\Dev\poppler-25.07.0）
```

#### 2. 環境変数の設定
```powershell
# システム環境変数PATHにPopplerのbinディレクトリを追加
# 例：C:\Dev\poppler-25.07.0\Library\bin

# PowerShellで設定する場合
$env:PATH += ";C:\Dev\poppler-25.07.0\Library\bin"

# または、config.jsonで直接パスを指定
```

#### 3. インストール確認
```powershell
pdftoppm -h
# ヘルプが表示されることを確認
```

### macOS

#### 1. Homebrewでのインストール
```bash
# Poppler本体のインストール
brew install poppler
```

#### 2. インストール確認
```bash
pdftoppm -h
which pdftoppm
```

### Linux (Ubuntu/Debian)

#### 1. パッケージのインストール
```bash
sudo apt update
sudo apt install poppler-utils
```

#### 2. インストール確認
```bash
pdftoppm -h
dpkg -l | grep poppler
```

### Linux (CentOS/RHEL)

#### 1. パッケージのインストール
```bash
sudo dnf install poppler-utils
```

## 設定ファイルの詳細

### 1. 基本設定ファイルの作成

```bash
# テンプレートからコピー
cp config.json.template config.json
```

### 2. 設定項目の詳細説明

#### folders セクション
```json
{
  "folders": {
    "input_directory": "./input",
    "output_directory": "./output"
  }
}
```

- `input_directory`: PDFファイルを配置するフォルダ
- `output_directory`: 分割されたPDFファイルの保存先

#### processing セクション
```json
{
  "processing": {
    "split_marker_pattern": "@分割区切りページ:(.+)",
    "enable_ocr": true,
    "ocr_languages": ["jpn", "eng"],
    "max_file_size_mb": 100,
    "cache_enabled": true
  }
}
```

- `split_marker_pattern`: 分割マーカーを検索する正規表現
- `enable_ocr`: OCR機能の有効/無効
- `ocr_languages`: OCRで使用する言語リスト
- `max_file_size_mb`: 処理可能な最大ファイルサイズ
- `cache_enabled`: 処理結果のキャッシュ機能

#### ocr セクション
```json
{
  "ocr": {
    "tesseract_path": "C:\\Program Files\\Tesseract-OCR\\tesseract.exe",
    "poppler_path": "C:\\Dev\\poppler-25.07.0\\Library\\bin",
    "language": "jpn+eng",
    "timeout_seconds": 30,
    "confidence_threshold": 50,
    "preprocess_images": true
  }
}
```

設定項目の説明：
- `tesseract_path`: Tesseract実行ファイルのフルパス（空文字列の場合はPATH環境変数から検索）
- `poppler_path`: Popplerライブラリのbinディレクトリのフルパス（空文字列の場合はPATH環境変数から検索）
- `language`: OCR処理で使用する言語（jpn: 日本語, eng: 英語, jpn+eng: 両方）
- `timeout_seconds`: OCR処理のタイムアウト時間
- `confidence_threshold`: OCR結果の信頼度閾値（0-100）
- `preprocess_images`: OCR精度向上のための画像前処理を有効にするか

#### logging セクション
```json
{
  "logging": {
    "level": "INFO",
    "console_output": true,
    "file_output": true,
    "log_directory": "./logs",
    "max_log_files": 10,
    "max_log_size_mb": 10
  }
}
```

### 3. 環境別設定例

#### 開発環境用設定
```json
{
  "logging": {
    "level": "DEBUG",
    "console_output": true
  },
  "processing": {
    "cache_enabled": false
  }
}
```

#### 本番環境用設定
```json
{
  "logging": {
    "level": "INFO",
    "console_output": false,
    "file_output": true
  },
  "processing": {
    "max_file_size_mb": 200,
    "cache_enabled": true
  }
}
```

## 初回実行とテスト

### 1. 環境確認スクリプトの実行

```bash
# Python環境とライブラリの確認
python -c "import sys; print(f'Python: {sys.version}')"
python -c "import pypdf, pytesseract, PIL; print('All libraries OK')"

# Tesseractの確認
tesseract --version
tesseract --list-langs
```

### 2. テスト用PDFファイルの準備

```bash
# 入力フォルダの作成
mkdir -p input output logs

# テスト用のPDFファイルを input フォルダに配置
# ファイル内に "@分割区切りページ:テストファイル" を含むページを作成
```

### 3. 初回実行（ドライランモード）

```bash
# プレビューモードでテスト
python main.py --dry-run -v

# 期待される出力：
# - 設定ファイルの読み込み成功
# - Tesseractの動作確認
# - テストPDFファイルの検出
# - 分割マーカーの検出結果
```

### 4. 実際の処理実行

```bash
# 実際の分割処理を実行
python main.py -v

# 結果確認
ls output/
cat logs/pdf_splitter_*.log
```

## トラブルシューティング

### 1. よくあるエラーと解決方法

#### Tesseract関連のエラー

**エラー**: `TesseractNotFoundError`
```bash
# 解決方法1: Tesseractのインストール確認
which tesseract  # Linux/macOS
where tesseract  # Windows

# 解決方法2: PATHの確認と追加
echo $PATH  # Linux/macOS
echo $env:PATH  # Windows PowerShell

# 解決方法3: 設定ファイルでパスを明示
{
  "ocr": {
    "tesseract_command": "/usr/local/bin/tesseract"
  }
}
```

**エラー**: `TesseractError: language not supported`
```bash
# 解決方法: 言語パックのインストール確認
tesseract --list-langs

# Linux: 追加インストール
sudo apt install tesseract-ocr-jpn

# macOS: 追加インストール
brew install tesseract-lang-jpn
```

#### Python関連のエラー

**エラー**: `ModuleNotFoundError`
```bash
# 解決方法1: 仮想環境の確認
which python
pip list

# 解決方法2: 依存関係の再インストール
pip install --force-reinstall -r requirements.txt

# 解決方法3: 仮想環境の再作成
deactivate
rm -rf venv
python -m venv venv
source venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
```

#### ファイル権限のエラー

**エラー**: `PermissionError`
```bash
# 解決方法1: ディレクトリ権限の確認
ls -la input/ output/ logs/

# 解決方法2: 権限の修正
chmod 755 input/ output/ logs/
chmod 644 input/*.pdf

# 解決方法3: 実行ユーザーの確認
whoami
groups
```

### 2. ログファイルの分析

#### ログレベルの調整
```bash
# デバッグモードで詳細ログを出力
python main.py -v

# ログファイルの確認
tail -f logs/pdf_splitter_*.log
grep ERROR logs/pdf_splitter_*.log
```

#### 一般的なログメッセージと対処法

**警告**: `分割マーカーが見つかりませんでした`
- PDFファイル内のマーカー記載を確認
- OCRが有効になっているか確認
- スキャン品質の向上

**エラー**: `メモリ不足です`
- ファイルサイズの制限を設定
- キャッシュ機能を無効化
- システムメモリの増設

### 3. パフォーマンス問題の診断

#### 処理時間の測定
```bash
# 詳細な処理時間を記録
time python main.py -v

# プロファイリング（開発用）
python -m cProfile -o profile.stats main.py
```

#### リソース使用量の監視
```bash
# システムリソースの監視
# Linux/macOS
top -p $(pgrep -f python)
# Windows
tasklist | findstr python
```

## パフォーマンス最適化

### 1. OCR処理の最適化

#### 画像前処理の調整
```json
{
  "ocr": {
    "preprocessing": {
      "enable_noise_removal": true,
      "enable_deskew": true,
      "enable_contrast_enhancement": true
    },
    "confidence_threshold": 60
  }
}
```

#### 言語設定の最適化
```json
{
  "processing": {
    "ocr_languages": ["jpn"]  // 日本語のみに限定で高速化
  }
}
```

### 2. ファイル処理の最適化

#### キャッシュ設定
```json
{
  "processing": {
    "cache_enabled": true,
    "max_file_size_mb": 50  // 大きすぎるファイルは制限
  }
}
```

#### メモリ管理
```json
{
  "file_management": {
    "create_backup": false  // バックアップ無効でディスク使用量削減
  }
}
```

### 3. ログ設定の最適化

#### 本番環境向け設定
```json
{
  "logging": {
    "level": "WARNING",  // 必要最小限のログ
    "console_output": false,
    "file_output": true,
    "max_log_files": 5,
    "max_log_size_mb": 5
  }
}
```

## セキュリティ考慮事項

### 1. ファイル安全性

- 信頼できないPDFファイルの処理時は注意
- 出力ディレクトリの権限設定
- 機密情報を含むログの適切な管理

### 2. 実行環境の分離

```bash
# Dockerを使用した分離実行（オプション）
docker build -t pdf-splitter .
docker run -v $(pwd)/input:/app/input -v $(pwd)/output:/app/output pdf-splitter
```

## サポート情報

### 1. ログ収集手順

問題報告時は以下の情報を収集してください：

```bash
# システム情報
python --version
pip list | grep -E "(pypdf|pytesseract|Pillow)"
tesseract --version

# 設定ファイル（機密情報は削除）
cat config.json

# ログファイル（最新の部分）
tail -100 logs/pdf_splitter_*.log

# エラー再現手順
python main.py --dry-run -v 2>&1 | tee debug.log
```

### 2. よくある質問

**Q: 大きなPDFファイル（100MB以上）の処理方法は？**
A: `max_file_size_mb`を調整し、十分なメモリを確保してください。

**Q: ネットワークドライブ上のファイル処理は可能？**
A: 可能ですが、パフォーマンスが低下する可能性があります。

**Q: 複数ユーザーでの同時実行は可能？**
A: 可能ですが、出力ディレクトリを分離することを推奨します。

このセットアップガイドに従って、PDF分割アプリケーションを正常にセットアップ・運用できます。追加の質問やサポートが必要な場合は、プロジェクトのIssueページをご利用ください。
