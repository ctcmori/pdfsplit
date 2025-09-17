import pytest
from types import SimpleNamespace

from src.ocr.confidence_validator import ConfidenceValidator, OCRResult, FallbackStrategy


class DummyOCRResult(OCRResult):
    def __init__(self, text, confidence=0.0, page_boxes=None):
        super().__init__(text=text, confidence=confidence)
        self.page_boxes = page_boxes or []
        self.word_count = len(text.split())
        self.char_count = len(text)
        self.processing_time = 0.1


def test_validate_confidence_success_high():
    validator = ConfidenceValidator(config_manager=SimpleNamespace())
    # high explicit confidence
    ocr = DummyOCRResult('Hello world', confidence=90.0)
    res = validator.validate_confidence(ocr)
    assert res.is_valid is True
    assert res.recommended_strategy == FallbackStrategy.NONE


def test_validate_confidence_low_with_page_boxes():
    validator = ConfidenceValidator(config_manager=SimpleNamespace())
    boxes = [{'conf': 20}, {'conf': 30}, {'conf': 40}]
    ocr = DummyOCRResult('abc def', confidence=0.0, page_boxes=boxes)
    res = validator.validate_confidence(ocr, threshold=60.0)
    assert res.is_valid is False
    # allow several plausible fallback strategies for low confidence
    assert res.recommended_strategy in (
        FallbackStrategy.IMAGE_ENHANCEMENT,
        FallbackStrategy.RESOLUTION_INCREASE,
        FallbackStrategy.DICTIONARY_MODE,
        FallbackStrategy.ALTERNATIVE_PATTERNS,
    )


def test_determine_retry_strategy():
    validator = ConfidenceValidator(config_manager=SimpleNamespace())
    ocr = DummyOCRResult('x', confidence=10.0)
    res = validator.validate_confidence(ocr, threshold=50.0)
    strategy = validator.determine_retry_strategy(res)
    assert 'should_retry' in strategy
    assert strategy['should_retry'] is True


def test_confidence_variance_and_short_text():
    validator = ConfidenceValidator(config_manager=SimpleNamespace())
    # short text without confidence should return low default
    ocr_short = DummyOCRResult('', confidence=0.0)
    res_short = validator.validate_confidence(ocr_short)
    assert res_short.confidence_score == 0.0

    # variance calculation
    boxes = [{'conf': 10}, {'conf': 30}, {'conf': 50}]
    ocr_boxes = DummyOCRResult('a b c', confidence=0.0, page_boxes=boxes)
    res_boxes = validator.validate_confidence(ocr_boxes, threshold=100.0)
    assert res_boxes.validation_details['confidence_variance'] >= 0.0


def test_short_length_estimate_and_negative_box_confidence():
    validator = ConfidenceValidator(config_manager=SimpleNamespace())
    # short text length <3 should produce 30.0 fallback
    ocr_short2 = DummyOCRResult('Hi', confidence=0.0, page_boxes=[])
    res_short2 = validator.validate_confidence(ocr_short2)
    assert res_short2.confidence_score == 30.0

    # negative box confidences should be ignored
    boxes = [{'conf': -1}, {'conf': 60}]
    ocr_neg = DummyOCRResult('word', confidence=0.0, page_boxes=boxes)
    res_neg = validator.validate_confidence(ocr_neg)
    assert any(c >= 0 for c in res_neg.word_confidences)


def test_recommend_manual_review_close_to_threshold():
    validator = ConfidenceValidator(config_manager=SimpleNamespace())
    # confidence near but below threshold should recommend MANUAL_REVIEW
    ocr = DummyOCRResult('Some text', confidence=91.0)
    res = validator.validate_confidence(ocr, threshold=100.0)
    assert res.recommended_strategy == FallbackStrategy.MANUAL_REVIEW


def test_handle_failed_ocr():
    validator = ConfidenceValidator(config_manager=SimpleNamespace())
    ocr_fail = DummyOCRResult('', confidence=0.0)
    ocr_fail.error_message = 'error'
    res = validator.validate_confidence(ocr_fail)
    assert res.is_valid is False
    assert res.recommended_strategy == FallbackStrategy.IMAGE_ENHANCEMENT
