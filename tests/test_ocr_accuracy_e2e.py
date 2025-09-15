"""End-to-end tests for OCR accuracy across the PDF processing pipeline.

These tests are lightweight skeletons that use bundled test PDFs when available.
They are skipped automatically if no samples exist.
"""

import os
import pytest
from src.config.config_manager import ConfigManager
from src.ocr.enhanced_ocr_engine import EnhancedOCREngine


@pytest.mark.e2e
def test_ocr_pipeline_end_to_end():
    test_dir = os.path.join(os.path.dirname(__file__), "..", "test_images")
    samples = []
    if os.path.isdir(test_dir):
        for f in os.listdir(test_dir):
            if f.lower().endswith('.pdf'):
                samples.append(os.path.join(test_dir, f))

    if not samples:
        pytest.skip("No PDF samples for E2E tests")

    cfg = ConfigManager()
    engine = EnhancedOCREngine(config_manager=cfg)

    processed = 0
    for pdf in samples:
        # call PDF processing entrypoint if available, otherwise use engine directly
        try:
            if hasattr(engine, 'extract_text_from_pdf_page'):
                res = engine.extract_text_from_pdf_page(pdf, page_number=0)
                if res and getattr(res, 'text', None):
                    processed += 1
        except Exception:
            continue

    assert processed > 0
