"""
画像前処理器

このモジュールは、OCR前の画像品質評価と適応的前処理を実行し、
OCR精度の向上を目的とした画像品質改善を行います。
"""

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from dataclasses import dataclass
from typing import Optional, Tuple, Dict, Any
from enum import Enum
import logging
import time


class ImageQuality(Enum):
    """画像品質レベル"""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    VERY_POOR = "very_poor"


class EnhancementLevel(Enum):
    """画像強化レベル"""
    NONE = "none"
    BASIC = "basic"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


@dataclass
class ImageQualityMetrics:
    """
    画像品質評価メトリクス
    
    Attributes:
        overall_quality (ImageQuality): 全体的な画像品質
        sharpness_score (float): シャープネススコア (0-100)
        contrast_score (float): コントラストスコア (0-100)
        brightness_score (float): 明度スコア (0-100)
        noise_level (float): ノイズレベル (0-100, 低いほど良い)
        resolution_dpi (float): 推定解像度 (DPI)
        text_area_ratio (float): テキスト領域の割合 (0-1)
        enhancement_recommendation (EnhancementLevel): 推奨強化レベル
    """
    overall_quality: ImageQuality
    sharpness_score: float
    contrast_score: float
    brightness_score: float
    noise_level: float
    resolution_dpi: float
    text_area_ratio: float
    enhancement_recommendation: EnhancementLevel


@dataclass
class PreprocessingResult:
    """
    前処理結果
    
    Attributes:
        processed_image (np.ndarray): 処理済み画像
        original_quality (ImageQualityMetrics): 元画像の品質評価
        processing_time (float): 処理時間（秒）
        enhancement_applied (EnhancementLevel): 適用された強化レベル
        improvements (Dict): 改善内容の詳細
    """
    processed_image: np.ndarray
    original_quality: ImageQualityMetrics
    processing_time: float
    enhancement_applied: EnhancementLevel
    improvements: Dict[str, Any]


