"""
PDF分割アプリケーション テストスイート

このモジュールには、PDF分割アプリケーションの全コンポーネントの
単体テストと統合テストが含まれます。

テスト実行方法:
    # 全テストの実行
    pytest tests/
    
    # 特定のテストファイルの実行
    pytest tests/test_config_manager.py
    
    # カバレッジ付きテスト実行
    pytest --cov=src tests/
    
    # 詳細出力でテスト実行
    pytest -v tests/

テスト構成:
    - test_config_manager.py: 設定管理のテスト
    - test_file_manager.py: ファイル管理のテスト
    - test_logger_manager.py: ログ管理のテスト
    - test_pdf_processor.py: PDF処理のテスト
    - test_ocr_engine.py: OCR処理のテスト
    - test_pdf_splitter_service.py: サービス統合のテスト
    - test_integration.py: 統合テスト
    - conftest.py: テスト共通設定

Author: PDF分割アプリケーション開発チーム
Created: 2024
"""
