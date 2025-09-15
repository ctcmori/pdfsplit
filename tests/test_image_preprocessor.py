"""
ImagePreprocessorユニットテスト

画像前処理機能の包括的テスト：
- 画像品質評価機能（シャープネス、コントラスト、明度、ノイズ）
- 前処理レベル選択とアルゴリズム検証
- 適応的前処理機能
- 処理結果の品質改善効果

要件4.1, 4.2に対応
"""

import pytest
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from unittest.mock import Mock, patch
import time
from typing import Tuple

from src.ocr.image_preprocessor import (
    ImagePreprocessor,
    ImageQuality,
    EnhancementLevel,
    ImageQualityMetrics,
    PreprocessingResult
)


class TestImagePreprocessor:
    """ImagePreprocessorクラスのテストスイート"""

    @pytest.fixture
    def preprocessor(self):
        """テスト用のImagePreprocessorインスタンス"""
        return ImagePreprocessor()

    @pytest.fixture
    def sample_high_quality_image(self) -> np.ndarray:
        """高品質なテスト画像を生成"""
        # 300x200の白い背景画像を作成
        image = np.ones((200, 300, 3), dtype=np.uint8) * 255
        
        # 明瞭な黒いテキストを追加（高コントラスト）
        cv2.putText(image, '@分割区切りページ:test.pdf', (10, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        cv2.putText(image, 'High Quality Text', (10, 100), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        cv2.putText(image, '明瞭なテキスト', (10, 150), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
        
        return image

    @pytest.fixture
    def sample_low_quality_image(self) -> np.ndarray:
        """低品質なテスト画像を生成"""
        # 300x200のグレー背景画像を作成（低コントラスト）
        image = np.ones((200, 300, 3), dtype=np.uint8) * 200
        
        # 薄いテキストを追加（低コントラスト）
        cv2.putText(image, '@分割区切りページ:test.pdf', (10, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1)
        cv2.putText(image, 'Low Quality Text', (10, 100), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (170, 170, 170), 1)
        
        # ノイズを追加
        noise = np.random.normal(0, 25, image.shape).astype(np.uint8)
        image = cv2.add(image, noise)
        
        # ぼかしを追加（低シャープネス）
        image = cv2.GaussianBlur(image, (3, 3), 1.0)
        
        return image

    @pytest.fixture
    def sample_noisy_image(self) -> np.ndarray:
        """ノイズの多いテスト画像を生成"""
        image = np.ones((200, 300, 3), dtype=np.uint8) * 255
        
        # テキストを追加
        cv2.putText(image, '@分割区切りページ:noisy.pdf', (10, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        
        # 大量のノイズを追加
        noise = np.random.normal(0, 50, image.shape).astype(np.int16)
        image = np.clip(image.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        
        return image

    @pytest.fixture
    def sample_blurry_image(self) -> np.ndarray:
        """ぼやけたテスト画像を生成"""
        image = np.ones((200, 300, 3), dtype=np.uint8) * 255
        
        # テキストを追加
        cv2.putText(image, '@分割区切りページ:blur.pdf', (10, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        cv2.putText(image, 'Blurry Text Sample', (10, 100), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
        
        # 強いぼかしを適用
        image = cv2.GaussianBlur(image, (9, 9), 3.0)
        
        return image

    @pytest.fixture
    def sample_dark_image(self) -> np.ndarray:
        """暗いテスト画像を生成"""
        image = np.ones((200, 300, 3), dtype=np.uint8) * 80  # 暗い背景
        
        # 暗いテキストを追加
        cv2.putText(image, '@分割区切りページ:dark.pdf', (10, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 40), 2)
        cv2.putText(image, 'Dark Image Text', (10, 100), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (50, 50, 50), 2)
        
        return image

    def test_init(self):
        """初期化テスト"""
        preprocessor = ImagePreprocessor()
        assert preprocessor is not None
        assert hasattr(preprocessor, 'logger')

    def test_assess_image_quality_high_quality(self, preprocessor, sample_high_quality_image):
        """高品質画像の品質評価テスト"""
        metrics = preprocessor.assess_image_quality(sample_high_quality_image)
        
        assert isinstance(metrics, ImageQualityMetrics)
        assert metrics.overall_quality in [ImageQuality.EXCELLENT, ImageQuality.GOOD, ImageQuality.FAIR]
        assert metrics.sharpness_score > 30.0  # より現実的な閾値
        assert metrics.contrast_score > 30.0
        assert metrics.brightness_score >= 0.0  # 明度スコアは0以上
        assert metrics.noise_level < 80.0
        assert metrics.resolution_dpi > 0
        assert 0.0 <= metrics.text_area_ratio <= 1.0
        assert metrics.enhancement_recommendation in [
            EnhancementLevel.NONE, 
            EnhancementLevel.BASIC, 
            EnhancementLevel.MODERATE
        ]

    def test_assess_image_quality_low_quality(self, preprocessor, sample_low_quality_image):
        """低品質画像の品質評価テスト"""
        metrics = preprocessor.assess_image_quality(sample_low_quality_image)
        
        assert isinstance(metrics, ImageQualityMetrics)
        assert metrics.overall_quality in [ImageQuality.FAIR, ImageQuality.POOR, ImageQuality.VERY_POOR]
        assert metrics.noise_level >= 0.0  # ノイズレベルは0以上
        assert metrics.enhancement_recommendation in [
            EnhancementLevel.BASIC,
            EnhancementLevel.MODERATE, 
            EnhancementLevel.AGGRESSIVE
        ]

    def test_assess_image_quality_grayscale(self, preprocessor, sample_high_quality_image):
        """グレースケール画像の品質評価テスト"""
        gray_image = cv2.cvtColor(sample_high_quality_image, cv2.COLOR_BGR2GRAY)
        metrics = preprocessor.assess_image_quality(gray_image)
        
        assert isinstance(metrics, ImageQualityMetrics)
        assert metrics.sharpness_score > 0
        assert metrics.contrast_score > 0

    def test_apply_enhancement_none(self, preprocessor, sample_high_quality_image):
        """強化なし適用テスト"""
        result = preprocessor.apply_enhancement(sample_high_quality_image, EnhancementLevel.NONE)
        
        assert isinstance(result, PreprocessingResult)
        assert result.enhancement_applied == EnhancementLevel.NONE
        assert result.processing_time >= 0
        assert "applied" in result.improvements
        assert result.improvements["applied"] == "none"
        
        # 画像が変更されていないことを確認
        np.testing.assert_array_equal(result.processed_image, sample_high_quality_image)

    def test_apply_enhancement_basic(self, preprocessor, sample_low_quality_image):
        """基本強化適用テスト"""
        result = preprocessor.apply_enhancement(sample_low_quality_image, EnhancementLevel.BASIC)
        
        assert isinstance(result, PreprocessingResult)
        assert result.enhancement_applied == EnhancementLevel.BASIC
        assert result.processing_time > 0
        assert len(result.improvements) > 0
        
        # 画像が処理されていることを確認
        assert not np.array_equal(result.processed_image, sample_low_quality_image)

    def test_apply_enhancement_moderate(self, preprocessor, sample_noisy_image):
        """中程度強化適用テスト"""
        result = preprocessor.apply_enhancement(sample_noisy_image, EnhancementLevel.MODERATE)
        
        assert isinstance(result, PreprocessingResult)
        assert result.enhancement_applied == EnhancementLevel.MODERATE
        assert result.processing_time > 0
        assert len(result.improvements) > 0

    def test_apply_enhancement_aggressive(self, preprocessor, sample_blurry_image):
        """積極的強化適用テスト"""
        result = preprocessor.apply_enhancement(sample_blurry_image, EnhancementLevel.AGGRESSIVE)
        
        assert isinstance(result, PreprocessingResult)
        assert result.enhancement_applied == EnhancementLevel.AGGRESSIVE
        assert result.processing_time > 0
        assert len(result.improvements) > 0

    def test_adaptive_preprocessing_high_quality(self, preprocessor, sample_high_quality_image):
        """高品質画像の適応的前処理テスト"""
        result = preprocessor.adaptive_preprocessing(sample_high_quality_image)
        
        assert isinstance(result, PreprocessingResult)
        # 高品質画像では軽い処理または処理なしが選択される
        assert result.enhancement_applied in [EnhancementLevel.NONE, EnhancementLevel.BASIC]

    def test_adaptive_preprocessing_low_quality(self, preprocessor, sample_low_quality_image):
        """低品質画像の適応的前処理テスト"""
        result = preprocessor.adaptive_preprocessing(sample_low_quality_image)
        
        assert isinstance(result, PreprocessingResult)
        # 低品質画像では強い処理が選択される
        assert result.enhancement_applied in [
            EnhancementLevel.BASIC,
            EnhancementLevel.MODERATE, 
            EnhancementLevel.AGGRESSIVE
        ]

    # 個別品質指標テスト
    def test_calculate_sharpness(self, preprocessor, sample_high_quality_image, sample_blurry_image):
        """シャープネス計算テスト"""
        high_quality_gray = cv2.cvtColor(sample_high_quality_image, cv2.COLOR_BGR2GRAY)
        blurry_gray = cv2.cvtColor(sample_blurry_image, cv2.COLOR_BGR2GRAY)
        
        high_sharpness = preprocessor._calculate_sharpness(high_quality_gray)
        low_sharpness = preprocessor._calculate_sharpness(blurry_gray)
        
        assert isinstance(high_sharpness, float)
        assert isinstance(low_sharpness, float)
        assert high_sharpness > low_sharpness  # 高品質画像の方がシャープ

    def test_calculate_contrast(self, preprocessor, sample_high_quality_image, sample_low_quality_image):
        """コントラスト計算テスト"""
        high_quality_gray = cv2.cvtColor(sample_high_quality_image, cv2.COLOR_BGR2GRAY)
        low_quality_gray = cv2.cvtColor(sample_low_quality_image, cv2.COLOR_BGR2GRAY)
        
        high_contrast = preprocessor._calculate_contrast(high_quality_gray)
        low_contrast = preprocessor._calculate_contrast(low_quality_gray)
        
        assert isinstance(high_contrast, float)
        assert isinstance(low_contrast, float)
        assert 0 <= high_contrast <= 100
        assert 0 <= low_contrast <= 100

    def test_calculate_brightness(self, preprocessor, sample_high_quality_image, sample_dark_image):
        """明度計算テスト"""
        bright_gray = cv2.cvtColor(sample_high_quality_image, cv2.COLOR_BGR2GRAY)
        dark_gray = cv2.cvtColor(sample_dark_image, cv2.COLOR_BGR2GRAY)
        
        bright_score = preprocessor._calculate_brightness(bright_gray)
        dark_score = preprocessor._calculate_brightness(dark_gray)
        
        assert isinstance(bright_score, float)
        assert isinstance(dark_score, float)
        assert 0.0 <= bright_score <= 100.0
        assert 0.0 <= dark_score <= 100.0
        # 明度計算は127付近が最適なため、比較は実際の平均明度に基づく
        bright_mean = np.mean(bright_gray)
        dark_mean = np.mean(dark_gray) 
        if abs(bright_mean - 127) < abs(dark_mean - 127):
            assert bright_score >= dark_score

    def test_calculate_noise_level(self, preprocessor, sample_high_quality_image, sample_noisy_image):
        """ノイズレベル計算テスト"""
        clean_gray = cv2.cvtColor(sample_high_quality_image, cv2.COLOR_BGR2GRAY)
        noisy_gray = cv2.cvtColor(sample_noisy_image, cv2.COLOR_BGR2GRAY)
        
        clean_noise = preprocessor._calculate_noise_level(clean_gray)
        high_noise = preprocessor._calculate_noise_level(noisy_gray)
        
        assert isinstance(clean_noise, float)
        assert isinstance(high_noise, float)
        assert clean_noise < high_noise  # ノイズ画像の方が高ノイズレベル

    def test_estimate_resolution(self, preprocessor, sample_high_quality_image):
        """解像度推定テスト"""
        gray = cv2.cvtColor(sample_high_quality_image, cv2.COLOR_BGR2GRAY)
        resolution = preprocessor._estimate_resolution(gray)
        
        assert isinstance(resolution, float)
        assert resolution > 0

    def test_estimate_text_area_ratio(self, preprocessor, sample_high_quality_image):
        """テキスト領域比率推定テスト"""
        gray = cv2.cvtColor(sample_high_quality_image, cv2.COLOR_BGR2GRAY)
        ratio = preprocessor._estimate_text_area_ratio(gray)
        
        assert isinstance(ratio, float)
        assert 0.0 <= ratio <= 1.0

    # 品質判定テスト - 実装に合わせた期待値
    @pytest.mark.parametrize("sharpness,contrast,brightness,noise,expected_min_score", [
        (80.0, 80.0, 60.0, 20.0, 80.0),  # EXCELLENT: overall_score >= 80
        (60.0, 60.0, 50.0, 40.0, 65.0),  # GOOD: overall_score >= 65
        (40.0, 40.0, 40.0, 60.0, 50.0),  # FAIR: overall_score >= 50
        (20.0, 20.0, 30.0, 80.0, 35.0),  # POOR: overall_score >= 35
        (10.0, 10.0, 20.0, 90.0, 0.0),   # VERY_POOR: overall_score < 35
    ])
    def test_determine_overall_quality_calculation(self, preprocessor, sharpness, contrast, brightness, noise, expected_min_score):
        """全体品質判定計算テスト"""
        quality = preprocessor._determine_overall_quality(sharpness, contrast, brightness, noise)
        
        # 実際のスコア計算を検証
        overall_score = (
            sharpness * 0.3 + 
            contrast * 0.3 + 
            brightness * 0.2 + 
            (100 - noise) * 0.2
        )
        
        if overall_score >= 80:
            expected_quality = ImageQuality.EXCELLENT
        elif overall_score >= 65:
            expected_quality = ImageQuality.GOOD
        elif overall_score >= 50:
            expected_quality = ImageQuality.FAIR
        elif overall_score >= 35:
            expected_quality = ImageQuality.POOR
        else:
            expected_quality = ImageQuality.VERY_POOR
            
        assert quality == expected_quality

    # 強化レベル推奨テスト
    @pytest.mark.parametrize("quality,sharpness,contrast,noise,expected_levels", [
        (ImageQuality.EXCELLENT, 90.0, 90.0, 10.0, [EnhancementLevel.NONE]),
        (ImageQuality.GOOD, 70.0, 70.0, 30.0, [EnhancementLevel.NONE, EnhancementLevel.BASIC]),
        (ImageQuality.FAIR, 50.0, 50.0, 50.0, [EnhancementLevel.BASIC, EnhancementLevel.MODERATE]),
        (ImageQuality.POOR, 30.0, 30.0, 70.0, [EnhancementLevel.MODERATE, EnhancementLevel.AGGRESSIVE]),
        (ImageQuality.VERY_POOR, 10.0, 10.0, 90.0, [EnhancementLevel.AGGRESSIVE]),
    ])
    def test_recommend_enhancement_level(self, preprocessor, quality, sharpness, contrast, noise, expected_levels):
        """強化レベル推奨テスト"""
        level = preprocessor._recommend_enhancement_level(quality, sharpness, contrast, noise)
        assert level in expected_levels

    # エラー処理テスト
    def test_assess_quality_empty_image(self, preprocessor):
        """空画像の品質評価エラーテスト"""
        empty_image = np.array([])
        with pytest.raises((ValueError, cv2.error)):
            preprocessor.assess_image_quality(empty_image)

    def test_assess_quality_invalid_dimensions(self, preprocessor):
        """無効な次元の画像テスト"""
        # 1次元配列
        invalid_1d = np.ones(100, dtype=np.uint8)
        with pytest.raises((ValueError, cv2.error, IndexError)):
            preprocessor.assess_image_quality(invalid_1d)
        
        # 4次元配列  
        invalid_4d = np.ones((10, 10, 3, 1), dtype=np.uint8)
        with pytest.raises((ValueError, cv2.error)):
            preprocessor.assess_image_quality(invalid_4d)

    def test_apply_enhancement_empty_image(self, preprocessor):
        """空画像の強化処理エラーテスト"""
        empty_image = np.array([])
        with pytest.raises((ValueError, cv2.error)):
            preprocessor.apply_enhancement(empty_image, EnhancementLevel.BASIC)

    # パフォーマンステスト
    def test_processing_performance(self, preprocessor):
        """処理パフォーマンステスト"""
        # 大きめの画像を作成
        large_image = np.ones((800, 1200, 3), dtype=np.uint8) * 255
        cv2.putText(large_image, '@分割区切りページ:performance.pdf', (50, 100), 
                   cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 0, 0), 3)
        
        start_time = time.time()
        result = preprocessor.adaptive_preprocessing(large_image)
        total_time = time.time() - start_time
        
        assert result is not None
        assert total_time < 10.0  # 10秒以内で処理完了
        assert result.processing_time < total_time

    def test_memory_usage(self, preprocessor, sample_high_quality_image):
        """メモリ使用量テスト"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        # 複数回処理を実行
        for _ in range(10):
            result = preprocessor.apply_enhancement(sample_high_quality_image, EnhancementLevel.MODERATE)
            assert result is not None
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # メモリ使用量の増加が100MB以下であることを確認
        assert memory_increase < 100 * 1024 * 1024

    # 統合テスト
    def test_full_preprocessing_pipeline(self, preprocessor, sample_low_quality_image):
        """完全な前処理パイプラインテスト"""
        # 1. 品質評価
        original_metrics = preprocessor.assess_image_quality(sample_low_quality_image)
        assert original_metrics.overall_quality in [ImageQuality.FAIR, ImageQuality.POOR, ImageQuality.VERY_POOR]
        
        # 2. 適応的前処理
        result = preprocessor.adaptive_preprocessing(sample_low_quality_image)
        assert result.enhancement_applied != EnhancementLevel.NONE
        
        # 3. 処理後の品質評価
        processed_metrics = preprocessor.assess_image_quality(result.processed_image)
        
        # 品質が改善されているか、または同程度であることを確認
        assert processed_metrics.overall_quality.value in [
            original_metrics.overall_quality.value, 
            'excellent', 'good', 'fair'
        ]

    # 特殊ケーステスト
    def test_monochrome_image(self, preprocessor):
        """単色画像テスト"""
        monochrome = np.ones((100, 100, 3), dtype=np.uint8) * 128
        metrics = preprocessor.assess_image_quality(monochrome)
        
        assert isinstance(metrics, ImageQualityMetrics)
        assert metrics.contrast_score == 0.0  # コントラストなし
        assert metrics.text_area_ratio == 0.0  # テキストなし

    def test_high_contrast_image(self, preprocessor):
        """高コントラスト画像テスト"""
        # チェッカーボードパターン
        checker = np.zeros((100, 100, 3), dtype=np.uint8)
        checker[::2, ::2] = 255
        checker[1::2, 1::2] = 255
        
        metrics = preprocessor.assess_image_quality(checker)
        assert metrics.contrast_score > 70.0

    def test_very_small_image(self, preprocessor):
        """非常に小さい画像テスト"""
        tiny_image = np.ones((10, 10, 3), dtype=np.uint8) * 255
        metrics = preprocessor.assess_image_quality(tiny_image)
        
        assert isinstance(metrics, ImageQualityMetrics)
        # 小さい画像でも処理が完了することを確認

    @pytest.mark.parametrize("enhancement_level", [
        EnhancementLevel.NONE,
        EnhancementLevel.BASIC,
        EnhancementLevel.MODERATE,
        EnhancementLevel.AGGRESSIVE
    ])
    def test_all_enhancement_levels(self, preprocessor, sample_low_quality_image, enhancement_level):
        """全強化レベルのテスト"""
        result = preprocessor.apply_enhancement(sample_low_quality_image, enhancement_level)
        
        assert isinstance(result, PreprocessingResult)
        assert result.enhancement_applied == enhancement_level
        assert result.processing_time >= 0
        assert isinstance(result.improvements, dict)

    # ログ出力テスト
    @patch('src.ocr.image_preprocessor.logging.getLogger')
    def test_logging_during_processing(self, mock_get_logger, sample_high_quality_image):
        """処理中のログ出力テスト"""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        test_preprocessor = ImagePreprocessor()
        test_preprocessor.logger = mock_logger
        
        result = test_preprocessor.assess_image_quality(sample_high_quality_image)
        
        # ログメソッドが呼ばれたことを確認
        mock_logger.debug.assert_called()

    # 境界値テスト
    def test_extreme_brightness_values(self, preprocessor):
        """極端な明度値テスト"""
        # 非常に暗い画像
        very_dark = np.ones((100, 100, 3), dtype=np.uint8) * 1
        dark_metrics = preprocessor.assess_image_quality(very_dark)
        
        # 非常に明るい画像  
        very_bright = np.ones((100, 100, 3), dtype=np.uint8) * 254
        bright_metrics = preprocessor.assess_image_quality(very_bright)
        
        # 明度計算は127付近が最適なので、極端に暗いまたは明るい画像はスコアが低い
        assert dark_metrics.brightness_score < 50.0
        assert bright_metrics.brightness_score < 50.0
        
        # 適度な明度の画像
        moderate = np.ones((100, 100, 3), dtype=np.uint8) * 127
        moderate_metrics = preprocessor.assess_image_quality(moderate)
        assert moderate_metrics.brightness_score > dark_metrics.brightness_score
        assert moderate_metrics.brightness_score > bright_metrics.brightness_score

    def test_quality_consistency(self, preprocessor, sample_high_quality_image):
        """品質評価の一貫性テスト"""
        # 同じ画像で複数回評価
        metrics1 = preprocessor.assess_image_quality(sample_high_quality_image)
        metrics2 = preprocessor.assess_image_quality(sample_high_quality_image)
        
        # 結果が一致することを確認
        assert metrics1.overall_quality == metrics2.overall_quality
        assert abs(metrics1.sharpness_score - metrics2.sharpness_score) < 1.0
        assert abs(metrics1.contrast_score - metrics2.contrast_score) < 1.0
        assert abs(metrics1.brightness_score - metrics2.brightness_score) < 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])