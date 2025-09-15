#!/usr/bin/env python3
"""
PDF分割バッチアプリケーション - メインエントリポイント

このモジュールはPDF分割アプリケーションのメインエントリポイントです。
スキャナで取り込まれたPDFファイルを指定された区切り文字で自動分割し、
OCR機能を使用してテキストが埋め込まれていないPDFにも対応します。

作成者: PDF分割アプリケーション開発チーム
バージョン: 1.0.0
作成日: 2025-09-11
"""

import sys
import os
import argparse
from pathlib import Path
from typing import Optional

# プロジェクトルートをPythonパスに追加（相対インポートを可能にする）
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# アプリケーションコンポーネントのインポート
try:
    from src.config.config_manager import ConfigManager
    from src.logging.logger_manager import LoggerManager
    from src.service.pdf_splitter_service import PDFSplitterService
except ImportError as e:
    print(f"エラー: 必要なモジュールをインポートできませんでした: {e}")
    print("必要な依存関係がインストールされているか確認してください。")
    print("実行方法: pip install -r requirements.txt")
    sys.exit(1)


def setup_argument_parser() -> argparse.ArgumentParser:
    """
    コマンドライン引数の解析設定を行う
    
    Returns:
        argparse.ArgumentParser: 設定済みの引数パーサー
    """
    parser = argparse.ArgumentParser(
        description="PDF分割バッチアプリケーション - スキャナ文書の自動分割ツール",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  python main.py                    # デフォルト設定で実行
  python main.py -c custom.json     # カスタム設定ファイルで実行
  python main.py -v                 # 詳細ログ出力で実行
  python main.py --dry-run          # 実際の処理は行わず、処理予定を表示

設定ファイル:
  config.json ファイルで入力フォルダ、出力フォルダ、分割マーカーを設定します。
  設定ファイルが存在しない場合は、サンプルファイルを参照してください。
        """
    )
    
    # 設定ファイルパスの指定
    parser.add_argument(
        "-c", "--config",
        type=str,
        default="config.json",
        help="設定ファイルのパス (デフォルト: config.json)"
    )
    
    # 詳細ログ出力モード
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="詳細なログ出力を有効にする"
    )
    
    # ドライラン機能（実際の処理は行わない）
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="実際の処理は行わず、処理予定のファイルを表示する"
    )
    
    # バージョン情報表示
    parser.add_argument(
        "--version",
        action="version",
        version="PDF分割アプリケーション v1.0.0"
    )
    
    return parser


def validate_environment() -> bool:
    """
    実行環境の依存関係を確認する
    
    Returns:
        bool: 環境が適切に設定されている場合True
    """
    # 設定ファイルからTesseractパスを読み込み
    try:
        import json
        config_path = project_root / "config.json"
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                tesseract_path = config.get('ocr', {}).get('tesseract_path', '')
                
                # Tesseractパスが設定されている場合は設定
                if tesseract_path:
                    import pytesseract
                    pytesseract.pytesseract.tesseract_cmd = tesseract_path
    except Exception:
        pass  # 設定ファイルがない場合は継続
    
    # Tesseract OCRエンジンのインストール確認
    try:
        import pytesseract
        # Tesseractコマンドの実行可能性を確認
        pytesseract.get_tesseract_version()
    except Exception as e:
        print("エラー: Tesseract OCRエンジンが見つかりません。")
        print("Tesseractをインストールし、PATHに設定してください。")
        print(f"詳細エラー: {e}")
        return False
    
    # 必要なディレクトリの存在確認
    required_dirs = ["src", "logs"]
    for dir_name in required_dirs:
        dir_path = project_root / dir_name
        if not dir_path.exists():
            print(f"エラー: 必要なディレクトリが見つかりません: {dir_path}")
            return False
    
    return True


def main() -> int:
    """
    アプリケーションのメインエントリポイント
    
    Returns:
        int: 終了コード (0: 成功, 1: エラー)
    """
    # コマンドライン引数の解析
    parser = setup_argument_parser()
    args = parser.parse_args()
    
    # 実行環境の検証
    if not validate_environment():
        return 1
    
    # 基本ログ設定（早期初期化）
    log_level = "DEBUG" if args.verbose else "INFO"
    
    try:
        # 設定ファイルの読み込み
        config_path = Path(args.config) if args.config else None
        
        if config_path and not config_path.exists():
            print(f"エラー: 設定ファイルが見つかりません: {config_path}")
            print("config.json ファイルを作成するか、-c オプションで正しいパスを指定してください。")
            return 1
        
        # PDF分割サービスの初期化
        print("PDF分割サービスを初期化しています...")
        service = PDFSplitterService(
            config_path=config_path,
            log_level=log_level
        )
        
        # サービス開始ログ
        print("=== PDF分割アプリケーション開始 ===")
        print(f"設定ファイル: {config_path or 'デフォルト'}")
        print(f"詳細ログモード: {args.verbose}")
        print(f"ドライランモード: {args.dry_run}")
        
        # 設定情報の表示
        stats = service.get_processing_statistics()
        config_info = stats.get('config_info', {})
        print(f"入力ディレクトリ: {config_info.get('input_directory')}")
        print(f"出力ディレクトリ: {config_info.get('output_directory')}")
        print(f"分割パターン: {config_info.get('split_pattern')}")
        
        # OCR情報の表示
        ocr_info = stats.get('ocr_info', {})
        print(f"OCR利用可能: {ocr_info.get('available')}")
        
        # 処理対象ファイルの検索
        input_dir = Path(config_info.get('input_directory', '.'))
        pdf_files = list(input_dir.glob("*.pdf"))
        
        if not pdf_files:
            print("警告: 処理対象のPDFファイルが見つかりませんでした")
            return 0
        
        print(f"\n処理対象ファイル数: {len(pdf_files)}")
        for pdf_file in pdf_files:
            print(f"  - {pdf_file.name}")
        
        # ドライランモードの場合は処理予定を表示
        if args.dry_run:
            print("\n=== ドライランモード: 処理予定を表示します ===")
            
            for pdf_file in pdf_files:
                try:
                    result = service.process_pdf(
                        input_file=pdf_file,
                        preview_only=True
                    )
                    
                    if result.split_count > 0:
                        print(f"\n{pdf_file.name}:")
                        print(f"  総ページ数: {result.total_pages}")
                        print(f"  分割数: {result.split_count}")
                        print(f"  処理時間: {result.processing_time:.2f}秒")
                    else:
                        print(f"\n{pdf_file.name}: 分割マーカーが見つかりません")
                        
                except Exception as e:
                    print(f"\n{pdf_file.name}: プレビューエラー - {e}")
            
            print("\n=== ドライラン完了 ===")
            return 0
        
        # 実際の分割処理を実行
        print("\n=== PDF分割処理を開始します ===")
        
        results = service.batch_process(
            input_directory=input_dir,
            output_directory=config_info.get('output_directory')
        )
        
        # 処理結果のサマリー表示
        success_count = sum(1 for r in results if r.is_success)
        total_files = len(results)
        total_splits = sum(r.split_count for r in results)
        total_pages = sum(r.total_output_pages for r in results)
        
        print(f"\n=== 処理結果サマリー ===")
        print(f"処理ファイル数: {success_count}/{total_files}")
        print(f"総分割数: {total_splits}")
        print(f"総出力ページ数: {total_pages}")
        
        # 詳細結果の表示
        if args.verbose:
            print(f"\n=== 詳細結果 ===")
            for result in results:
                print(f"\n{result.input_file.name}:")
                print(f"  ステータス: {result.status.value}")
                print(f"  総ページ数: {result.total_pages}")
                print(f"  分割数: {result.split_count}")
                print(f"  処理時間: {result.processing_time:.2f}秒")
                
                if result.split_files:
                    print(f"  出力ファイル:")
                    for filename, page_count in result.split_files:
                        print(f"    - {filename} ({page_count}ページ)")
                
                if result.errors:
                    print(f"  エラー:")
                    for error in result.errors:
                        print(f"    - {error}")
                
                if result.warnings:
                    print(f"  警告:")
                    for warning in result.warnings:
                        print(f"    - {warning}")
        
        # エラーがあったファイルの表示
        failed_files = [r for r in results if not r.is_success]
        if failed_files:
            print(f"\n=== エラーファイル ===")
            for result in failed_files:
                print(f"{result.input_file.name}: {'; '.join(result.errors)}")
        
        if success_count == total_files:
            print("\n=== PDF分割処理が正常に完了しました ===")
            return 0
        elif success_count > 0:
            print(f"\n=== PDF分割処理が部分的に完了しました ({success_count}/{total_files}) ===")
            return 0
        else:
            print("\n=== PDF分割処理でエラーが発生しました ===")
            return 1
            
    except KeyboardInterrupt:
        # Ctrl+Cによる中断処理
        print("\n処理が中断されました")
        return 1
        
    except Exception as e:
        # 予期しないエラーの処理
        print(f"予期しないエラーが発生しました: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1
        
    finally:
        # リソースのクリーンアップ
        if 'service' in locals():
            try:
                service.close()
            except Exception as e:
                print(f"サービス終了時にエラーが発生しました: {e}")
        
        print("=== アプリケーション終了 ===")


if __name__ == "__main__":
    """
    スクリプトが直接実行された場合のエントリポイント
    
    終了コードをシステムに返す
    """
    exit_code = main()
    sys.exit(exit_code)
