#!/usr/bin/env python3
"""
PDF Splitter アプリケーション配布用スクリプト

このスクリプトは以下の操作を自動化します：
- パッケージのビルド
- テストの実行
- 配布ファイルの作成
- バージョン管理
"""

import subprocess
import sys
import shutil
from pathlib import Path
import json
import argparse

def run_command(command, check=True, capture_output=False):
    """コマンドを実行"""
    print(f"実行中: {' '.join(command)}")
    result = subprocess.run(command, check=check, capture_output=capture_output, text=True)
    if capture_output:
        return result.stdout.strip()
    return result.returncode == 0

def clean_build_artifacts():
    """ビルド成果物をクリーンアップ"""
    print("ビルド成果物をクリーンアップ中...")
    
    # 削除するディレクトリとファイル
    cleanup_paths = [
        "build",
        "dist", 
        "*.egg-info",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        "htmlcov",
        ".coverage"
    ]
    
    for pattern in cleanup_paths:
        if "*" in pattern:
            # glob パターンの場合
            for path in Path(".").glob(f"**/{pattern}"):
                if path.is_dir():
                    shutil.rmtree(path, ignore_errors=True)
                else:
                    path.unlink(missing_ok=True)
        else:
            # 通常のパスの場合
            path = Path(pattern)
            if path.exists():
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
    
    print("クリーンアップ完了")

def run_tests():
    """テストを実行"""
    print("テストを実行中...")
    
    # 単体テストの実行
    if not run_command([sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"]):
        print("エラー: テストが失敗しました")
        return False
    
    print("全テスト成功")
    return True

def run_linting():
    """コード品質チェックを実行"""
    print("コード品質チェックを実行中...")
    
    # flake8でのリンティング
    try:
        result = run_command([sys.executable, "-m", "flake8", "src/", "--max-line-length=88"], check=False)
        if not result:
            print("警告: flake8でいくつかの警告が見つかりました")
    except FileNotFoundError:
        print("flake8がインストールされていません。スキップします。")
    
    return True

def build_package():
    """パッケージをビルド"""
    print("パッケージをビルド中...")
    
    # wheel パッケージのビルド
    if not run_command([sys.executable, "-m", "build"]):
        print("エラー: パッケージのビルドが失敗しました")
        return False
    
    print("パッケージビルド完了")
    return True

def check_dependencies():
    """必要な依存関係をチェック"""
    print("依存関係をチェック中...")
    
    required_tools = ["build", "setuptools", "wheel"]
    missing_tools = []
    
    for tool in required_tools:
        try:
            __import__(tool)
        except ImportError:
            missing_tools.append(tool)
    
    if missing_tools:
        print(f"エラー: 以下のツールがインストールされていません: {', '.join(missing_tools)}")
        print("インストール方法: pip install " + " ".join(missing_tools))
        return False
    
    print("依存関係チェック完了")
    return True

def create_distribution():
    """配布用アーカイブを作成"""
    print("配布用アーカイブを作成中...")
    
    # バージョン情報を取得
    version = "1.0.0"  # デフォルト
    try:
        with open("src/__init__.py", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("__version__"):
                    version = line.split("=")[1].strip().strip('"').strip("'")
                    break
    except FileNotFoundError:
        pass
    
    # 配布ディレクトリを作成
    dist_dir = Path("distribution")
    dist_dir.mkdir(exist_ok=True)
    
    # 重要なファイルをコピー
    important_files = [
        "README.md",
        "LICENSE", 
        "CHANGELOG.md",
        "config.json.template",
        "requirements.txt",
        "requirements-test.txt",
        "pyproject.toml",
        "setup.py",
        "Dockerfile",
        "docker-compose.yml"
    ]
    
    for file_name in important_files:
        file_path = Path(file_name)
        if file_path.exists():
            shutil.copy2(file_path, dist_dir / file_name)
    
    # ソースコードをコピー
    if Path("src").exists():
        shutil.copytree("src", dist_dir / "src", dirs_exist_ok=True)
    
    # メインファイルをコピー
    if Path("main.py").exists():
        shutil.copy2("main.py", dist_dir / "main.py")
    
    print(f"配布アーカイブが {dist_dir} に作成されました")
    return True

def verify_package():
    """パッケージの整合性を確認"""
    print("パッケージの整合性を確認中...")
    
    # 必要なファイルの存在確認
    required_files = [
        "setup.py",
        "pyproject.toml", 
        "README.md",
        "LICENSE",
        "src/__init__.py",
        "main.py"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"エラー: 以下のファイルが見つかりません: {', '.join(missing_files)}")
        return False
    
    print("パッケージ整合性チェック完了")
    return True

def main():
    """メイン実行関数"""
    parser = argparse.ArgumentParser(description="PDF Splitter パッケージ配布スクリプト")
    parser.add_argument("--clean", action="store_true", help="ビルド成果物をクリーンアップ")
    parser.add_argument("--test", action="store_true", help="テストのみ実行")
    parser.add_argument("--build", action="store_true", help="ビルドのみ実行")
    parser.add_argument("--skip-tests", action="store_true", help="テストをスキップ")
    parser.add_argument("--skip-lint", action="store_true", help="リンティングをスキップ")
    
    args = parser.parse_args()
    
    print("PDF Splitter パッケージ配布スクリプト")
    print("=" * 50)
    
    # クリーンアップのみの場合
    if args.clean:
        clean_build_artifacts()
        return
    
    # テストのみの場合
    if args.test:
        if not run_tests():
            sys.exit(1)
        return
    
    # ビルドのみの場合
    if args.build:
        if not check_dependencies():
            sys.exit(1)
        if not verify_package():
            sys.exit(1)
        if not build_package():
            sys.exit(1)
        return
    
    # フル配布プロセス
    try:
        # 1. 依存関係チェック
        if not check_dependencies():
            sys.exit(1)
        
        # 2. パッケージ整合性確認
        if not verify_package():
            sys.exit(1)
        
        # 3. クリーンアップ
        clean_build_artifacts()
        
        # 4. リンティング（オプション）
        if not args.skip_lint:
            run_linting()
        
        # 5. テスト実行（オプション）
        if not args.skip_tests:
            if not run_tests():
                print("テストが失敗しました。--skip-testsオプションでスキップできます。")
                sys.exit(1)
        
        # 6. パッケージビルド
        if not build_package():
            sys.exit(1)
        
        # 7. 配布アーカイブ作成
        if not create_distribution():
            sys.exit(1)
        
        print("\n" + "=" * 50)
        print("配布準備が完了しました！")
        print("=" * 50)
        print("次のステップ:")
        print("1. dist/ ディレクトリの wheel ファイルを確認")
        print("2. distribution/ ディレクトリの配布アーカイブを確認")
        print("3. 必要に応じてPyPIにアップロード:")
        print("   python -m twine upload dist/*")
        print("4. Dockerイメージの作成:")
        print("   docker build -t pdf-splitter .")
        
    except KeyboardInterrupt:
        print("\n配布プロセスが中断されました")
        sys.exit(1)
    except Exception as e:
        print(f"\nエラーが発生しました: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
