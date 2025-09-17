import pytest
from types import SimpleNamespace

from src.ocr.enhanced_ocr_engine import EnhancedOCREngine
from src.ocr.ocr_engine import OCRResult


class DummyConfidenceValidator:
    def validate_confidence(self, result_dict, target_pattern=None):
        # Simulate object with is_valid and confidence_score
        conf = result_dict.get('confidence', 0) if isinstance(result_dict, dict) else 0
        return SimpleNamespace(is_valid=(conf >= 50), confidence_score=conf)


class DummyImagePreprocessor:
    def adaptive_preprocessing(self, img):
        return SimpleNamespace(processed_image=img)


class DummyDictionaryManager:
    def check_and_add_split_marker(self):
        return None


class DummyFallbackProcessor:
    def process_with_fallback(self, image, ocr_function, target_pattern=None, max_total_time=None):
        # simulate fallback producing a good result with expected API
        class FakeFallbackResult:
            def __init__(self):
                self.final_text = 'fallback text'
                self.final_confidence = 95.0
                self.success = True
                self.attempts_history = []
                self.successful_stage = SimpleNamespace(name='STAGE1')
                self.total_attempts = 1
                self.performance_metrics = {'attempts': 1}

            def get_best_attempt(self):
                return None

        return FakeFallbackResult()


class DummyBaseEngine:
    def extract_text_from_image(self, image, detailed=False, use_cache=True):
        return OCRResult(text='base text', confidence=85.0, processing_time=0.0, language='jpn')
    language = 'jpn'


def test_enhanced_engine_direct_success(monkeypatch):
    # create engine and inject mocks
    engine = make_engine(base_engine=DummyBaseEngine())

    result = engine.extract_text_from_image(image={'img': True})
    assert result.success is True
    assert 'base text' in result.text or result.text == 'base text'


def test_enhanced_engine_uses_fallback_when_needed(monkeypatch):
    engine = make_engine()
    # base engine returns low-confidence result
    class LowBase:
        def extract_text_from_image(self, image, detailed=False, use_cache=True):
            return OCRResult(text='', confidence=10.0, processing_time=0.0, language='jpn')
        language = 'jpn'

    engine.base_engine = LowBase()
    engine.confidence_validator = DummyConfidenceValidator()
    engine.image_preprocessor = DummyImagePreprocessor()
    engine.dictionary_manager = DummyDictionaryManager()
    engine.fallback_processor = DummyFallbackProcessor()

    result = engine.extract_text_from_image(image={'img': True})
    assert result.success is True
    assert result.text == 'fallback text'


def test_enhanced_engine_handles_exceptions(monkeypatch):
    engine = make_engine()
    # make base engine raise
    class BadBase:
        def extract_text_from_image(self, image, detailed=False, use_cache=True):
            raise RuntimeError('boom')
        language = 'jpn'

    engine.base_engine = BadBase()
    engine.confidence_validator = DummyConfidenceValidator()
    engine.image_preprocessor = DummyImagePreprocessor()
    engine.dictionary_manager = DummyDictionaryManager()
    engine.fallback_processor = DummyFallbackProcessor()

    result = engine.extract_text_from_image(image={'img': True})
    # ensure we get an OCRResult-like response (either error or fallback result)
    assert isinstance(result, OCRResult) or hasattr(result, 'error_message')


def make_engine(base_engine=None):
    """Helper to create an EnhancedOCREngine instance with required internals for tests."""
    engine = EnhancedOCREngine.__new__(EnhancedOCREngine)
    import threading, logging
    engine._lock = threading.RLock()
    engine.logger = logging.getLogger('tests')
    engine._config_manager = SimpleNamespace(get=lambda k, d=None: d)
    # full set of performance metrics expected by the implementation
    engine.performance_metrics = {
        'total_requests': 0,
        'enhanced_requests': 0,
        'fallback_requests': 0,
        'successful_requests': 0,
        'average_processing_time': 0.0,
        'average_confidence': 0.0,
        'accuracy_improvement': 0.0,
    }
    engine.enhanced_features_enabled = True
    engine.fallback_enabled = True
    engine._performance_lock = threading.RLock()
    # sensible defaults for components
    engine.confidence_validator = None
    engine.image_preprocessor = None
    engine.dictionary_manager = None
    engine.fallback_processor = None
    engine.base_engine = base_engine if base_engine is not None else DummyBaseEngine()
    return engine
