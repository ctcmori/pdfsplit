import time
import pytest
from types import SimpleNamespace
from src.ocr.fallback_processor import FallbackProcessor, FallbackStage, FallbackAttempt, FallbackResult


class DummyValidator:
    def validate_confidence(self, ocr_result):
        # ocr_result expected to have 'confidence' attribute
        return SimpleNamespace(is_valid=(ocr_result.get('confidence', 0) >= 50), confidence_score=ocr_result.get('confidence', 0))


class DummyPreprocessor:
    def adaptive_preprocessing(self, image):
        return SimpleNamespace(processed_image=image)


class DummyDictionaryManager:
    def check_and_add_split_marker(self):
        return None


def fake_ocr_success(image):
    return {'text': 'FOUND', 'confidence': 90}


def fake_ocr_fail(image):
    return {'text': '', 'confidence': 10}


def test_execute_stage_success():
    fp = FallbackProcessor(DummyValidator(), DummyPreprocessor(), DummyDictionaryManager())
    # configure minimal stage to run one attempt with small timeout
    stage = FallbackStage.INITIAL
    cfg = {'max_attempts': 1, 'timeout': 1, 'enhancements': []}
    # stub out image enhancement to avoid None image processing
    fp._apply_stage_enhancements = lambda image, stage, enhancements: {'stub': True}
    attempts = fp._execute_stage(stage, image={'stub': True}, ocr_function=lambda img: {'text': 'x', 'confidence': 80}, target_pattern=None, stage_config=cfg)
    assert isinstance(attempts, list)
    assert attempts[0].success is True


def test_process_with_fallback_finds_best():
    fp = FallbackProcessor(DummyValidator(), DummyPreprocessor(), DummyDictionaryManager())

    # monkey OCR: first stage returns low, second stage returns high
    def ocr_first(img):
        return {'text': '', 'confidence': 10}

    def ocr_second(img):
        return {'text': 'OK', 'confidence': 95}

    # configure strategy for quick run
    fp.strategy.stage_configurations = {s: {'max_attempts': 1, 'timeout': 1, 'enhancements': []} for s in FallbackStage}
    fp.strategy.min_confidence_threshold = 50
    # make _execute_stage call our functions in sequence via stage loop; to simulate, monkeypatch _execute_stage
    original_execute = fp._execute_stage

    def execute_stage(stage, image, ocr_function, target_pattern, stage_config):
        if stage == FallbackStage.INITIAL:
            return [FallbackAttempt(stage=stage, confidence=10, text_result='', processing_time=0.0, success=False, enhancement_applied=[])]
        else:
            return [FallbackAttempt(stage=stage, confidence=95, text_result='OK', processing_time=0.0, success=True, enhancement_applied=[])]

    fp._execute_stage = execute_stage

    result = fp.process_with_fallback(image=None, ocr_function=lambda img: {}, target_pattern=None, max_total_time=2)
    assert isinstance(result, FallbackResult)
    assert result.success is True
    assert result.final_confidence >= 90
