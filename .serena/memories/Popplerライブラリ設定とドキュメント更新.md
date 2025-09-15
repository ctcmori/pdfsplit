# Popplerライブラリ設定とドキュメント更新

## 概要
OCR機能でPDFから画像変換を行うために必要なPopplerライブラリの設定を追加し、関連ドキュメントを更新しました。

## インストール場所
- Windows: `C:\Dev\poppler-25.07.0`
- Binパス: `C:\Dev\poppler-25.07.0\Library\bin`

## 更新されたファイル

### 1. README.md
- 必須ソフトウェアセクションにPoppler追加
- インストール手順にPopplerのセットアップ追加
- 設定ファイル例にpoppler_path追加

### 2. config.json.template
- ocrセクションにpoppler_path設定追加
- 説明とサンプルパス追加

### 3. config.json
- 実際の設定ファイルにPoppler パス設定追加
- パス: `C:\Dev\poppler-25.07.0\Library\bin`

### 4. docs/setup.md
- Popplerライブラリの設定セクション追加
- Windows, macOS, Linux向けインストール手順
- ocrセクションの設定説明更新

### 5. requirements.txt
- pdf2imageライブラリのコメント更新
- Poppler依存の明記

## OCR処理の依存関係
1. **Tesseract OCR**: テキスト認識エンジン
2. **Poppler**: PDF→PNG変換ライブラリ
3. **pdf2image**: PythonからPopplerを使用するライブラリ
4. **pytesseract**: PythonからTesseractを使用するライブラリ

## 設定方法
環境変数PATHに追加するか、config.jsonでpoppler_pathを直接指定:
```json
{
  "ocr": {
    "poppler_path": "C:\\Dev\\poppler-25.07.0\\Library\\bin"
  }
}
```

## 確認方法
```powershell
pdftoppm -h
```
ヘルプが表示されればインストール成功。