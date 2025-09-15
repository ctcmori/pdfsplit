"""
pytest共通設定とフィクスチャ

このファイルには、テスト全体で使用される共通のフィクスチャと
設定が定義されています。
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch
import json

# テスト用の設定ファイル内容
TEST_CONFIG = {
    "folders": {
        "input_directory": "./test_input",
        "output_directory": "./test_output"
    },
    "processing": {
        "split_marker_pattern": "@分割区切りページ:(.+)",
        "enable_ocr": True,
        "ocr_languages": ["jpn", "eng"],
        "max_file_size_mb": 50,
        "cache_enabled": False
    },
    "ocr": {
        "tesseract_command": "tesseract",
        "confidence_threshold": 50,
        "preprocessing": {
            "enable_noise_removal": True,
            "enable_deskew": True,
            "enable_contrast_enhancement": True
        }
    },
    "logging": {
        "level": "DEBUG",
        "console_output": False,
        "file_output": True,
        "log_directory": "./test_logs",
        "max_log_files": 5,
        "max_log_size_mb": 5
    },
    "file_management": {
        "duplicate_handling": "rename",
        "filename_sanitization": True,
        "create_backup": False
    }
}


@pytest.fixture
def temp_dir():
    """一時ディレクトリを作成し、テスト後に削除する"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def test_config_file(temp_dir):
    """テスト用設定ファイルを作成する"""
    config_path = temp_dir / "test_config.json"
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(TEST_CONFIG, f, ensure_ascii=False, indent=2)
    return config_path


@pytest.fixture
def test_directories(temp_dir):
    """テスト用のディレクトリ構造を作成する"""
    input_dir = temp_dir / "input"
    output_dir = temp_dir / "output" 
    logs_dir = temp_dir / "logs"
    
    input_dir.mkdir()
    output_dir.mkdir()
    logs_dir.mkdir()
    
    return {
        'base': temp_dir,
        'input': input_dir,
        'output': output_dir,
        'logs': logs_dir
    }


@pytest.fixture
def sample_pdf_content():
    """サンプルPDFの内容を返す（テキスト形式）"""
    return [
        "ページ1の内容です。",
        "@分割区切りページ:契約書_田中太郎\nページ2の内容です。",
        "ページ3の内容です。",
        "@分割区切りページ:請求書_2024年9月\nページ4の内容です。",
        "ページ5の内容です。"
    ]


@pytest.fixture
def mock_tesseract():
    """Tesseract OCRエンジンのモック"""
    with patch('pytesseract.image_to_string') as mock_ocr:
        mock_ocr.return_value = "@分割区切りページ:テスト文書"
        with patch('pytesseract.get_tesseract_version') as mock_version:
            mock_version.return_value = "tesseract 5.0.0"
            yield mock_ocr


@pytest.fixture
def mock_pdf_reader():
    """PyPDF PdfReaderのモック"""
    mock_reader = Mock()
    mock_reader.pages = []
    
    # モックページを作成
    for i in range(5):
        mock_page = Mock()
        mock_page.extract_text.return_value = f"ページ{i+1}のテキスト"
        mock_reader.pages.append(mock_page)
    
    mock_reader.is_encrypted = False
    return mock_reader


@pytest.fixture
def mock_pdf_writer():
    """PyPDF PdfWriterのモック"""
    mock_writer = Mock()
    mock_writer.write = Mock()
    mock_writer.add_page = Mock()
    return mock_writer


@pytest.fixture
def mock_logger():
    """ログgerのモック"""
    logger = Mock()
    logger.debug = Mock()
    logger.info = Mock()
    logger.warning = Mock()
    logger.error = Mock()
    logger.critical = Mock()
    return logger


class TestFileHelper:
    """テスト用ファイル作成ヘルパークラス"""
    
    @staticmethod
    def create_test_pdf_file(file_path: Path, content: str = "テストPDF"):
        """テスト用PDFファイルを作成（実際にはテキストファイル）"""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    @staticmethod
    def create_test_image_file(file_path: Path, size: tuple = (100, 100)):
        """テスト用画像ファイルを作成"""
        try:
            from PIL import Image
            img = Image.new('RGB', size, color='white')
            img.save(file_path)
        except ImportError:
            # PILが利用できない場合はダミーファイルを作成
            with open(file_path, 'w') as f:
                f.write("dummy image file")


@pytest.fixture
def file_helper():
    """ファイル作成ヘルパーのインスタンス"""
    return TestFileHelper()


# テスト用マーカー
pytestmark = pytest.mark.unit


def pytest_configure(config):
    """pytest設定"""
    config.addinivalue_line(
        "markers", "unit: 単体テストのマーカー"
    )
    config.addinivalue_line(
        "markers", "integration: 統合テストのマーカー"
    )
    config.addinivalue_line(
        "markers", "slow: 実行時間が長いテストのマーカー"
    )


def pytest_collection_modifyitems(config, items):
    """テスト収集時の処理"""
    # slowマーカーが付いたテストを後で実行
    slow_tests = []
    other_tests = []
    
    for item in items:
        if item.get_closest_marker("slow"):
            slow_tests.append(item)
        else:
            other_tests.append(item)
    
    items[:] = other_tests + slow_tests
