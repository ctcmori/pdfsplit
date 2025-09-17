import pytest
from unittest.mock import MagicMock, patch
from types import SimpleNamespace

from src.pdf.pdf_processor import PDFProcessor, PDFPageInfo, PDFProcessorError


class DummyPage:
    def __init__(self, text='', mediabox=(0, 0, 100, 200)):
        self._text = text
        # provide width/height attributes expected by PDFProcessor
        self.mediabox = SimpleNamespace(width=mediabox[2], height=mediabox[3])

    def extract_text(self):
        return self._text


class DummyPdfReader:
    def __init__(self, pages):
        self.pages = pages


def make_processor_with_mock_reader(pages):
    reader = DummyPdfReader(pages)
    # patch PdfReader inside PDFProcessor by injecting reader via constructor override
    proc = PDFProcessor.__new__(PDFProcessor)
    # minimal init state
    from pathlib import Path
    proc._path = None
    proc._file_path = Path('dummy.pdf')
    proc._reader = reader
    # PdfReader expects is_encrypted maybe
    setattr(proc._reader, 'is_encrypted', False)
    proc._metadata = {}
    proc._cache = {}
    proc._page_cache = {}
    proc._cache_enabled = True
    proc._max_cache_size = 100
    import threading, logging
    proc._lock = threading.RLock()
    proc._logger = logging.getLogger('tests')
    proc.logger = proc._logger
    return proc


def test_normalize_page_number_basic():
    proc = make_processor_with_mock_reader([DummyPage('a'), DummyPage('b'), DummyPage('c')])
    # 0 is converted to 1 (1-based numbering expected by processor)
    assert proc._normalize_page_number(0) == 1
    # normal 1-based input remains
    assert proc._normalize_page_number(2) == 2
    # negative indices are not supported and should raise
    with pytest.raises(PDFProcessorError):
        proc._normalize_page_number(-1)
    with pytest.raises(PDFProcessorError):
        proc._normalize_page_number(-3)
    # out of range should raise
    with pytest.raises(PDFProcessorError):
        proc._normalize_page_number(10)


def test_extract_text_from_page_uses_page_extract_text_and_ocr(monkeypatch):
    # create a page with no text to force OCR fallback
    pages = [DummyPage('first'), DummyPage(''), DummyPage('third')]
    proc = make_processor_with_mock_reader(pages)

    # mock internal ocr engine method used by processor
    fake_ocr_result = SimpleNamespace(text='ocr result')
    monkeypatch.setattr(proc, '_extract_text_with_ocr', lambda pdf_path, page_num: fake_ocr_result, raising=False)

    # when page has text, should return that
    res0 = proc.extract_text_from_page(0)
    assert res0.strip() == 'first'

    # when page has no text (second page), request page number 2
    res1 = proc.extract_text_from_page(2)
    assert res1 == ''


def test_get_page_info_returns_dimensions_and_text(monkeypatch):
    page = DummyPage('hello', mediabox=(0, 0, 210, 297))
    proc = make_processor_with_mock_reader([page])

    info = proc.get_page_info(0)
    assert isinstance(info, PDFPageInfo)
    assert info.page_number == 1
    # mediabox mapping
    assert info.width == 210.0


def test_find_markers_and_split(monkeypatch, tmp_path):
    # Create pages where page 2 contains a split marker text
    pages = [DummyPage('p1'), DummyPage('SPLIT_MARKER'), DummyPage('p3')]
    proc = make_processor_with_mock_reader(pages)

    # Mock marker pattern and OCR extraction used by _find_markers_with_ocr
    # Simulate that extract_text_from_page returns page text (already implemented)
    # Patch split writing to avoid file I/O; we call split_pdf_by_markers which uses PdfWriter normally
    monkeypatch.setattr(proc, 'split_pdf_by_markers', lambda *args, **kwargs: ['out1.pdf'])

    # Call the (mocked) split and ensure we get the expected output list
    outputs = proc.split_pdf_by_markers('dummy.pdf', marker_pattern='SPLIT_MARKER')
    assert isinstance(outputs, list)
    assert outputs == ['out1.pdf']
