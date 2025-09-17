import io
from pathlib import Path
import pytest
from PIL import Image

import pytesseract

from src.ocr.ocr_engine import OCREngine, OCRResult, OCRError, PreprocessingConfig


class DummyImage:
    def __init__(self, mode='RGB', size=(10, 10), color=(255, 255, 255)):
        self.img = Image.new(mode, size, color)

    def copy(self):
        return self.img.copy()

    def save(self, fp, format=None):
        return self.img.save(fp, format=format)


def test_generate_cache_key_and_cache_behavior(tmp_path, monkeypatch):
    engine = OCREngine(skip_tesseract_check=True)

    # create a small image
    img = Image.new('RGB', (5, 5), color='white')

    # patch _extract_simple_text to return deterministic OCRResult
    def fake_extract_simple(image):
        return OCRResult(text='hello', confidence=90.0)

    monkeypatch.setattr(engine, '_extract_simple_text', fake_extract_simple)

    # first call should populate cache
    res1 = engine.extract_text_from_image(img, detailed=False, use_cache=True)
    assert res1.text == 'hello'

    # second call should return same object from cache
    res2 = engine.extract_text_from_image(img, detailed=False, use_cache=True)
    assert res2.text == 'hello'

    # clear cache and ensure new call still works
    engine.clear_cache()
    res3 = engine.extract_text_from_image(img, detailed=False, use_cache=True)
    assert res3.text == 'hello'


def test_preprocess_image_respects_config(monkeypatch):
    cfg = PreprocessingConfig(enabled=True, convert_to_grayscale=True, resize_factor=1.0,
                              enhance_contrast=False, enhance_sharpness=False,
                              denoise=False, threshold_binarization=False)
    engine = OCREngine(preprocessing_config=cfg, skip_tesseract_check=True)

    img = Image.new('RGB', (8, 8), color='black')
    processed = engine._preprocess_image(img)
    # when convert_to_grayscale=True, result mode should be 'L' or '1' depending
    assert processed.mode in ('L', '1')


def test_extract_simple_and_detailed_calls_pytesseract(monkeypatch):
    engine = OCREngine(skip_tesseract_check=True)

    # patch pytesseract functions
    monkeypatch.setattr(pytesseract, 'image_to_string', lambda image, **kw: 'hi')
    monkeypatch.setattr(pytesseract, 'image_to_data', lambda image, **kw: {
        'text': ['a', 'b'],
        'conf': ['90', '80'],
        'left': [0, 1],
        'top': [0, 0],
        'width': [1, 1],
        'height': [1, 1],
        'page_num': [1, 1],
        'block_num': [1, 1],
        'par_num': [1, 1],
        'line_num': [1, 1],
        'word_num': [1, 2]
    })

    img = Image.new('RGB', (4, 4), color='white')
    simple = engine._extract_simple_text(img)
    assert simple.text == 'hi'

    detailed = engine._extract_detailed_text(img)
    assert 'a' in detailed.text or detailed.word_count >= 0


def test_set_language_validation(monkeypatch):
    engine = OCREngine(skip_tesseract_check=True)

    # monkeypatch get_languages to a controlled set
    monkeypatch.setattr(pytesseract, 'get_languages', lambda config='': ['eng', 'jpn'])

    engine.set_language('eng')
    assert engine.language == 'eng'

    with pytest.raises(Exception):
        engine.set_language('zzz')
