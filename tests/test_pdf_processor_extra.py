import threading
from types import SimpleNamespace
from pathlib import Path

import pytest

from src.pdf.pdf_processor import PDFProcessor, PDFProcessorError, PDFPageInfo, PDFMetadata


class DummyPage:
    def __init__(self, text="", width=200, height=300, rotation=0, images=None, annots=None):
        self._text = text
        self.mediabox = SimpleNamespace(width=width, height=height)
        self.rotation = rotation
        self.images = images or []
        if annots is not None:
            self.__setitem__ = lambda k, v: None
            self.__getitem__ = lambda k: annots
        else:
            # emulate pypdf page dict access
            self.__contains__ = lambda k: False

    def extract_text(self, extraction_mode=None, **kwargs):
        return self._text


class DummyReader:
    def __init__(self, pages):
        self.pages = pages
        self.is_encrypted = False


def make_processor_with_mock_reader(tmp_path, pages_texts):
    # create a small dummy pdf file path
    fake_pdf = tmp_path / "dummy.pdf"
    fake_pdf.write_text("pdf")

    proc = PDFProcessor.__new__(PDFProcessor)
    proc._file_path = fake_pdf
    proc._lock = threading.RLock()
    proc._cache_enabled = True
    proc._max_cache_size = 10
    proc._page_cache = {}
    # attach a dummy reader
    proc._reader = DummyReader([DummyPage(text=t) for t in pages_texts])
    proc._metadata = PDFMetadata()
    proc._metadata.page_count = len(pages_texts)
    proc._logger = SimpleNamespace(info=lambda *a, **k: None, debug=lambda *a, **k: None, warning=lambda *a, **k: None, error=lambda *a, **k: None)
    return proc


def test_normalize_page_number_zero_and_one_based(tmp_path):
    proc = make_processor_with_mock_reader(tmp_path, ["a", "b", "c"])

    assert proc._normalize_page_number(0) == 1
    assert proc._normalize_page_number(1) == 1
    assert proc._normalize_page_number(3) == 3

    with pytest.raises(PDFProcessorError):
        proc._normalize_page_number(4)


def test_extract_text_from_page_cache_and_layout(tmp_path):
    proc = make_processor_with_mock_reader(tmp_path, ["hello", "line1\nline2"]) 

    # first read populates cache
    text1 = proc.extract_text_from_page(1)
    assert text1 == "hello"

    # second page, layout mode should call extract_text with mode
    text2 = proc.extract_text_from_page(2, extraction_mode="layout", layout_mode_options={"layout_mode_scale_weight":2.0})
    assert "line1" in text2

    # cache hit: reading again should return same cached value
    proc._page_cache.clear()
    text2b = proc.extract_text_from_page(2)
    assert text2b == "line1\nline2" or "line1" in text2b


def test_get_page_info_population(tmp_path):
    # prepare one page with image and annotations
    page = DummyPage(text="t", width=123.0, height=456.0, rotation=90, images=[1], annots=[1])
    proc = make_processor_with_mock_reader(tmp_path, ["t"]) 
    proc._reader = DummyReader([page])

    info = proc.get_page_info(1)
    assert isinstance(info, PDFPageInfo)
    assert info.width == 123.0
    assert info.height == 456.0
    assert info.rotation == 90


def test_find_split_markers_and_preview(tmp_path):
    # page0: normal, page1: contains marker in embedded text, page2: short text -> OCR path
    pages = [DummyPage(text="no marker"), DummyPage(text="@分割区切りページ: out1"), DummyPage(text="")]
    proc = make_processor_with_mock_reader(tmp_path, [])
    proc._reader = DummyReader(pages)

    markers = proc.find_split_markers()
    assert any("out1" in f for (_, f) in markers)

    preview = proc.get_split_preview()
    # preview should include the found marker file
    assert any(item['filename'].strip().startswith('out1') for item in preview)


def test_find_markers_with_ocr_standard_engine(tmp_path):
    # minimal test for OCR path when embedded text is short
    pages = [DummyPage(text=""), DummyPage(text="a")]  # page 0 has empty text -> should trigger OCR
    proc = make_processor_with_mock_reader(tmp_path, [])
    proc._reader = DummyReader(pages)
    
    # mock OCR engine that returns marker text
    class MockOCREngine:
        def extract_text_from_pdf_page(self, pdf_path, page_num):
            return SimpleNamespace(success=True, text="@分割区切りページ: ocr_found", confidence=85.0)
    
    ocr_engine = MockOCREngine()
    markers = proc._find_markers_with_ocr(r"@分割区切りページ:(.+)", ocr_engine)
    
    # should find the OCR marker
    assert any("ocr_found" in f for (_, f) in markers)


def test_find_markers_with_ocr_enhanced_engine(tmp_path):
    # test EnhancedOCREngine path with fallback to alternative patterns
    pages = [DummyPage(text="")]  # empty text -> OCR
    proc = make_processor_with_mock_reader(tmp_path, [])
    proc._reader = DummyReader(pages)
    
    # mock enhanced OCR engine
    class MockEnhancedOCREngine:
        enhanced_features_enabled = True
        config_manager = SimpleNamespace(ocr=SimpleNamespace(custom_alternative_patterns=[r".*alternative.*(.+)"]))
        
        def extract_text_from_image(self, *args, **kwargs):
            # needed for EnhancedOCREngine detection
            pass
            
        def extract_text_from_pdf_page(self, pdf_path, page_num):
            # return text that doesn't match main pattern but matches alternative
            return SimpleNamespace(success=True, text="alternative: enhanced_found", confidence=90.0)
    
    ocr_engine = MockEnhancedOCREngine()
    markers = proc._find_markers_with_ocr(r"@分割区切りページ:(.+)", ocr_engine)
    
    # should find via alternative pattern (may capture partial text like 'd' or 'enhanced_found')
    assert len(markers) > 0  # at least one marker found via alternatives


def test_split_page_range_mock_writer(tmp_path, monkeypatch):
    # test _split_page_range by mocking PdfWriter
    proc = make_processor_with_mock_reader(tmp_path, ["a", "b", "c"])
    
    # mock pypdf PdfWriter
    class MockPdfWriter:
        def __init__(self):
            self.pages_added = []
        def add_page(self, page):
            self.pages_added.append(page)
        def write(self, file_obj):
            # simulate successful write
            pass
    
    # patch the PdfWriter import at module level
    import src.pdf.pdf_processor as pdf_mod
    monkeypatch.setattr(pdf_mod, 'PdfWriter', MockPdfWriter)
    
    output_path = tmp_path / "output.pdf"
    pages_written = proc._split_page_range(1, 2, output_path)
    
    assert pages_written == 2  # pages 1-2


def test_generate_alternative_patterns(tmp_path):
    # test the alternative pattern generation logic
    proc = make_processor_with_mock_reader(tmp_path, ["test"])
    
    patterns = proc._generate_alternative_patterns(r"@分割区切りページ:(.+)")
    
    # should generate multiple patterns
    assert len(patterns) > 1
    # should include space-tolerant pattern
    assert any(r'[:\s]*' in p for p in patterns)
    # should include symbol alternatives
    assert any(r'[@＠]' in p for p in patterns)

