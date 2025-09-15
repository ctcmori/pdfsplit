"""
段階的フォールバック処理モジュール

このモジュールは、OCR処理失敗時の段階的代替処理戦略を提供します。
- 複数段階での処理品質向上
- 解像度調整、前処理方法変更、代替パターン適用
- 自動的復旧とエラー処理

目的: メイン処理失敗時の自動的品質向上と成功率大幅改善
"""

import time
import logging
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass
from enum import Enum, auto
from PIL import Image
import cv2
import numpy as np

from .confidence_validator import ConfidenceValidator, ConfidenceValidationResult, FallbackStrategy
from .image_preprocessor import ImagePreprocessor, PreprocessingResult, ImageQuality
from .dictionary_manager import DictionaryManager


class FallbackStage(Enum):
    """フォールバック処理の段階"""
    INITIAL = auto()           # 初期処理
    BASIC_ENHANCEMENT = auto() # 基本的な画像強化
    ADVANCED_ENHANCEMENT = auto() # 高度な画像強化
    RESOLUTION_SCALING = auto()   # 解像度調整
    DICTIONARY_BOOST = auto()     # 辞書強化
    AGGRESSIVE_PROCESSING = auto() # 積極的処理
    LAST_RESORT = auto()          # 最終手段


@dataclass
class FallbackAttempt:
    """フォールバック試行結果"""
    stage: FallbackStage
    confidence: float
    text_result: str
    processing_time: float
    success: bool
    error_message: Optional[str] = None
    enhancement_applied: List[str] = None
    
    def __post_init__(self):
        if self.enhancement_applied is None:
            self.enhancement_applied = []


@dataclass
class FallbackResult:
    """フォールバック処理の最終結果"""
    final_text: str
    final_confidence: float
    successful_stage: FallbackStage
    total_attempts: int
    total_processing_time: float
    success: bool
    attempts_history: List[FallbackAttempt]
    performance_metrics: Dict[str, Any]
    
    def get_best_attempt(self) -> Optional[FallbackAttempt]:
        """最も良い結果の試行を取得"""
        successful_attempts = [a for a in self.attempts_history if a.success]
        if not successful_attempts:
            return None
        
        return max(successful_attempts, key=lambda x: x.confidence)
    
    def get_stage_performance(self) -> Dict[FallbackStage, float]:
        """各段階のパフォーマンス"""
        stage_performance = {}
        for attempt in self.attempts_history:
            if attempt.stage not in stage_performance:
                stage_performance[attempt.stage] = []
            stage_performance[attempt.stage].append(attempt.confidence)
        
        return {stage: max(confidences) for stage, confidences in stage_performance.items()}


class FallbackStrategy:
    """フォールバック戦略の設定"""
    
    def __init__(self):
        self.max_total_time = 30.0  # 最大総処理時間（秒）
        self.max_stage_time = 5.0   # 各段階の最大処理時間（秒）
        self.min_confidence_threshold = 50.0  # 最小信頼度閾値
        self.target_confidence_threshold = 85.0  # 目標信頼度閾値
        self.max_attempts_per_stage = 2  # 各段階の最大試行回数
        
        # 段階別設定
        self.stage_configurations = {
            FallbackStage.INITIAL: {
                'timeout': 3.0,
                'max_attempts': 1,
                'enhancements': []
            },
            FallbackStage.BASIC_ENHANCEMENT: {
                'timeout': 4.0,
                'max_attempts': 2,
                'enhancements': ['basic']
            },
            FallbackStage.ADVANCED_ENHANCEMENT: {
                'timeout': 5.0,
                'max_attempts': 2,
                'enhancements': ['advanced']
            },
            FallbackStage.RESOLUTION_SCALING: {
                'timeout': 5.0,
                'max_attempts': 3,
                'enhancements': ['resolution_scaling']
            },
            FallbackStage.DICTIONARY_BOOST: {
                'timeout': 4.0,
                'max_attempts': 2,
                'enhancements': ['dictionary_boost']
            },
            FallbackStage.AGGRESSIVE_PROCESSING: {
                'timeout': 6.0,
                'max_attempts': 2,
                'enhancements': ['aggressive']
            },
            FallbackStage.LAST_RESORT: {
                'timeout': 7.0,
                'max_attempts': 1,
                'enhancements': ['last_resort']
            }
        }


