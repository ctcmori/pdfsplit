#!/usr/bin/env python3

import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))

from src.ocr.ocr_engine import OCREngine

def test_ocr_mock():
    temp_dir = Path(tempfile.mkdtemp())
    image_path = temp_dir / 'test.png'
    image_path.write_text('dummy')
    
    with patch('pytesseract.get_tesseract_version') as mv, \
         patch('pytesseract.image_to_string') as mis:
        
        mv.return_value = 'tesseract 5.0.0'
        mis.return_value = 'test text'
        
        ocr = OCREngine()
        result = ocr.extract_text_from_image(image_path)
        
        print(f'Text: "{result.text}"')
        print(f'Type: {type(result)}')
        print(f'Mock called: {mis.called}')
        print(f'Mock call args: {mis.call_args}')

if __name__ == '__main__':
    test_ocr_mock()
