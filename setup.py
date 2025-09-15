#!/usr/bin/env python3
"""
PDF Splitter アプリケーション セットアップスクリプト

このファイルはPythonパッケージのインストールと配布を管理します。
現代的なパッケージングではpyproject.tomlが推奨されますが、
古いツールとの互換性のためにsetup.pyも提供します。
"""

from setuptools import setup, find_packages
from pathlib import Path
import sys

# Python 3.8以上を要求
if sys.version_info < (3, 8):
    print("エラー: Python 3.8以上が必要です")
    sys.exit(1)

# プロジェクトルートディレクトリ
HERE = Path(__file__).parent

# README.mdの内容を取得
def get_long_description():
    """READMEファイルから長い説明を取得"""
    readme_path = HERE / "README.md"
    if readme_path.exists():
        with open(readme_path, "r", encoding="utf-8") as f:
            return f.read()
    return "PDF分割アプリケーション - OCR対応で特定マーカーによりPDFを自動分割"

# requirements.txtから依存関係を取得
def get_requirements():
    """requirements.txtから依存関係を取得"""
    requirements_path = HERE / "requirements.txt"
    if requirements_path.exists():
        with open(requirements_path, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]
    return [
        "pypdf>=3.0.0",
        "pytesseract>=0.3.10",
        "Pillow>=10.0.0",
        "pdf2image>=1.16.3",
    ]

# テスト用依存関係
def get_test_requirements():
    """テスト用依存関係を取得"""
    test_requirements_path = HERE / "requirements-test.txt"
    if test_requirements_path.exists():
        with open(test_requirements_path, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]
    return [
        "pytest>=7.0.0",
        "pytest-cov>=4.0.0",
        "pytest-mock>=3.0.0",
        "psutil>=5.9.0",
        "coverage>=7.0.0",
    ]

# バージョン情報を取得
def get_version():
    """バージョン情報を取得"""
    version_file = HERE / "src" / "__init__.py"
    if version_file.exists():
        with open(version_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("__version__"):
                    return line.split("=")[1].strip().strip('"').strip("'")
    return "1.0.0"

# セットアップ設定
setup(
    name="pdf-splitter",
    version=get_version(),
    description="PDF分割アプリケーション - OCR対応で特定マーカーによりPDFを自動分割",
    long_description=get_long_description(),
    long_description_content_type="text/markdown",
    author="PDF Splitter Development Team",
    author_email="dev@pdfsplitter.example.com",
    maintainer="PDF Splitter Development Team",
    maintainer_email="dev@pdfsplitter.example.com",
    url="https://github.com/yourusername/pdf-splitter",
    project_urls={
        "Homepage": "https://github.com/yourusername/pdf-splitter",
        "Documentation": "https://github.com/yourusername/pdf-splitter/wiki",
        "Repository": "https://github.com/yourusername/pdf-splitter.git",
        "Bug Tracker": "https://github.com/yourusername/pdf-splitter/issues",
        "Changelog": "https://github.com/yourusername/pdf-splitter/blob/main/CHANGELOG.md",
    },
    license="MIT",
    packages=find_packages(include=["src", "src.*"]),
    package_dir={"": "."},
    include_package_data=True,
    package_data={
        "": ["*.json", "*.md", "*.txt", "*.yml", "*.yaml"],
        "src": ["*.json", "*.md", "*.txt"],
    },
    install_requires=get_requirements(),
    extras_require={
        "test": get_test_requirements(),
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "pytest-mock>=3.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
            "isort>=5.0.0",
        ],
        "performance": [
            "psutil>=5.9.0",
        ],
        "all": get_test_requirements() + [
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
            "isort>=5.0.0",
            "psutil>=5.9.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "pdf-splitter=main:main",
            "pdfsplit=main:main",
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: End Users/Desktop",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Office/Business",
        "Topic :: Multimedia :: Graphics :: Graphics Conversion",
        "Topic :: Text Processing",
        "Topic :: Utilities",
        "Natural Language :: Japanese",
        "Natural Language :: English",
        "Environment :: Console",
    ],
    keywords=[
        "pdf", "split", "ocr", "document", "processing", "japanese", 
        "automation", "scanner", "文書処理", "PDF分割", "OCR", "tesseract"
    ],
    zip_safe=False,
    platforms=["any"],
    
    # データファイルの配布設定
    data_files=[
        (".", ["README.md", "LICENSE", "config.json.template"]),
        ("docs", ["docs/setup.md"]),
    ],
    
    # 配布オプション
    options={
        "bdist_wheel": {
            "universal": False,  # Python 3専用
        },
        "egg_info": {
            "tag_build": "",
            "tag_date": False,
        },
    },
)

# インストール後のメッセージ
if __name__ == "__main__":
    print("\n" + "="*60)
    print("PDF Splitter アプリケーションのセットアップ")
    print("="*60)
    print("依存関係:")
    for req in get_requirements():
        print(f"  - {req}")
    print("\nインストール後の使用方法:")
    print("  1. 設定ファイルを作成: cp config.json.template config.json")
    print("  2. 設定ファイルを編集してパスを設定")
    print("  3. アプリケーションを実行: pdf-splitter または pdfsplit")
    print("\n詳細なセットアップガイド: docs/setup.md")
    print("="*60)
