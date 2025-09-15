"""
テストランナー - PDFSplitterアプリケーションの全テストを実行

統合テスト、エンドツーエンドテスト、パフォーマンステストを統合して実行します。
"""

import unittest
import sys
import time
from pathlib import Path
from io import StringIO

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# テストモジュールのインポート
try:
    from tests.test_integration import TestPDFSplitterIntegration
    from tests.test_e2e import TestPDFSplitterE2E
    integration_available = True
    e2e_available = True
except ImportError as e:
    print(f"警告: 統合テストまたはE2Eテストをインポートできませんでした: {e}")
    integration_available = False
    e2e_available = False

# パフォーマンステストは依存関係の問題で条件付きインポート
try:
    from tests.test_performance import TestPDFSplitterPerformance
    performance_available = True
except ImportError as e:
    print(f"警告: パフォーマンステストをインポートできませんでした: {e}")
    performance_available = False


class TestResult:
    """テスト結果を管理するクラス"""
    
    def __init__(self):
        self.test_suites = {}
        self.total_tests = 0
        self.total_failures = 0
        self.total_errors = 0
        self.total_skipped = 0
        self.execution_time = 0
    
    def add_suite_result(self, suite_name, result):
        """テストスイートの結果を追加"""
        self.test_suites[suite_name] = {
            'tests_run': result.testsRun,
            'failures': len(result.failures),
            'errors': len(result.errors),
            'skipped': len(result.skipped) if hasattr(result, 'skipped') else 0,
            'success': result.wasSuccessful()
        }
        
        self.total_tests += result.testsRun
        self.total_failures += len(result.failures)
        self.total_errors += len(result.errors)
        if hasattr(result, 'skipped'):
            self.total_skipped += len(result.skipped)
    
    def print_summary(self):
        """テスト結果のサマリーを出力"""
        print("\n" + "="*80)
        print("統合・E2E・パフォーマンステスト実行結果サマリー")
        print("="*80)
        
        for suite_name, result in self.test_suites.items():
            status = "✓ 成功" if result['success'] else "✗ 失敗"
            print(f"\n{suite_name}: {status}")
            print(f"  実行: {result['tests_run']} テスト")
            print(f"  失敗: {result['failures']} テスト")
            print(f"  エラー: {result['errors']} テスト")
            print(f"  スキップ: {result['skipped']} テスト")
        
        print(f"\n全体結果:")
        print(f"  総テスト数: {self.total_tests}")
        print(f"  成功: {self.total_tests - self.total_failures - self.total_errors}")
        print(f"  失敗: {self.total_failures}")
        print(f"  エラー: {self.total_errors}")
        print(f"  スキップ: {self.total_skipped}")
        print(f"  実行時間: {self.execution_time:.2f}秒")
        
        success_rate = ((self.total_tests - self.total_failures - self.total_errors) / self.total_tests * 100) if self.total_tests > 0 else 0
        print(f"  成功率: {success_rate:.1f}%")
        
        overall_success = self.total_failures == 0 and self.total_errors == 0
        print(f"\n総合結果: {'✓ 全テスト成功' if overall_success else '✗ テスト失敗あり'}")
        print("="*80)


def create_test_suite():
    """統合テストスイートを作成"""
    suite = unittest.TestSuite()
    
    # 統合テストを追加
    if integration_available:
        integration_suite = unittest.TestLoader().loadTestsFromTestCase(TestPDFSplitterIntegration)
        suite.addTest(integration_suite)
    
    # エンドツーエンドテストを追加
    if e2e_available:
        e2e_suite = unittest.TestLoader().loadTestsFromTestCase(TestPDFSplitterE2E)
        suite.addTest(e2e_suite)
    
    # パフォーマンステストを追加（オプション）
    if performance_available:
        performance_suite = unittest.TestLoader().loadTestsFromTestCase(TestPDFSplitterPerformance)
        suite.addTest(performance_suite)
    
    return suite


def run_integration_tests():
    """統合テストのみを実行"""
    if not integration_available:
        print("統合テストが利用できません")
        return False
    
    print("統合テストを実行中...")
    suite = unittest.TestLoader().loadTestsFromTestCase(TestPDFSplitterIntegration)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


def run_e2e_tests():
    """エンドツーエンドテストのみを実行"""
    if not e2e_available:
        print("エンドツーエンドテストが利用できません")
        return False
    
    print("エンドツーエンドテストを実行中...")
    suite = unittest.TestLoader().loadTestsFromTestCase(TestPDFSplitterE2E)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