class FallbackProcessor:
    """
    段階的フォールバック処理器
    
    機能:
    - 複数段階でのOCR処理品質向上
    - 自動的エラー復旧と代替処理戦略
    - パフォーマンス追跡と最適化
    """
    
    def __init__(self, 
                 confidence_validator: ConfidenceValidator,
                 image_preprocessor: ImagePreprocessor,
                 dictionary_manager: DictionaryManager):
        """
        FallbackProcessorの初期化
        
        Args:
            confidence_validator: 信頼度検証器
            image_preprocessor: 画像前処理器
            dictionary_manager: 辞書管理器
        """
        self.confidence_validator = confidence_validator
        self.image_preprocessor = image_preprocessor
        self.dictionary_manager = dictionary_manager
        self.logger = logging.getLogger(__name__)
        
        # フォールバック戦略の設定
        self.strategy = FallbackStrategy()
        
        # パフォーマンス追跡
        self.performance_stats = {
            'total_attempts': 0,
            'successful_attempts': 0,
            'stage_success_rates': {},
            'average_processing_time': 0.0
        }
    
    def process_with_fallback(self, 
                            image: Union[Image.Image, np.ndarray],
                            ocr_function: callable,
                            target_pattern: str = None,
                            max_total_time: Optional[float] = None) -> FallbackResult:
        """
        段階的フォールバック処理を実行
        
        Args:
            image: 処理対象の画像
            ocr_function: OCR処理関数
            target_pattern: 検索対象パターン
            max_total_time: 最大処理時間の上書き
            
        Returns:
            FallbackResult: フォールバック処理結果
        """
        start_time = time.time()
        
        if max_total_time is not None:
            self.strategy.max_total_time = max_total_time
        
        # 試行履歴
        attempts_history = []
        best_result = None
        best_confidence = 0.0
        
        try:
            self.logger.info("フォールバック処理を開始")
            
            # 段階的処理の実行
            for stage in FallbackStage:
                if time.time() - start_time >= self.strategy.max_total_time:
                    self.logger.warning(f"総処理時間制限に達したため、段階 {stage.name} をスキップ")
                    break
                
                stage_config = self.strategy.stage_configurations[stage]
                stage_attempts = self._execute_stage(
                    stage, image, ocr_function, target_pattern, stage_config
                )
                
                attempts_history.extend(stage_attempts)
                
                # 最良結果の更新
                for attempt in stage_attempts:
                    if attempt.success and attempt.confidence > best_confidence:
                        best_result = attempt
                        best_confidence = attempt.confidence
                
                # 目標信頼度に達した場合は終了
                if best_confidence >= self.strategy.target_confidence_threshold:
                    self.logger.info(f"目標信頼度に達したため処理を終了: {best_confidence:.2f}")
                    break
            
            # 結果の構築
            total_time = time.time() - start_time
            success = best_result is not None and best_result.success
            
            final_result = FallbackResult(
                final_text=best_result.text_result if best_result else "",
                final_confidence=best_confidence,
                successful_stage=best_result.stage if best_result else FallbackStage.INITIAL,
                total_attempts=len(attempts_history),
                total_processing_time=total_time,
                success=success,
                attempts_history=attempts_history,
                performance_metrics=self._calculate_performance_metrics(attempts_history, total_time)
            )
            
            # 統計情報の更新
            self._update_performance_stats(final_result)
            
            self.logger.info(f"フォールバック処理完了: 成功={success}, 信頼度={best_confidence:.2f}, 時間={total_time:.3f}s")
            
            return final_result
            
        except Exception as e:
            self.logger.error(f"フォールバック処理中にエラー: {e}")
            
            # エラー時も結果を返す
            return FallbackResult(
                final_text="",
                final_confidence=0.0,
                successful_stage=FallbackStage.INITIAL,
                total_attempts=len(attempts_history),
                total_processing_time=time.time() - start_time,
                success=False,
                attempts_history=attempts_history,
                performance_metrics={'error': str(e)}
            )
    
    def _execute_stage(self, 
                      stage: FallbackStage,
                      image: Union[Image.Image, np.ndarray],
                      ocr_function: callable,
                      target_pattern: str,
                      stage_config: Dict[str, Any]) -> List[FallbackAttempt]:
        """指定された段階の処理を実行"""
        attempts = []
        stage_start_time = time.time()
        
        max_attempts = stage_config['max_attempts']
        timeout = stage_config['timeout']
        enhancements = stage_config['enhancements']
        
        self.logger.debug(f"段階 {stage.name} を開始: 最大試行={max_attempts}, タイムアウト={timeout}s")
        
        for attempt_num in range(max_attempts):
            if time.time() - stage_start_time >= timeout:
                self.logger.warning(f"段階 {stage.name} のタイムアウト")
                break
            
            attempt_start_time = time.time()
            
            try:
                # 段階に応じた画像処理
                processed_image = self._apply_stage_enhancements(image, stage, enhancements)
                
                # OCR実行
                ocr_result = ocr_function(processed_image)
                
                # OCR結果を適切な形式に変換
                if isinstance(ocr_result, dict):
                    # dict形式の場合、OCRResultクラスに変換が必要
                    # ここでは簡易的にConfidenceValidationResultを直接作成
                    text = ocr_result.get('text', '')
                    confidence = ocr_result.get('confidence', 0.0)
                    
                    # パターンマッチング確認
                    import re
                    pattern_match = False
                    if target_pattern and text:
                        try:
                            pattern_match = bool(re.search(target_pattern, text))
                        except:
                            pattern_match = False
                    
                    # 基本的な信頼度判定
                    is_valid = confidence >= self.strategy.min_confidence_threshold and (not target_pattern or pattern_match)
                    
                    validation_result = type('ValidationResult', (), {
                        'is_valid': is_valid,
                        'confidence_score': confidence
                    })()
                else:
                    # 正式なOCRResultオブジェクトの場合
                    validation_result = self.confidence_validator.validate_confidence(ocr_result)
                
                attempt_time = time.time() - attempt_start_time
                
                attempt = FallbackAttempt(
                    stage=stage,
                    confidence=validation_result.confidence_score,
                    text_result=ocr_result.get('text', ''),
                    processing_time=attempt_time,
                    success=validation_result.is_valid,
                    enhancement_applied=enhancements.copy()
                )
                
                attempts.append(attempt)
                
                self.logger.debug(f"段階 {stage.name} 試行 {attempt_num+1}: 成功={attempt.success}, 信頼度={attempt.confidence:.2f}")
                
                # 成功した場合、この段階は終了
                if attempt.success:
                    break
                
            except Exception as e:
                attempt_time = time.time() - attempt_start_time
                error_attempt = FallbackAttempt(
                    stage=stage,
                    confidence=0.0,
                    text_result="",
                    processing_time=attempt_time,
                    success=False,
                    error_message=str(e),
                    enhancement_applied=enhancements.copy()
                )
                attempts.append(error_attempt)
                self.logger.warning(f"段階 {stage.name} 試行 {attempt_num+1} でエラー: {e}")
        
        return attempts
    
    def _apply_stage_enhancements(self,
                                image: Union[Image.Image, np.ndarray],
                                stage: FallbackStage,
                                enhancements: List[str]) -> Union[Image.Image, np.ndarray]:
        """段階に応じた画像強化を適用"""
        
        # PIL ImageをOpenCVフォーマットに変換
        if isinstance(image, Image.Image):
            cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        else:
            cv_image = image.copy()
        
        try:
            if stage == FallbackStage.INITIAL:
                # 初期段階：元画像をそのまま使用
                return image
                
            elif stage == FallbackStage.BASIC_ENHANCEMENT:
                # 基本強化：軽微な前処理
                result = self.image_preprocessor.adaptive_preprocessing(cv_image)
                return result.processed_image
                
            elif stage == FallbackStage.ADVANCED_ENHANCEMENT:
                # 高度強化：詳細な前処理
                result = self.image_preprocessor.adaptive_preprocessing(cv_image)
                return result.processed_image
                
            elif stage == FallbackStage.RESOLUTION_SCALING:
                # 解像度調整：画像のスケーリング
                height, width = cv_image.shape[:2]
                
                # 2倍にスケールアップ
                scaled_image = cv2.resize(cv_image, (width * 2, height * 2), 
                                        interpolation=cv2.INTER_CUBIC)
                
                result = self.image_preprocessor.adaptive_preprocessing(scaled_image)
                return result.processed_image
                
            elif stage == FallbackStage.DICTIONARY_BOOST:
                # 辞書強化：辞書を最新状態に更新
                self.dictionary_manager.check_and_add_split_marker()
                result = self.image_preprocessor.adaptive_preprocessing(cv_image)
                return result.processed_image
                
            elif stage == FallbackStage.AGGRESSIVE_PROCESSING:
                # 積極的処理：強力な画像処理
                # ノイズ除去
                denoised = cv2.fastNlMeansDenoising(cv_image)
                
                # シャープ化
                kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
                sharpened = cv2.filter2D(denoised, -1, kernel)
                
                result = self.image_preprocessor.adaptive_preprocessing(sharpened)
                return result.processed_image
                
            elif stage == FallbackStage.LAST_RESORT:
                # 最終手段：すべての処理を組み合わせ
                # 解像度を3倍にスケール
                height, width = cv_image.shape[:2]
                scaled = cv2.resize(cv_image, (width * 3, height * 3), 
                                  interpolation=cv2.INTER_LANCZOS4)
                
                # 強力なノイズ除去
                denoised = cv2.fastNlMeansDenoising(scaled, h=10)
                
                # 適応的処理
                result = self.image_preprocessor.adaptive_preprocessing(denoised)
                return result.processed_image
                
            else:
                # デフォルト：基本的な前処理
                result = self.image_preprocessor.adaptive_preprocessing(cv_image)
                return result.processed_image
                
        except Exception as e:
            self.logger.warning(f"段階 {stage.name} の画像強化でエラー: {e}")
            return image
    
    def _calculate_performance_metrics(self, 
                                     attempts: List[FallbackAttempt], 
                                     total_time: float) -> Dict[str, Any]:
        """パフォーマンス指標を計算"""
        metrics = {
            'total_attempts': len(attempts),
            'successful_attempts': sum(1 for a in attempts if a.success),
            'average_confidence': np.mean([a.confidence for a in attempts]) if attempts else 0.0,
            'max_confidence': max([a.confidence for a in attempts]) if attempts else 0.0,
            'total_processing_time': total_time,
            'average_attempt_time': np.mean([a.processing_time for a in attempts]) if attempts else 0.0,
            'success_rate': sum(1 for a in attempts if a.success) / len(attempts) if attempts else 0.0
        }
        
        # 段階別統計
        stage_stats = {}
        for stage in FallbackStage:
            stage_attempts = [a for a in attempts if a.stage == stage]
            if stage_attempts:
                stage_stats[stage.name] = {
                    'attempts': len(stage_attempts),
                    'successes': sum(1 for a in stage_attempts if a.success),
                    'avg_confidence': np.mean([a.confidence for a in stage_attempts]),
                    'avg_time': np.mean([a.processing_time for a in stage_attempts])
                }
        
        metrics['stage_statistics'] = stage_stats
        
        return metrics
    
    def _update_performance_stats(self, result: FallbackResult):
        """パフォーマンス統計を更新"""
        self.performance_stats['total_attempts'] += result.total_attempts
        
        if result.success:
            self.performance_stats['successful_attempts'] += 1
        
        # 段階別成功率
        for stage in FallbackStage:
            stage_attempts = [a for a in result.attempts_history if a.stage == stage]
            if stage_attempts:
                stage_name = stage.name
                if stage_name not in self.performance_stats['stage_success_rates']:
                    self.performance_stats['stage_success_rates'][stage_name] = {'attempts': 0, 'successes': 0}
                
                self.performance_stats['stage_success_rates'][stage_name]['attempts'] += len(stage_attempts)
                self.performance_stats['stage_success_rates'][stage_name]['successes'] += sum(1 for a in stage_attempts if a.success)
        
        # 平均処理時間の更新
        total_processes = self.performance_stats['successful_attempts'] + (self.performance_stats['total_attempts'] - self.performance_stats['successful_attempts'])
        if total_processes > 0:
            self.performance_stats['average_processing_time'] = (
                (self.performance_stats['average_processing_time'] * (total_processes - 1) + result.total_processing_time) 
                / total_processes
            )
    
    def get_performance_report(self) -> Dict[str, Any]:
        """パフォーマンスレポートを取得"""
        report = self.performance_stats.copy()
        
        # 成功率計算
        if report['total_attempts'] > 0:
            report['overall_success_rate'] = report['successful_attempts'] / report['total_attempts']
        else:
            report['overall_success_rate'] = 0.0
        
        # 段階別成功率の計算
        stage_rates = {}
        for stage_name, stats in report['stage_success_rates'].items():
            if stats['attempts'] > 0:
                stage_rates[stage_name] = stats['successes'] / stats['attempts']
            else:
                stage_rates[stage_name] = 0.0
        
        report['stage_success_rates_percentage'] = stage_rates
        
        return report
    
    def reset_performance_stats(self):
        """パフォーマンス統計をリセット"""
        self.performance_stats = {
            'total_attempts': 0,
            'successful_attempts': 0,
            'stage_success_rates': {},
            'average_processing_time': 0.0
        }
        self.logger.info("パフォーマンス統計をリセットしました")
    
    def configure_strategy(self, **kwargs):
        """フォールバック戦略の設定を変更"""
        for key, value in kwargs.items():
            if hasattr(self.strategy, key):
                setattr(self.strategy, key, value)
                self.logger.info(f"戦略設定を変更: {key} = {value}")
            else:
                self.logger.warning(f"不明な戦略設定: {key}")