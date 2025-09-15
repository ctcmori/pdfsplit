"""
OCR結果評価システム - OCRテスト結果の定量的評価と分析

このモジュールは、精度計算、信頼度分析、ベンチマーク評価アルゴリズムを提供し、
統計計算とデータ分析機能により、OCRテスト結果の包括的な評価を実現します。
"""

import math
import statistics
from collections import defaultdict, Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Any, Union
import re
import difflib

from tests.ocr.models.ocr_test_models import (
    OCRTestResult, OCRTestSuite, TestType, ImageQuality, ProcessingMode
)


class OCRResultEvaluatorError(Exception):
    """OCR結果評価システムの例外"""
    pass


@dataclass
class AccuracyMetrics:
    """精度メトリクス"""
    character_accuracy: float
    word_accuracy: float
    line_accuracy: float
    exact_match: bool
    levenshtein_distance: int
    normalized_levenshtein: float
    jaccard_similarity: float
    cosine_similarity: float


@dataclass
class ConfidenceAnalysis:
    """信頼度分析"""
    mean_confidence: float
    median_confidence: float
    std_confidence: float
    min_confidence: float
    max_confidence: float
    confidence_distribution: Dict[str, int]  # 信頼度範囲ごとの件数
    low_confidence_threshold: float = 0.5
    low_confidence_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'mean_confidence': self.mean_confidence,
            'median_confidence': self.median_confidence,
            'std_confidence': self.std_confidence,
            'min_confidence': self.min_confidence,
            'max_confidence': self.max_confidence,
            'confidence_distribution': self.confidence_distribution,
            'low_confidence_threshold': self.low_confidence_threshold,
            'low_confidence_count': self.low_confidence_count
        }


@dataclass
class PerformanceMetrics:
    """性能メトリクス"""
    mean_execution_time: float
    median_execution_time: float
    std_execution_time: float
    min_execution_time: float
    max_execution_time: float
    throughput_per_second: float
    memory_usage_stats: Dict[str, float]

    def to_dict(self) -> Dict[str, Any]:
        return {
            'mean_execution_time': self.mean_execution_time,
            'median_execution_time': self.median_execution_time,
            'std_execution_time': self.std_execution_time,
            'min_execution_time': self.min_execution_time,
            'max_execution_time': self.max_execution_time,
            'throughput_per_second': self.throughput_per_second,
            'memory_usage_stats': self.memory_usage_stats
        }


@dataclass
class QualityAnalysis:
    """品質分析"""
    accuracy_by_quality: Dict[ImageQuality, float]
    confidence_by_quality: Dict[ImageQuality, float]
    performance_by_quality: Dict[ImageQuality, float]
    error_rate_by_quality: Dict[ImageQuality, float]

    def to_dict(self) -> Dict[str, Any]:
        return {
            'accuracy_by_quality': {k: v for k, v in self.accuracy_by_quality.items()},
            'confidence_by_quality': {k: v for k, v in self.confidence_by_quality.items()},
            'performance_by_quality': {k: v for k, v in self.performance_by_quality.items()},
            'error_rate_by_quality': {k: v for k, v in self.error_rate_by_quality.items()}
        }


@dataclass
class BenchmarkResult:
    """ベンチマーク結果"""
    overall_score: float
    accuracy_score: float
    confidence_score: float
    performance_score: float
    reliability_score: float
    category_scores: Dict[str, float]
    benchmark_grade: str  # S, A, B, C, D
    recommendations: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            'overall_score': self.overall_score,
            'accuracy_score': self.accuracy_score,
            'confidence_score': self.confidence_score,
            'performance_score': self.performance_score,
            'reliability_score': self.reliability_score,
            'category_scores': self.category_scores,
            'benchmark_grade': self.benchmark_grade,
            'recommendations': self.recommendations
        }


