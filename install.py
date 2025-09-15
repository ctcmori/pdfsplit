#!/usr/bin/env python3
"""
PDF Splitter アプリケーション インストールスクリプト

このスクリプトは以下の操作を自動化します：
- システム要件の確認
- 依存関係のインストール
- アプリケーションのセットアップ
- 設定ファイルの作成
"""

import subprocess
import sys
import platform
import shutil
from pathlib import Path
import json
import argparse

def check_python_version():
    """Python バージョンをチェック"""
    print("Python バージョンをチェック中...")
    
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print(f"エラー: Python 3.8以上が必要です（現在: {version.major}.{version.minor}.{version.micro}）")
        return False
    
    print(f"Python {version.major}.{version.minor}.{version.micro} - OK")
    return True

def check_system_dependencies():
    """システム依存関係をチェック"""
    print("システム依存関係をチェック中...")
    
    # Tesseract OCRの確認
    tesseract_cmd = "tesseract" if platform.system() != "Windows" else "tesseract.exe"
    if not shutil.which(tesseract_cmd):
        print("警告: Tesseract OCRが見つかりません")
        print("インストール方法:")
        print("  Windows: https://github.com/UB-Mannheim/tesseract/wiki からダウンロード")
        print("  macOS: brew install tesseract")
        print("  Ubuntu/Debian: sudo apt-get install tesseract-ocr tesseract-ocr-jpn")
        print("  CentOS/RHEL: sudo yum install tesseract tesseract-langpack-jpn")
        return False
    else:
        print("Tesseract OCR - OK")
    
    # Poppler の確認（pdf2image用）
    poppler_cmd = "pdftoppm" if platform.system() != "Windows" else "pdftoppm.exe"
    if not shutil.which(poppler_cmd):
        print("警告: Poppler が見つかりません")
        print("インストール方法:")
        print("  Windows: https://github.com/oschwartz10612/poppler-windows/releases からダウンロード")
        print("  macOS: brew install poppler")
        print("  Ubuntu/Debian: sudo apt-get install poppler-utils")
        print("  CentOS/RHEL: sudo yum install poppler-utils")
        return False
    else:
        print("Poppler - OK")
    
    return True

def install_python_dependencies():
    """Python 依存関係をインストール"""
    print("Python 依存関係をインストール中...")
    
    # pip のアップグレード
    if not run_command([sys.executable, "-m", "pip", "install", "--upgrade", "pip"]):
        print("警告: pip のアップグレードに失敗しました")
    
    # メインの依存関係をインストール
    requirements_file = Path("requirements.txt")
    if requirements_file.exists():
        if not run_command([sys.executable, "-m", "pip", "install", "-r", str(requirements_file)]):
            print("エラー: Python 依存関係のインストールに失敗しました")
            return False
    else:
        # 基本的な依存関係を直接インストール
        dependencies = [
            "pypdf>=3.0.0",
            "pytesseract>=0.3.10",
            "Pillow>=10.0.0",
            "pdf2image>=1.16.3"
        ]
        
        for dep in dependencies:
            if not run_command([sys.executable, "-m", "pip", "install", dep]):
                print(f"エラー: {dep} のインストールに失敗しました")
                return False
    
    print("Python 依存関係のインストール完了")
    return True

def install_development_dependencies():
    """開発用依存関係をインストール"""
    print("開発用依存関係をインストール中...")
    
    test_requirements_file = Path("requirements-test.txt")
    if test_requirements_file.exists():
        if not run_command([sys.executable, "-m", "pip", "install", "-r", str(test_requirements_file)]):
            print("警告: 開発用依存関係のインストールに失敗しました")
            return False
    else:
        # 基本的な開発用依存関係を直接インストール
        dev_dependencies = [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0"
        ]
        
        for dep in dev_dependencies:
            if not run_command([sys.executable, "-m", "pip", "install", dep]):
                print(f"警告: {dep} のインストールに失敗しました")
    
    print("開発用依存関係のインストール完了")
    return True

def setup_application():
    """アプリケーションをセットアップ"""
    print("アプリケーションをセットアップ中...")
    
    # パッケージをインストール
    if Path("setup.py").exists() or Path("pyproject.toml").exists():
        if not run_command([sys.executable, "-m", "pip", "install", "-e", "."]):
            print("警告: アプリケーションのインストールに失敗しました")
            return False
    
    print("アプリケーションセットアップ完了")
    return True

