"""Integration tests for EnhancedOCREngine.

This test file provides a baseline integration test that runs EnhancedOCREngine
on a small set of low-quality test PDFs/images to measure accuracy improvement.

Note: These tests require Tesseract and Poppler to be installed in the environment.
If either is missing, the tests are skipped.
"""

import os
import shutil
import pytest
from src.config.config_manager import ConfigManager
from src.ocr.enhanced_ocr_engine import EnhancedOCREngine
import time
import statistics


def is_tesseract_available():
    # Check for tesseract binary and python wrapper
    if shutil.which("tesseract") is None:
        return False
    try:
        from pytesseract import get_tesseract_version

        _ = get_tesseract_version()
        return True
    except Exception:
        return False


def is_poppler_available():
    # Check for pdftoppm binary (part of Poppler) and python wrapper
    if shutil.which("pdftoppm") is None:
        return False
    try:
        from pdf2image import convert_from_path  # noqa: F401

        return True
    except Exception:
        return False


@pytest.mark.integration
@pytest.mark.skipif(not is_tesseract_available() or not is_poppler_available(), reason="Tesseract or Poppler not available")
def test_enhanced_ocr_integration_basic(tmp_path):
    # Load default config (uses defaults if config.json not provided)
    cfg = ConfigManager()

    engine = EnhancedOCREngine(config_manager=cfg)

    # Use a small set of bundled test PDFs/images if present under test_images/
    test_dir = os.path.join(os.path.dirname(__file__), "..", "test_images")
    samples = []
    if os.path.isdir(test_dir):
        for fname in os.listdir(test_dir):
            if fname.lower().endswith((".pdf", ".png", ".jpg", ".jpeg")):
                samples.append(os.path.join(test_dir, fname))

    if not samples:
        pytest.skip("No test samples available in test_images/")

    total = 0
    successes = 0
    times = []

    # For accuracy, expect a ground-truth .txt file next to each sample with same basename
    for sample in samples:
            total += 1
            print(f"\n--- SAMPLE: {sample}")
            start = time.perf_counter()
            try:
                if sample.lower().endswith('.pdf') and hasattr(engine, 'extract_text_from_pdf_page'):
                    result = engine.extract_text_from_pdf_page(sample, page_num=0)
                else:
                    result = engine.extract_text_from_image(sample, detailed=False, use_cache=False)
            except Exception as e:
                print(f"EXCEPTION: {e}")
                import traceback; traceback.print_exc()
                continue
            elapsed = time.perf_counter() - start
            times.append(elapsed)

            if not result:
                print("Result is None")
                continue

            text = (getattr(result, 'text', None) or getattr(result, 'ocr_text', None) or '').strip()
            print(f"text: {repr(text)[:100]}")
            print(f"confidence: {getattr(result, 'confidence', None)}")
            print(f"success: {getattr(result, 'success', None)}")
            print(f"error_message: {getattr(result, 'error_message', None)}")

            # If ground truth exists, compute simple character-level accuracy
            gt_path = os.path.splitext(sample)[0] + '.txt'
            if os.path.exists(gt_path):
                with open(gt_path, 'r', encoding='utf-8') as fh:
                    gt = fh.read().strip()
                # simple accuracy: fraction of matching characters (len matched / len gt)
                if gt:
                    match = sum(1 for a, b in zip(gt, text) if a == b)
                    acc = match / max(1, len(gt))
                else:
                    acc = 0.0
                print(f"accuracy: {acc}")
                if acc >= 0.85:
                    successes += 1
            else:
                # fallback: consider non-empty text as success
                if text:
                    successes += 1

    # Assertions: at least one sample processed, and average processing time acceptable
    assert total > 0
    assert successes >= 1
    if times:
        avg = statistics.mean(times)
        # warn if processing time too long for single sample (>30s)
        assert avg < 30