class OCRResultEvaluator:
    """
    OCR結果評価システム
    
    OCRテスト結果の精度計算、信頼度分析、ベンチマーク評価を行い、
    統計的に意味のある分析機能を提供します。
    """
    
    # ベンチマーク閾値
    BENCHMARK_THRESHOLDS = {
        'S': {'accuracy': 0.95, 'confidence': 0.90, 'performance': 0.90, 'reliability': 0.95},
        'A': {'accuracy': 0.85, 'confidence': 0.80, 'performance': 0.80, 'reliability': 0.85},
        'B': {'accuracy': 0.75, 'confidence': 0.70, 'performance': 0.70, 'reliability': 0.75},
        'C': {'accuracy': 0.65, 'confidence': 0.60, 'performance': 0.60, 'reliability': 0.65},
        'D': {'accuracy': 0.00, 'confidence': 0.00, 'performance': 0.00, 'reliability': 0.00}
    }
    
    # 信頼度分布の範囲
    CONFIDENCE_RANGES = [
        (0.0, 0.2, "極低"),
        (0.2, 0.4, "低"),
        (0.4, 0.6, "中"),
        (0.6, 0.8, "高"),
        (0.8, 1.0, "極高")
    ]
    
    def __init__(self):
        """OCR結果評価システムを初期化"""
        self._evaluation_cache: Dict[str, Any] = {}
        
    def calculate_accuracy_metrics(
        self,
        expected_text: str,
        actual_text: str
    ) -> AccuracyMetrics:
        """
        精度メトリクスの計算
        
        Args:
            expected_text: 期待テキスト
            actual_text: 実際のテキスト
            
        Returns:
            AccuracyMetrics: 精度メトリクス
        """
        try:
            # 前処理
            expected_cleaned = self._clean_text(expected_text)
            actual_cleaned = self._clean_text(actual_text)
            
            # 文字レベル精度
            char_accuracy = self._calculate_character_accuracy(expected_cleaned, actual_cleaned)
            
            # 単語レベル精度
            word_accuracy = self._calculate_word_accuracy(expected_cleaned, actual_cleaned)
            
            # 行レベル精度
            line_accuracy = self._calculate_line_accuracy(expected_cleaned, actual_cleaned)
            
            # 完全一致
            exact_match = expected_cleaned == actual_cleaned
            
            # レーベンシュタイン距離
            lev_distance = self._levenshtein_distance(expected_cleaned, actual_cleaned)
            normalized_lev = self._normalize_levenshtein(lev_distance, expected_cleaned, actual_cleaned)
            
            # ジャカード類似度
            jaccard_sim = self._jaccard_similarity(expected_cleaned, actual_cleaned)
            
            # コサイン類似度
            cosine_sim = self._cosine_similarity(expected_cleaned, actual_cleaned)
            
            return AccuracyMetrics(
                character_accuracy=char_accuracy,
                word_accuracy=word_accuracy,
                line_accuracy=line_accuracy,
                exact_match=exact_match,
                levenshtein_distance=lev_distance,
                normalized_levenshtein=normalized_lev,
                jaccard_similarity=jaccard_sim,
                cosine_similarity=cosine_sim
            )
            
        except Exception as e:
            raise OCRResultEvaluatorError(f"精度メトリクス計算エラー: {str(e)}") from e

    # 互換メソッド: 旧API名での呼び出しをサポート
    def calculate_accuracy(self, expected_text: str, actual_text: str) -> float:
        metrics = self.calculate_accuracy_metrics(expected_text, actual_text)
        return metrics.character_accuracy
    
    def analyze_confidence(
        self,
        test_results: List[OCRTestResult],
        threshold: float = 0.5
    ) -> ConfidenceAnalysis:
        """
        信頼度分析
        
        Args:
            test_results: テスト結果のリスト
            threshold: 低信頼度の閾値
            
        Returns:
            ConfidenceAnalysis: 信頼度分析結果
        """
        try:
            if not test_results:
                raise OCRResultEvaluatorError("テスト結果が空です")
            
            confidences = [result.confidence for result in test_results if result.confidence is not None]
            
            if not confidences:
                raise OCRResultEvaluatorError("信頼度データが見つかりません")
            
            # 基本統計
            mean_conf = statistics.mean(confidences)
            median_conf = statistics.median(confidences)
            std_conf = statistics.stdev(confidences) if len(confidences) > 1 else 0.0
            min_conf = min(confidences)
            max_conf = max(confidences)
            
            # 信頼度分布
            distribution = {}
            for min_val, max_val, label in self.CONFIDENCE_RANGES:
                count = sum(1 for c in confidences if min_val <= c < max_val)
                distribution[label] = count
            
            # 低信頼度の件数
            low_confidence_count = sum(1 for c in confidences if c < threshold)
            
            analysis = ConfidenceAnalysis(
                mean_confidence=mean_conf,
                median_confidence=median_conf,
                std_confidence=std_conf,
                min_confidence=min_conf,
                max_confidence=max_conf,
                confidence_distribution=distribution,
                low_confidence_threshold=threshold,
                low_confidence_count=low_confidence_count
            )
            return analysis.to_dict()
            
        except Exception as e:
            raise OCRResultEvaluatorError(f"信頼度分析エラー: {str(e)}") from e

    # 互換: dict を期待するテストコードに合わせるためのラッパー
    def analyze_confidence_dict(self, test_results: List[OCRTestResult], threshold: float = 0.5) -> Dict[str, Any]:
        analysis = self.analyze_confidence(test_results, threshold)
        return analysis.to_dict()
    
    def analyze_performance(
        self,
        test_results: List[OCRTestResult]
    ) -> PerformanceMetrics:
        """
        性能分析
        
        Args:
            test_results: テスト結果のリスト
            
        Returns:
            PerformanceMetrics: 性能メトリクス
        """
        try:
            if not test_results:
                raise OCRResultEvaluatorError("テスト結果が空です")
            
            execution_times = [result.execution_time for result in test_results]
            memory_usages = [result.memory_usage for result in test_results if result.memory_usage is not None]
            
            # 実行時間統計
            mean_time = statistics.mean(execution_times)
            median_time = statistics.median(execution_times)
            std_time = statistics.stdev(execution_times) if len(execution_times) > 1 else 0.0
            min_time = min(execution_times)
            max_time = max(execution_times)
            
            # スループット（テスト/秒）
            total_time = sum(execution_times)
            throughput = len(test_results) / total_time if total_time > 0 else 0.0
            
            # メモリ使用量統計
            memory_stats = {}
            if memory_usages:
                memory_stats = {
                    'mean': statistics.mean(memory_usages),
                    'median': statistics.median(memory_usages),
                    'std': statistics.stdev(memory_usages) if len(memory_usages) > 1 else 0.0,
                    'min': min(memory_usages),
                    'max': max(memory_usages)
                }
            
            metrics = PerformanceMetrics(
                mean_execution_time=mean_time,
                median_execution_time=median_time,
                std_execution_time=std_time,
                min_execution_time=min_time,
                max_execution_time=max_time,
                throughput_per_second=throughput,
                memory_usage_stats=memory_stats
            )
            return metrics.to_dict()
            
        except Exception as e:
            raise OCRResultEvaluatorError(f"性能分析エラー: {str(e)}") from e

    def analyze_performance_dict(self, test_results: List[OCRTestResult]) -> Dict[str, Any]:
        metrics = self.analyze_performance(test_results)
        return metrics.to_dict()
    
    def analyze_quality_impact(
        self,
        test_results: List[OCRTestResult]
    ) -> QualityAnalysis:
        """
        品質影響分析
        
        Args:
            test_results: テスト結果のリスト
            
        Returns:
            QualityAnalysis: 品質分析結果
        """
        try:
            if not test_results:
                raise OCRResultEvaluatorError("テスト結果が空です")
            
            # 品質別にグループ化
            quality_groups = defaultdict(list)
            for result in test_results:
                quality_groups[result.config.image_quality].append(result)
            
            accuracy_by_quality = {}
            confidence_by_quality = {}
            performance_by_quality = {}
            error_rate_by_quality = {}
            
            for quality, results in quality_groups.items():
                if not results:
                    continue
                
                # 精度平均
                accuracies = [r.accuracy for r in results]
                accuracy_by_quality[quality] = statistics.mean(accuracies)
                
                # 信頼度平均
                confidences = [r.confidence for r in results if r.confidence is not None]
                if confidences:
                    confidence_by_quality[quality] = statistics.mean(confidences)
                
                # 性能平均
                times = [r.execution_time for r in results]
                performance_by_quality[quality] = statistics.mean(times)
                
                # エラー率
                errors = sum(1 for r in results if r.error_message is not None)
                error_rate_by_quality[quality] = errors / len(results)
            
            qa = QualityAnalysis(
                accuracy_by_quality=accuracy_by_quality,
                confidence_by_quality=confidence_by_quality,
                performance_by_quality=performance_by_quality,
                error_rate_by_quality=error_rate_by_quality
            )
            return qa.to_dict()
            
        except Exception as e:
            raise OCRResultEvaluatorError(f"品質影響分析エラー: {str(e)}") from e

    def analyze_quality_impact_dict(self, test_results: List[OCRTestResult]) -> Dict[str, Any]:
        qa = self.analyze_quality_impact(test_results)
        return qa.to_dict()
    
    def evaluate_benchmark(
        self,
        test_suite: OCRTestSuite
    ) -> BenchmarkResult:
        """
        ベンチマーク評価
        
        Args:
            test_suite: テストスイート
            
        Returns:
            BenchmarkResult: ベンチマーク結果
        """
        try:
            if not test_suite.results:
                raise OCRResultEvaluatorError("テスト結果が空です")
            
            # 各種スコアの計算
            accuracy_score = self._calculate_accuracy_score(test_suite.results)
            confidence_score = self._calculate_confidence_score(test_suite.results)
            performance_score = self._calculate_performance_score(test_suite.results)
            reliability_score = self._calculate_reliability_score(test_suite.results)
            
            # カテゴリ別スコア
            category_scores = {
                'accuracy': accuracy_score,
                'confidence': confidence_score,
                'performance': performance_score,
                'reliability': reliability_score
            }
            
            # 総合スコア（重み付き平均）
            weights = {'accuracy': 0.4, 'confidence': 0.2, 'performance': 0.2, 'reliability': 0.2}
            overall_score = sum(score * weights[category] for category, score in category_scores.items())
            
            # グレード判定
            benchmark_grade = self._determine_grade(category_scores)
            
            # 推奨事項
            recommendations = self._generate_recommendations(category_scores, test_suite.results)
            
            return BenchmarkResult(
                overall_score=overall_score,
                accuracy_score=accuracy_score,
                confidence_score=confidence_score,
                performance_score=performance_score,
                reliability_score=reliability_score,
                category_scores=category_scores,
                benchmark_grade=benchmark_grade,
                recommendations=recommendations
            )
            
        except Exception as e:
            raise OCRResultEvaluatorError(f"ベンチマーク評価エラー: {str(e)}") from e

    # 互換メソッド: 旧API名 calculate_benchmark_score を提供
    def calculate_benchmark_score(self, test_results: List[OCRTestResult], expected_texts: List[str]) -> Dict[str, Any]:
        # テストはリストを渡してベンチマークを計算する想定なので簡易的に扱う
        # ここでは OCRTestSuite を組み立てて evaluate_benchmark を呼ぶ
        suite = OCRTestSuite(name="compat_suite")
        suite.results = test_results
        benchmark = self.evaluate_benchmark(suite)
        return benchmark.to_dict()
    
    def compare_test_suites(
        self,
        suite1: OCRTestSuite,
        suite2: OCRTestSuite
    ) -> Dict[str, Any]:
        """
        テストスイート比較
        
        Args:
            suite1: 比較対象1
            suite2: 比較対象2
            
        Returns:
            Dict[str, Any]: 比較結果
        """
        try:
            benchmark1 = self.evaluate_benchmark(suite1)
            benchmark2 = self.evaluate_benchmark(suite2)
            
            # スコア差分
            score_differences = {
                'overall': benchmark2.overall_score - benchmark1.overall_score,
                'accuracy': benchmark2.accuracy_score - benchmark1.accuracy_score,
                'confidence': benchmark2.confidence_score - benchmark1.confidence_score,
                'performance': benchmark2.performance_score - benchmark1.performance_score,
                'reliability': benchmark2.reliability_score - benchmark1.reliability_score
            }
            
            # 改善/劣化の判定
            improvements = []
            degradations = []
            for metric, diff in score_differences.items():
                if diff > 0.05:  # 5%以上の改善
                    improvements.append(f"{metric}: +{diff:.3f}")
                elif diff < -0.05:  # 5%以上の劣化
                    degradations.append(f"{metric}: {diff:.3f}")
            
            return {
                'suite1_benchmark': benchmark1,
                'suite2_benchmark': benchmark2,
                'score_differences': score_differences,
                'improvements': improvements,
                'degradations': degradations,
                'overall_verdict': 'improved' if score_differences['overall'] > 0.05 
                                 else 'degraded' if score_differences['overall'] < -0.05 
                                 else 'similar'
            }
            
        except Exception as e:
            raise OCRResultEvaluatorError(f"テストスイート比較エラー: {str(e)}") from e
    
    # プライベートメソッド
    def _clean_text(self, text: str) -> str:
        """テキストのクリーニング"""
        if not text:
            return ""
        
        # 改行の正規化
        text = re.sub(r'\r\n|\r|\n', ' ', text)
        # 複数スペースを単一スペースに
        text = re.sub(r'\s+', ' ', text)
        # 前後の空白を削除
        text = text.strip()
        
        return text
    
    def _calculate_character_accuracy(self, expected: str, actual: str) -> float:
        """文字レベル精度計算"""
        if not expected and not actual:
            return 1.0
        if not expected or not actual:
            return 0.0
        
        # 完全一致チェック
        if expected == actual:
            return 1.0
        
        # レーベンシュタイン距離ベース
        distance = self._levenshtein_distance(expected, actual)
        max_length = max(len(expected), len(actual))
        
        return max(0.0, 1.0 - (distance / max_length))
    
    def _calculate_word_accuracy(self, expected: str, actual: str) -> float:
        """単語レベル精度計算"""
        expected_words = expected.split()
        actual_words = actual.split()
        
        if not expected_words and not actual_words:
            return 1.0
        if not expected_words or not actual_words:
            return 0.0
        
        # 共通単語の計算
        expected_set = set(expected_words)
        actual_set = set(actual_words)
        common_words = expected_set.intersection(actual_set)
        
        # ジャカード係数
        union_words = expected_set.union(actual_set)
        return len(common_words) / len(union_words) if union_words else 0.0
    
    def _calculate_line_accuracy(self, expected: str, actual: str) -> float:
        """行レベル精度計算"""
        expected_lines = expected.split('\n')
        actual_lines = actual.split('\n')
        
        if not expected_lines and not actual_lines:
            return 1.0
        
        # difflib を使用して行の類似度を計算
        matcher = difflib.SequenceMatcher(None, expected_lines, actual_lines)
        return matcher.ratio()
    
    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """レーベンシュタイン距離計算"""
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = list(range(len(s2) + 1))
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    def _normalize_levenshtein(self, distance: int, s1: str, s2: str) -> float:
        """正規化レーベンシュタイン距離"""
        max_length = max(len(s1), len(s2))
        return distance / max_length if max_length > 0 else 0.0
    
    def _jaccard_similarity(self, s1: str, s2: str) -> float:
        """ジャカード類似度計算"""
        if not s1 and not s2:
            return 1.0
        
        set1 = set(s1.split())
        set2 = set(s2.split())
        
        intersection = set1.intersection(set2)
        union = set1.union(set2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def _cosine_similarity(self, s1: str, s2: str) -> float:
        """コサイン類似度計算"""
        if not s1 and not s2:
            return 1.0
        
        words1 = s1.split()
        words2 = s2.split()
        
        # 単語の頻度計算
        freq1 = Counter(words1)
        freq2 = Counter(words2)
        
        # 共通単語
        common_words = set(freq1.keys()).intersection(set(freq2.keys()))
        
        if not common_words:
            return 0.0
        
        # 内積
        dot_product = sum(freq1[word] * freq2[word] for word in common_words)
        
        # ノルム
        norm1 = math.sqrt(sum(freq ** 2 for freq in freq1.values()))
        norm2 = math.sqrt(sum(freq ** 2 for freq in freq2.values()))
        
        if norm1 * norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def _calculate_accuracy_score(self, results: List[OCRTestResult]) -> float:
        """精度スコア計算"""
        if not results:
            return 0.0
        
        accuracies = [result.accuracy for result in results]
        return statistics.mean(accuracies)
    
    def _calculate_confidence_score(self, results: List[OCRTestResult]) -> float:
        """信頼度スコア計算"""
        confidences = [result.confidence for result in results if result.confidence is not None]
        if not confidences:
            return 0.0
        
        return statistics.mean(confidences)
    
    def _calculate_performance_score(self, results: List[OCRTestResult]) -> float:
        """性能スコア計算（実行時間の逆数ベース）"""
        if not results:
            return 0.0
        
        execution_times = [result.execution_time for result in results]
        mean_time = statistics.mean(execution_times)
        
        # 基準時間（秒）- 1秒以下なら満点
        baseline_time = 1.0
        
        if mean_time <= baseline_time:
            return 1.0
        
        # 指数的減衰
        return math.exp(-(mean_time - baseline_time) / baseline_time)
    
    def _calculate_reliability_score(self, results: List[OCRTestResult]) -> float:
        """信頼性スコア計算（エラー率の逆数）"""
        if not results:
            return 0.0
        
        error_count = sum(1 for result in results if result.error_message is not None)
        error_rate = error_count / len(results)
        
        return 1.0 - error_rate
    
    def _determine_grade(self, scores: Dict[str, float]) -> str:
        """グレード判定"""
        for grade, thresholds in self.BENCHMARK_THRESHOLDS.items():
            if all(scores[metric] >= threshold for metric, threshold in thresholds.items()):
                return grade
        
        return 'D'
    
    def _generate_recommendations(
        self,
        scores: Dict[str, float],
        results: List[OCRTestResult]
    ) -> List[str]:
        """推奨事項生成"""
        recommendations = []
        
        # 精度関連
        if scores['accuracy'] < 0.8:
            recommendations.append("精度向上のため、前処理パラメータの調整を検討してください")
            
            # 品質別分析
            quality_groups = defaultdict(list)
            for result in results:
                quality_groups[result.config.image_quality].append(result.accuracy)
            
            worst_quality = min(quality_groups.keys(), 
                              key=lambda q: statistics.mean(quality_groups[q]))
            recommendations.append(f"{worst_quality.value}品質の画像で精度が低下しています")
        
        # 信頼度関連
        if scores['confidence'] < 0.7:
            recommendations.append("信頼度向上のため、言語モデルの再学習を検討してください")
        
        # 性能関連
        if scores['performance'] < 0.8:
            recommendations.append("処理性能向上のため、並列処理の活用を検討してください")
        
        # 信頼性関連
        if scores['reliability'] < 0.9:
            error_count = sum(1 for r in results if r.error_message is not None)
            recommendations.append(f"エラー率が高い（{error_count}件）ため、エラーハンドリングの改善が必要です")
        
        return recommendations