def run_performance_tests():
    """パフォーマンステストのみを実行"""
    if not performance_available:
        print("パフォーマンステストが利用できません（psutilライブラリが必要）")
        return False
    
    print("パフォーマンステストを実行中...")
    suite = unittest.TestLoader().loadTestsFromTestCase(TestPDFSplitterPerformance)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


def run_all_tests():
    """全テストを実行"""
    print("全統合・E2E・パフォーマンステストを実行中...")
    start_time = time.time()
    
    test_result = TestResult()
    overall_success = True
    
    # 統合テストの実行
    if integration_available:
        print("\n" + "-"*60)
        print("統合テスト実行中...")
        print("-"*60)
        suite = unittest.TestLoader().loadTestsFromTestCase(TestPDFSplitterIntegration)
        runner = unittest.TextTestRunner(verbosity=1, stream=StringIO())
        result = runner.run(suite)
        test_result.add_suite_result("統合テスト", result)
        if not result.wasSuccessful():
            overall_success = False
            print(f"統合テスト失敗: {len(result.failures)} 失敗, {len(result.errors)} エラー")
        else:
            print("統合テスト成功")
    
    # エンドツーエンドテストの実行
    if e2e_available:
        print("\n" + "-"*60)
        print("エンドツーエンドテスト実行中...")
        print("-"*60)
        suite = unittest.TestLoader().loadTestsFromTestCase(TestPDFSplitterE2E)
        runner = unittest.TextTestRunner(verbosity=1, stream=StringIO())
        result = runner.run(suite)
        test_result.add_suite_result("エンドツーエンドテスト", result)
        if not result.wasSuccessful():
            overall_success = False
            print(f"エンドツーエンドテスト失敗: {len(result.failures)} 失敗, {len(result.errors)} エラー")
        else:
            print("エンドツーエンドテスト成功")
    
    # パフォーマンステストの実行
    if performance_available:
        print("\n" + "-"*60)
        print("パフォーマンステスト実行中...")
        print("-"*60)
        suite = unittest.TestLoader().loadTestsFromTestCase(TestPDFSplitterPerformance)
        runner = unittest.TextTestRunner(verbosity=1, stream=StringIO())
        result = runner.run(suite)
        test_result.add_suite_result("パフォーマンステスト", result)
        if not result.wasSuccessful():
            overall_success = False
            print(f"パフォーマンステスト失敗: {len(result.failures)} 失敗, {len(result.errors)} エラー")
        else:
            print("パフォーマンステスト成功")
    
    test_result.execution_time = time.time() - start_time
    test_result.print_summary()
    
    return overall_success


def run_quick_tests():
    """クイックテスト（統合テストのみ）を実行"""
    print("クイックテスト（統合テストのみ）を実行中...")
    return run_integration_tests()


def run_comprehensive_tests():
    """包括的テスト（全テスト）を実行"""
    print("包括的テスト（全テスト）を実行中...")
    return run_all_tests()


def main():
    """メイン実行関数"""
    print("PDFSplitterアプリケーション - 統合・E2E・パフォーマンステストランナー")
    print("="*80)
    
    # 利用可能なテストの確認
    available_tests = []
    if integration_available:
        available_tests.append("統合テスト")
    if e2e_available:
        available_tests.append("エンドツーエンドテスト")
    if performance_available:
        available_tests.append("パフォーマンステスト")
    
    if not available_tests:
        print("実行可能なテストがありません。依存関係を確認してください。")
        return False
    
    print(f"利用可能なテスト: {', '.join(available_tests)}")
    
    # コマンドライン引数の確認
    if len(sys.argv) > 1:
        test_type = sys.argv[1].lower()
        
        if test_type == "integration":
            return run_integration_tests()
        elif test_type == "e2e":
            return run_e2e_tests()
        elif test_type == "performance":
            return run_performance_tests()
        elif test_type == "quick":
            return run_quick_tests()
        elif test_type == "all":
            return run_all_tests()
        else:
            print(f"不明なテストタイプ: {test_type}")
            print("利用可能なオプション: integration, e2e, performance, quick, all")
            return False
    else:
        # デフォルトは統合テストとE2Eテストのみ実行
        print("デフォルト実行: 統合テストとエンドツーエンドテストを実行")
        start_time = time.time()
        
        success = True
        if integration_available:
            success &= run_integration_tests()
        if e2e_available:
            success &= run_e2e_tests()
        
        execution_time = time.time() - start_time
        print(f"\n実行時間: {execution_time:.2f}秒")
        print(f"結果: {'✓ 成功' if success else '✗ 失敗'}")
        
        return success


if __name__ == '__main__':
    # テストの実行
    success = main()
    sys.exit(0 if success else 1)
