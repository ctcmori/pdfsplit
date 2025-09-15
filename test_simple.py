#!/usr/bin/env python3
"""
PDF分割アプリケーションの簡単なテスト
"""

import sys
from pathlib import Path

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    from src.service.pdf_splitter_service import PDFSplitterService
    
    print("PDF分割サービスの初期化テスト...")
    
    # サービスの初期化
    service = PDFSplitterService()
    print("✅ サービス初期化成功")
    
    # 入力フォルダのPDFファイルを取得
    input_folder = Path("C:/Temp/INPUT")
    pdf_files = list(input_folder.glob("*.pdf"))
    
    print(f"\n📂 入力フォルダ内のPDFファイル: {len(pdf_files)}個")
    for pdf_file in pdf_files:
        print(f"  - {pdf_file.name}")
    
    if pdf_files:
        # 英語版の基本分割テストファイルを優先的にテスト
        test_file = None
        for pdf_file in pdf_files:
            if "english" in pdf_file.name:
                test_file = pdf_file
                break
        
        if not test_file:
            # 基本分割テストファイルを次に優先
            for pdf_file in pdf_files:
                if "基本分割" in pdf_file.name:
                    test_file = pdf_file
                    break
        
        if not test_file:
            test_file = pdf_files[0]
        
        print(f"\n🔍 テストファイル: {test_file.name}")
        
        # 単一ファイルの処理テスト
        result = service.process_pdf(test_file)
        
        print(f"📊 処理結果:")
        print(f"  - ステータス: {result.status}")
        print(f"  - 成功: {result.is_success}")
        print(f"  - 分割数: {result.split_count}")
        print(f"  - エラー: {result.errors}")
        print(f"  - 警告: {result.warnings}")
        print(f"  - 総ページ数: {result.total_pages}")
        print(f"  - 分割ファイル: {result.split_files}")
        print(f"  - 処理時間: {result.processing_time:.3f}秒")
        
except Exception as e:
    print(f"❌ エラー: {e}")
    import traceback
    traceback.print_exc()