class ImagePreprocessor:
    """
    画像前処理器
    
    OCR前の画像品質評価と適応的前処理を実行するクラス。
    画像の品質に応じて最適な前処理手法を選択・適用します。
    """
    
    def __init__(self):
        """ImagePreprocessorを初期化"""
        self.logger = logging.getLogger(__name__)
        self.logger.info("ImagePreprocessor initialized")
    
    def assess_image_quality(self, image: np.ndarray) -> ImageQualityMetrics:
        """
        画像品質を評価する
        
        Args:
            image (np.ndarray): 評価する画像（BGR形式）
            
        Returns:
            ImageQualityMetrics: 画像品質評価結果
        """
        self.logger.debug("Assessing image quality")
        
        # グレースケール変換
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # 各品質指標を計算
        sharpness_score = self._calculate_sharpness(gray)
        contrast_score = self._calculate_contrast(gray)
        brightness_score = self._calculate_brightness(gray)
        noise_level = self._calculate_noise_level(gray)
        resolution_dpi = self._estimate_resolution(gray)
        text_area_ratio = self._estimate_text_area_ratio(gray)
        
        # 全体的な品質判定
        overall_quality = self._determine_overall_quality(
            sharpness_score, contrast_score, brightness_score, noise_level
        )
        
        # 強化レベル推奨
        enhancement_recommendation = self._recommend_enhancement_level(
            overall_quality, sharpness_score, contrast_score, noise_level
        )
        
        return ImageQualityMetrics(
            overall_quality=overall_quality,
            sharpness_score=sharpness_score,
            contrast_score=contrast_score,
            brightness_score=brightness_score,
            noise_level=noise_level,
            resolution_dpi=resolution_dpi,
            text_area_ratio=text_area_ratio,
            enhancement_recommendation=enhancement_recommendation
        )
    
    def apply_enhancement(self, 
                         image: np.ndarray, 
                         enhancement_level: EnhancementLevel) -> PreprocessingResult:
        """
        指定されたレベルで画像強化を適用する
        
        Args:
            image (np.ndarray): 処理する画像
            enhancement_level (EnhancementLevel): 適用する強化レベル
            
        Returns:
            PreprocessingResult: 前処理結果
        """
        start_time = time.time()
        
        # 元画像の品質評価
        original_quality = self.assess_image_quality(image)
        
        # 強化レベルに応じて処理を適用
        processed_image = image.copy()
        improvements = {}
        
        if enhancement_level == EnhancementLevel.NONE:
            improvements["applied"] = "none"
        elif enhancement_level == EnhancementLevel.BASIC:
            processed_image, basic_improvements = self._apply_basic_enhancement(processed_image)
            improvements.update(basic_improvements)
        elif enhancement_level == EnhancementLevel.MODERATE:
            processed_image, moderate_improvements = self._apply_moderate_enhancement(processed_image)
            improvements.update(moderate_improvements)
        elif enhancement_level == EnhancementLevel.AGGRESSIVE:
            processed_image, aggressive_improvements = self._apply_aggressive_enhancement(processed_image)
            improvements.update(aggressive_improvements)
        
        processing_time = time.time() - start_time
        
        return PreprocessingResult(
            processed_image=processed_image,
            original_quality=original_quality,
            processing_time=processing_time,
            enhancement_applied=enhancement_level,
            improvements=improvements
        )
    
    def adaptive_preprocessing(self, image: np.ndarray) -> PreprocessingResult:
        """
        画像品質に基づいて適応的な前処理を実行する
        
        Args:
            image (np.ndarray): 処理する画像
            
        Returns:
            PreprocessingResult: 前処理結果
        """
        # 画像品質を評価
        quality_metrics = self.assess_image_quality(image)
        
        # 推奨強化レベルを使用
        enhancement_level = quality_metrics.enhancement_recommendation
        
        self.logger.info(
            f"Adaptive preprocessing: quality={quality_metrics.overall_quality.value}, "
            f"enhancement={enhancement_level.value}"
        )
        
        # 強化を適用
        return self.apply_enhancement(image, enhancement_level)
    
    def _calculate_sharpness(self, gray_image: np.ndarray) -> float:
        """
        画像のシャープネスを計算する（Laplacian分散を使用）
        
        Args:
            gray_image (np.ndarray): グレースケール画像
            
        Returns:
            float: シャープネススコア (0-100)
        """
        laplacian = cv2.Laplacian(gray_image, cv2.CV_64F)
        variance = laplacian.var()
        
        # 分散を0-100スケールに正規化
        # 経験的に、良い画像は100以上の分散を持つ
        normalized_score = min(variance / 200.0 * 100, 100)
        return float(normalized_score)
    
    def _calculate_contrast(self, gray_image: np.ndarray) -> float:
        """
        画像のコントラストを計算する（標準偏差を使用）
        
        Args:
            gray_image (np.ndarray): グレースケール画像
            
        Returns:
            float: コントラストスコア (0-100)
        """
        std_dev = np.std(gray_image)
        
        # 標準偏差を0-100スケールに正規化
        # 経験的に、良い画像は50以上の標準偏差を持つ
        normalized_score = min(std_dev / 80.0 * 100, 100)
        return float(normalized_score)
    
    def _calculate_brightness(self, gray_image: np.ndarray) -> float:
        """
        画像の明度を計算する
        
        Args:
            gray_image (np.ndarray): グレースケール画像
            
        Returns:
            float: 明度スコア (0-100)
        """
        mean_brightness = np.mean(gray_image)
        
        # 127付近が最適、そこから離れるほどスコアが低下
        optimal_brightness = 127
        deviation = abs(mean_brightness - optimal_brightness)
        score = max(0, 100 - (deviation / optimal_brightness) * 100)
        
        return float(score)
    
    def _calculate_noise_level(self, gray_image: np.ndarray) -> float:
        """
        画像のノイズレベルを計算する
        
        Args:
            gray_image (np.ndarray): グレースケール画像
            
        Returns:
            float: ノイズレベル (0-100, 低いほど良い)
        """
        # ガウシアンフィルタで平滑化
        blurred = cv2.GaussianBlur(gray_image, (5, 5), 0)
        
        # 元画像と平滑化画像の差分でノイズを推定
        noise = cv2.absdiff(gray_image, blurred)
        noise_level = np.mean(noise)
        
        # ノイズレベルを0-100スケールに正規化
        normalized_noise = min(noise_level / 20.0 * 100, 100)
        return float(normalized_noise)
    
    def _estimate_resolution(self, gray_image: np.ndarray) -> float:
        """
        画像の推定解像度を計算する
        
        Args:
            gray_image (np.ndarray): グレースケール画像
            
        Returns:
            float: 推定DPI
        """
        # 簡易的にエッジ密度から解像度を推定
        edges = cv2.Canny(gray_image, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        
        # エッジ密度から解像度を推定（経験的な値）
        estimated_dpi = 100 + edge_density * 500
        return min(estimated_dpi, 600)
    
    def _estimate_text_area_ratio(self, gray_image: np.ndarray) -> float:
        """
        テキスト領域の割合を推定する
        
        Args:
            gray_image (np.ndarray): グレースケール画像
            
        Returns:
            float: テキスト領域の割合 (0-1)
        """
        # 二値化
        _, binary = cv2.threshold(gray_image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # 連結成分分析でテキスト様領域を検出
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
            255 - binary, connectivity=8
        )
        
        text_area = 0
        total_area = gray_image.shape[0] * gray_image.shape[1]
        
        # 適切なサイズの連結成分をテキストとして判定
        for i in range(1, num_labels):  # 背景を除外
            area = stats[i, cv2.CC_STAT_AREA]
            width = stats[i, cv2.CC_STAT_WIDTH]
            height = stats[i, cv2.CC_STAT_HEIGHT]
            
            # テキストらしい連結成分の条件
            aspect_ratio = width / height if height > 0 else 0
            if (10 <= area <= total_area * 0.1 and 
                0.1 <= aspect_ratio <= 10):
                text_area += area
        
        return min(text_area / total_area, 1.0)
    
    def _determine_overall_quality(self, 
                                 sharpness: float, 
                                 contrast: float, 
                                 brightness: float, 
                                 noise: float) -> ImageQuality:
        """
        各指標から全体的な画像品質を判定する
        
        Args:
            sharpness (float): シャープネススコア
            contrast (float): コントラストスコア
            brightness (float): 明度スコア
            noise (float): ノイズレベル
            
        Returns:
            ImageQuality: 全体的な画像品質
        """
        # 加重平均で総合スコアを計算（ノイズは逆転）
        overall_score = (
            sharpness * 0.3 + 
            contrast * 0.3 + 
            brightness * 0.2 + 
            (100 - noise) * 0.2
        )
        
        if overall_score >= 80:
            return ImageQuality.EXCELLENT
        elif overall_score >= 65:
            return ImageQuality.GOOD
        elif overall_score >= 50:
            return ImageQuality.FAIR
        elif overall_score >= 35:
            return ImageQuality.POOR
        else:
            return ImageQuality.VERY_POOR
    
    def _recommend_enhancement_level(self, 
                                   quality: ImageQuality, 
                                   sharpness: float, 
                                   contrast: float, 
                                   noise: float) -> EnhancementLevel:
        """
        画像品質に基づいて適切な強化レベルを推奨する
        
        Args:
            quality (ImageQuality): 全体的な画像品質
            sharpness (float): シャープネススコア
            contrast (float): コントラストスコア
            noise (float): ノイズレベル
            
        Returns:
            EnhancementLevel: 推奨強化レベル
        """
        if quality == ImageQuality.EXCELLENT:
            return EnhancementLevel.NONE
        elif quality == ImageQuality.GOOD:
            return EnhancementLevel.BASIC
        elif quality == ImageQuality.FAIR:
            # ノイズが多い場合は控えめに
            if noise > 40:
                return EnhancementLevel.BASIC
            else:
                return EnhancementLevel.MODERATE
        else:  # POOR or VERY_POOR
            return EnhancementLevel.AGGRESSIVE
    
    def _apply_basic_enhancement(self, image: np.ndarray) -> Tuple[np.ndarray, Dict]:
        """
        基本的な画像強化を適用する
        
        Args:
            image (np.ndarray): 入力画像
            
        Returns:
            Tuple[np.ndarray, Dict]: 処理済み画像と改善内容
        """
        improvements = {"level": "basic", "operations": []}
        
        # PILに変換
        if len(image.shape) == 3:
            pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        else:
            pil_image = Image.fromarray(image)
        
        # 軽微なコントラスト強化
        enhancer = ImageEnhance.Contrast(pil_image)
        pil_image = enhancer.enhance(1.1)
        improvements["operations"].append("contrast_enhance_1.1")
        
        # 軽微なシャープ化
        enhancer = ImageEnhance.Sharpness(pil_image)
        pil_image = enhancer.enhance(1.1)
        improvements["operations"].append("sharpness_enhance_1.1")
        
        # OpenCVに戻す
        if len(image.shape) == 3:
            result = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        else:
            result = np.array(pil_image)
        
        return result, improvements
    
    def _apply_moderate_enhancement(self, image: np.ndarray) -> Tuple[np.ndarray, Dict]:
        """
        中程度の画像強化を適用する
        
        Args:
            image (np.ndarray): 入力画像
            
        Returns:
            Tuple[np.ndarray, Dict]: 処理済み画像と改善内容
        """
        improvements = {"level": "moderate", "operations": []}
        
        # 基本強化を適用
        result, basic_improvements = self._apply_basic_enhancement(image)
        improvements["operations"].extend(basic_improvements["operations"])
        
        # グレースケール変換
        if len(result.shape) == 3:
            gray = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        else:
            gray = result.copy()
        
        # CLAHE（適応的ヒストグラム均等化）
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        gray = clahe.apply(gray)
        improvements["operations"].append("clahe_equalization")
        
        # 軽微なガウシアンフィルタでノイズ除去
        gray = cv2.GaussianBlur(gray, (3, 3), 0.5)
        improvements["operations"].append("gaussian_blur_noise_reduction")
        
        # カラー画像の場合は結果をマージ
        if len(result.shape) == 3:
            result = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        else:
            result = gray
        
        return result, improvements
    
    def _apply_aggressive_enhancement(self, image: np.ndarray) -> Tuple[np.ndarray, Dict]:
        """
        積極的な画像強化を適用する
        
        Args:
            image (np.ndarray): 入力画像
            
        Returns:
            Tuple[np.ndarray, Dict]: 処理済み画像と改善内容
        """
        improvements = {"level": "aggressive", "operations": []}
        
        # 中程度強化を適用
        result, moderate_improvements = self._apply_moderate_enhancement(image)
        improvements["operations"].extend(moderate_improvements["operations"])
        
        # グレースケール変換
        if len(result.shape) == 3:
            gray = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        else:
            gray = result.copy()
        
        # モルフォロジー処理でテキストを強調
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        gray = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)
        improvements["operations"].append("morphology_text_enhancement")
        
        # バイラテラルフィルタで エッジ保持ノイズ除去
        gray = cv2.bilateralFilter(gray, 9, 75, 75)
        improvements["operations"].append("bilateral_filter_edge_preserving")
        
        # アンシャープマスクでシャープ化
        gaussian = cv2.GaussianBlur(gray, (0, 0), 2.0)
        gray = cv2.addWeighted(gray, 1.5, gaussian, -0.5, 0)
        improvements["operations"].append("unsharp_mask_sharpening")
        
        # カラー画像の場合は結果をマージ
        if len(result.shape) == 3:
            result = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        else:
            result = gray
        
        return result, improvements