"""
OCRテスト用データモデル

このモジュールはOCRテスト機能で使用するデータクラスを定義します。
既存のOCRResultパターンを参考に、OCRテスト専用のデータ構造を提供します。

主な機能:
- OCRテスト設定の管理
- テスト結果データの構造化
- テストスイート全体の管理
- 検証とバリデーション機能

作成者: PDF分割アプリケーション開発チーム
バージョン: 1.0.0
作成日: 2025-09-12
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any, Union
from enum import Enum
import re


class OCRTestType(Enum):
    """OCRテストタイプの列挙型"""
    ACCURACY = "accuracy"
    PERFORMANCE = "performance"
    CONFIGURATION = "configuration"
    BENCHMARK = "benchmark"
    INTEGRATION = "integration"
    RELIABILITY = "reliability"


class OCRTestStatus(Enum):
    """OCRテストステータスの列挙型"""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


class OCRLanguage(Enum):
    """OCR言語設定の列挙型"""
    JAPANESE = "jpn"
    ENGLISH = "eng"
    CHINESE_SIMPLIFIED = "chi_sim"
    CHINESE_TRADITIONAL = "chi_tra"
    KOREAN = "kor"
    GERMAN = "deu"
    FRENCH = "fra"
    SPANISH = "spa"
    ITALIAN = "ita"
    PORTUGUESE = "por"
    RUSSIAN = "rus"
    ARABIC = "ara"


class OCRQualityLevel(Enum):
    """OCR品質レベルの列挙型"""
    VERY_HIGH = "very_high"    # 最高品質、精度重視
    HIGH = "high"              # 高品質、バランス重視
    MEDIUM = "medium"          # 中品質、速度重視
    LOW = "low"                # 低品質、速度最優先
    DRAFT = "draft"            # ドラフト品質、テスト用


class ImageQuality(Enum):
    """画像品質レベルの列挙型"""
    HIGH = "high"          # 300+ DPI
    MEDIUM = "medium"      # 150-300 DPI
    LOW = "low"           # 72-150 DPI
    VERY_LOW = "very_low"  # <72 DPI


@dataclass
class TestSuiteStatistics:
    """テストスイート統計を表す dataclass（report 用互換）"""
    total_tests: int = 0
    successful_tests: int = 0
    failed_tests: int = 0
    success_rate: float = 0.0
    average_accuracy: float = 0.0
    average_execution_time: float = 0.0
    total_execution_time: float = 0.0


@dataclass
class OCRTestConfig:
    """テスト互換の簡易OCRテスト設定データクラス

    テスト群が期待する古いAPIを提供します（`timeout`, `psm_mode`, `quality_level` 等）。
    既存の詳細な設定は別のモデルで管理される想定です。
    """
    test_type: OCRTestType
    language: OCRLanguage
    quality_level: OCRQualityLevel
    expected_text: str = ""
    timeout: float = 30.0
    psm_mode: int = 3
    enable_debug: bool = False
    # 互換性フィールド: テストコード側では image_quality / processing_mode を参照する
    image_quality: ImageQuality = ImageQuality.MEDIUM
    processing_mode: str = "default"

    def is_valid(self) -> bool:
        """簡易バリデーション: 必須フィールドが揃っているかを返す"""
        return bool(self.test_type and self.language and self.expected_text)


@dataclass
class OCRTestResult:
    """テスト互換の簡易OCRテスト結果データクラス

    テストが期待するフィールド名（`config_id`, `extracted_text`, `confidence`, `execution_time`, `success`）を提供します。
    """
    config_id: str
    extracted_text: str = ""
    expected_text: str = ""
    confidence: float = 0.0
    execution_time: float = 0.0
    success: bool = False
    error_message: Optional[str] = None
    # 互換エイリアス: テスト側が `error` を参照する場合に備える
    @property
    def error(self) -> Optional[str]:
        return self.error_message
    # 互換フィールド: テスト側が result.config.xxx を期待するため、config を保持
    config: Optional[OCRTestConfig] = None
    # レポートで参照される可能性のある統計情報を付与
    memory_usage: Optional[float] = None
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())

    def __post_init__(self):
        # テストで config が与えられないケースの互換性確保
        if self.config is None:
            self.config = OCRTestConfig(
                test_type=OCRTestType.ACCURACY,
                language=OCRLanguage.JAPANESE,
                quality_level=OCRQualityLevel.MEDIUM,
                expected_text=self.expected_text,
                timeout=30.0,
                psm_mode=3,
                enable_debug=False,
                image_quality=ImageQuality.MEDIUM,
                processing_mode="default"
            )

    @property
    def accuracy(self) -> float:
        """簡易的な精度計算（文字一致率）"""
        if not self.expected_text or not self.extracted_text:
            return 0.0
        expected = self.expected_text.strip()
        actual = self.extracted_text.strip()
        if expected == actual:
            return 1.0
        max_len = max(len(expected), len(actual)) or 1
        matches = sum(1 for i in range(min(len(expected), len(actual))) if expected[i] == actual[i])
        return matches / max_len

    @property
    def test_id(self) -> str:
        """互換性: 一部テストが `test_id` 属性を参照するため、`config_id` の別名を提供する"""
        return self.config_id

    @property
    def get_config(self) -> OCRTestConfig:
        """互換性: `config` が設定されていない場合は簡易的なデフォルト設定を返す"""
        if self.config is not None:
            return self.config
        # デフォルトの簡易設定
        default = OCRTestConfig(
            test_type=OCRTestType.ACCURACY,
            language=OCRLanguage.JAPANESE,
            quality_level=OCRQualityLevel.MEDIUM,
            expected_text=self.expected_text,
            timeout=30.0,
            psm_mode=3,
            enable_debug=False,
            image_quality=ImageQuality.MEDIUM,
            processing_mode=ProcessingMode.DEFAULT
        )
        return default


class OCRTestSuite:
    """簡易的なテストスイート（テスト互換インターフェース）"""
    def __init__(
        self,
        name: str,
        description: Optional[str] = None,
        results: Optional[List[OCRTestResult]] = None,
        statistics: Optional[TestSuiteStatistics] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.name = name
        self.description = description or ""
        self.configs: List[OCRTestConfig] = []
        self.results: List[OCRTestResult] = results or []
        self.statistics: TestSuiteStatistics = statistics or TestSuiteStatistics()
        self.metadata = metadata or {}

    def add_config(self, config: OCRTestConfig) -> None:
        self.configs.append(config)

    def add_result(self, result: OCRTestResult) -> None:
        self.results.append(result)

    def __str__(self) -> str:
        return f"OCRTestSuite(name={self.name}, configs={len(self.configs)})"


# ユーティリティ関数

def create_test_config(**kwargs) -> OCRTestConfig:
    """テスト設定を作成するファクトリー関数"""
    return OCRTestConfig(**kwargs)


def create_test_result(config_id: str, **kwargs) -> OCRTestResult:
    """テスト結果を作成するファクトリー関数（互換性のため簡易化）"""
    return OCRTestResult(config_id=config_id, **kwargs)


def create_test_suite(suite_name: str, config: Optional[OCRTestConfig] = None) -> OCRTestSuite:
    """テストスイートを作成するファクトリー関数"""
    suite = OCRTestSuite(name=suite_name)
    if config is not None:
        suite.add_config(config)
    return suite


# 互換性のためのエイリアス定義
# 一部のテストモジュールでは旧名 `TestType` や `ProcessingMode` を参照しているため、
# ここで簡易的に互換エイリアスを提供します。
class TestType:
    """互換エイリアス: OCRTestType を参照する簡易ラッパー"""
    ACCURACY = OCRTestType.ACCURACY
    PERFORMANCE = OCRTestType.PERFORMANCE
    CONFIGURATION = OCRTestType.CONFIGURATION
    BENCHMARK = OCRTestType.BENCHMARK
    INTEGRATION = OCRTestType.INTEGRATION


class ProcessingMode:
    """互換エイリアス: 処理モードの簡易列挙型

    このリポジトリのテスト群は厳密な定義を期待していないため、
    必要最小限のメンバーを提供します。
    """
    DEFAULT = "default"
    FAST = "fast"
    ACCURATE = "accurate"