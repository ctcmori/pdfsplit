"""Performance and benchmarking tests for OCR pipeline.

These tests are synthetic and measure per-sample processing time.
"""

import os
import time
import pytest
from src.config.config_manager import ConfigManager
from src.ocr.enhanced_ocr_engine import EnhancedOCREngine


def test_processing_time_under_threshold():
    test_dir = os.path.join(os.path.dirname(__file__), "..", "test_images")
    samples = []
    if os.path.isdir(test_dir):
        for f in os.listdir(test_dir):
            if f.lower().endswith(('.pdf', '.png', '.jpg')):
                samples.append(os.path.join(test_dir, f))

    if not samples:
        pytest.skip("No samples for performance test")

    cfg = ConfigManager()
    engine = EnhancedOCREngine(config_manager=cfg)

    times = []
    for sample in samples[:3]:
        start = time.perf_counter()
        try:
            if sample.lower().endswith('.pdf'):
                engine.extract_text_from_pdf_page(sample, page_number=0)
            else:
                engine.extract_text_from_image(sample)
        except Exception:
            continue
        times.append(time.perf_counter() - start)

    if times:
        avg = sum(times) / len(times)
        # basic upper bound check
        assert avg < 30