def create_config_file():
    """設定ファイルを作成"""
    print("設定ファイルを作成中...")
    
    config_template = Path("config.json.template")
    config_file = Path("config.json")
    
    if config_template.exists() and not config_file.exists():
        try:
            # テンプレートから設定ファイルを作成
            shutil.copy2(config_template, config_file)
            print(f"設定ファイル {config_file} をテンプレートから作成しました")
            
            # 基本的なパスを設定
            with open(config_file, "r", encoding="utf-8") as f:
                config_data = json.load(f)
            
            # デフォルトディレクトリを作成
            input_dir = Path("input")
            output_dir = Path("output")
            logs_dir = Path("logs")
            
            input_dir.mkdir(exist_ok=True)
            output_dir.mkdir(exist_ok=True)
            logs_dir.mkdir(exist_ok=True)
            
            # 設定を更新
            config_data["folders"]["input_directory"] = str(input_dir.absolute())
            config_data["folders"]["output_directory"] = str(output_dir.absolute())
            
            if "logging" in config_data and "log_file" in config_data["logging"]:
                config_data["logging"]["log_file"] = str(logs_dir / "app.log")
            
            # 設定ファイルを保存
            with open(config_file, "w", encoding="utf-8") as f:
                json.dump(config_data, f, ensure_ascii=False, indent=2)
            
            print("設定ファイルにデフォルトパスを設定しました")
            
        except Exception as e:
            print(f"設定ファイルの作成に失敗しました: {e}")
            return False
    elif config_file.exists():
        print("設定ファイルは既に存在します")
    else:
        print("設定ファイルテンプレートが見つかりません")
        return False
    
    return True

def run_command(command, check=True):
    """コマンドを実行"""
    try:
        result = subprocess.run(command, check=check, capture_output=True, text=True)
        return result.returncode == 0
    except subprocess.CalledProcessError:
        return False
    except FileNotFoundError:
        return False

def verify_installation():
    """インストールを確認"""
    print("インストールを確認中...")
    
    # アプリケーションの実行テスト
    try:
        # メインモジュールのインポートテスト
        sys.path.insert(0, str(Path.cwd()))
        from src.service.pdf_splitter_service import PDFSplitterService
        
        # サービスの初期化テスト
        service = PDFSplitterService()
        stats = service.get_processing_statistics()
        
        if stats:
            print("アプリケーションの動作確認 - OK")
            return True
        else:
            print("エラー: アプリケーションの初期化に失敗しました")
            return False
            
    except ImportError as e:
        print(f"エラー: モジュールのインポートに失敗しました: {e}")
        return False
    except Exception as e:
        print(f"エラー: アプリケーションの確認に失敗しました: {e}")
        return False

def print_installation_summary():
    """インストール完了メッセージを表示"""
    print("\n" + "=" * 60)
    print("PDF Splitter アプリケーション インストール完了!")
    print("=" * 60)
    print("\n使用方法:")
    print("1. 設定ファイル config.json を編集して、入力・出力ディレクトリを設定")
    print("2. 分割したいPDFファイルを input/ ディレクトリに配置")
    print("3. アプリケーションを実行:")
    print("   python main.py")
    print("   または")
    print("   pdf-splitter")
    print("\nその他のオプション:")
    print("- テスト実行: python -m pytest tests/")
    print("- ヘルプ表示: python main.py --help")
    print("- 設定テンプレート: config.json.template")
    print("\n詳細なドキュメント:")
    print("- README.md")
    print("- docs/setup.md")
    print("=" * 60)

def main():
    """メイン実行関数"""
    parser = argparse.ArgumentParser(description="PDF Splitter インストールスクリプト")
    parser.add_argument("--skip-system-check", action="store_true", help="システム依存関係チェックをスキップ")
    parser.add_argument("--dev", action="store_true", help="開発用依存関係もインストール")
    parser.add_argument("--no-config", action="store_true", help="設定ファイル作成をスキップ")
    
    args = parser.parse_args()
    
    print("PDF Splitter アプリケーション インストールスクリプト")
    print("=" * 60)
    
    try:
        # 1. Python バージョンチェック
        if not check_python_version():
            sys.exit(1)
        
        # 2. システム依存関係チェック（オプション）
        if not args.skip_system_check:
            if not check_system_dependencies():
                response = input("システム依存関係が不完全ですが、続行しますか？ (y/N): ")
                if response.lower() != 'y':
                    print("インストールを中止しました")
                    sys.exit(1)
        
        # 3. Python 依存関係インストール
        if not install_python_dependencies():
            sys.exit(1)
        
        # 4. 開発用依存関係インストール（オプション）
        if args.dev:
            install_development_dependencies()
        
        # 5. アプリケーションセットアップ
        if not setup_application():
            sys.exit(1)
        
        # 6. 設定ファイル作成（オプション）
        if not args.no_config:
            if not create_config_file():
                print("設定ファイルの作成に失敗しましたが、手動で作成できます")
        
        # 7. インストール確認
        if not verify_installation():
            print("警告: インストール確認に失敗しました")
            print("手動でアプリケーションの動作を確認してください")
        
        # 8. 完了メッセージ
        print_installation_summary()
        
    except KeyboardInterrupt:
        print("\nインストールが中断されました")
        sys.exit(1)
    except Exception as e:
        print(f"\nインストール中にエラーが発生しました: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
