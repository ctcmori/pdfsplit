"""Diagnostic runner for EnhancedOCREngine integration issues.

Prints environment info (tesseract/poppler), then for each sample in test_images
prints the result object attributes (text, confidence, success, error_message) and timing.
"""
import os
import shutil
import time
import traceback

from src.config.config_manager import ConfigManager
from src.ocr.enhanced_ocr_engine import EnhancedOCREngine


def which(cmd):
    p = shutil.which(cmd)
    return p or '<not found>'


def main():
    print('Environment:')
    print('  tesseract:', which('tesseract'))
    print('  pdftoppm:', which('pdftoppm'))
    try:
        import pytesseract

        print('  pytesseract version:', pytesseract.get_tesseract_version())
    except Exception as e:
        print('  pytesseract import error:', e)

    test_dir = os.path.join(os.path.dirname(__file__), '..', 'test_images')
    test_dir = os.path.normpath(test_dir)
    print('\nTest images dir:', test_dir)
    if not os.path.isdir(test_dir):
        print('No test_images directory found')
        return

    samples = [os.path.join(test_dir, f) for f in os.listdir(test_dir) if f.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg'))]
    print('Found samples:', samples)
    if not samples:
        print('No samples found')
        return

    cfg = ConfigManager()
    engine = EnhancedOCREngine(config_manager=cfg)

    for sample in samples:
        print('\n--- SAMPLE:', sample)
        start = time.perf_counter()
        try:
            if sample.lower().endswith('.pdf') and hasattr(engine, 'extract_text_from_pdf_page'):
                res = engine.extract_text_from_pdf_page(sample, page_number=0, detailed=True, use_cache=False)
            else:
                res = engine.extract_text_from_image(sample, detailed=True, use_cache=False)
        except Exception as e:
            print('EXCEPTION while processing sample:')
            traceback.print_exc()
            continue
        elapsed = time.perf_counter() - start
        print('Elapsed:', elapsed)
        if res is None:
            print('Result is None')
            continue
        # Print common attributes
        for attr in ('text', 'ocr_text', 'confidence', 'success', 'error_message'):
            if hasattr(res, attr):
                print(f'{attr}:', getattr(res, attr))
        # If res has other dict-like data, print small snippet
        try:
            if hasattr(res, 'detailed') and res.detailed:
                print('Detailed data present')
        except Exception:
            pass


if __name__ == '__main__':
    main()
