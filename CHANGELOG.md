# Changelog

PDF Splitter アプリケーションの変更履歴

すべての注目すべき変更がこのファイルに記録されます。

フォーマットは [Keep a Changelog](https://keepachangelog.com/ja/1.0.0/) に基づいており、
このプロジェクトは [セマンティック バージョニング](https://semver.org/lang/ja/) に準拠しています。

## [Unreleased]

### 予定されている機能
- Web UI インターフェース
- バッチ処理の進行状況表示
- 設定ファイルのGUI編集機能
- 複数言語OCR対応の拡張

## [1.0.0] - 2024-09-11

### 追加
- 初回リリース
- PDF分割の基本機能
- OCR（光学文字認識）対応
- 特定マーカーによる自動分割
- 日本語および英語テキスト認識
- 設定ファイルによる柔軟な設定
- コマンドライン実行
- バッチ処理機能
- 包括的なログ出力
- エラーハンドリング
- ファイル名サニタイズ
- 重複ファイル処理

### コンポーネント
- ConfigManager: 設定管理
- LoggerManager: ログ管理
- FileManager: ファイル操作
- PDFProcessor: PDF処理
- OCREngine: OCR処理
- PDFSplitterService: メインサービス

### テスト
- 単体テスト (unittest/pytest)
- 統合テスト
- エンドツーエンドテスト
- パフォーマンステスト
- テストカバレッジ > 90%

### ドキュメント
- 包括的なREADME
- セットアップガイド
- API ドキュメント
- トラブルシューティングガイド
- 設定ファイルテンプレート

### パッケージング
- pip インストール対応
- PyPI 配布準備
- Docker コンテナ対応
- docker-compose 設定
- クロスプラットフォーム対応

### 依存関係
- Python 3.8+
- pypdf 3.0.0+
- pytesseract 0.3.10+
- Pillow 10.0.0+
- pdf2image 1.16.3+

### システム要件
- Windows 10/11
- macOS 10.15+
- Linux (Ubuntu 18.04+)
- Tesseract OCR エンジン
- Poppler ライブラリ

### セキュリティ
- ファイル名サニタイズ
- ディレクトリトラバーサル防止
- 入力検証
- 安全なファイル操作

### パフォーマンス
- メモリ効率的な処理
- 大容量PDF対応
- 並行処理サポート
- リソース管理

## [0.9.0] - 2024-09-10 (ベータ版)

### 追加
- 基本的なPDF分割機能
- 設定ファイル対応
- 基本的なOCR機能

### 修正
- 初期バグ修正
- パフォーマンス改善

## [0.8.0] - 2024-09-09 (アルファ版)

### 追加
- プロトタイプ実装
- 基本的なPDF読み込み
- 設定管理の基礎

---

## バージョニング規則

- **Major (X.0.0)**: 後方互換性のない大きな変更
- **Minor (0.X.0)**: 後方互換性のある機能追加
- **Patch (0.0.X)**: 後方互換性のあるバグ修正

## 変更タイプ

- **追加**: 新機能
- **変更**: 既存機能の変更
- **非推奨**: 近い将来削除される機能
- **削除**: 削除された機能
- **修正**: バグ修正
- **セキュリティ**: セキュリティ関連の修正

## リンク

- [Keep a Changelog](https://keepachangelog.com/ja/1.0.0/)
- [セマンティック バージョニング](https://semver.org/lang/ja/)
- [プロジェクト リポジトリ](https://github.com/yourusername/pdf-splitter)
- [Issue トラッカー](https://github.com/yourusername/pdf-splitter/issues)
