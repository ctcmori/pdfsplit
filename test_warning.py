"""
警告機能テスト用スクリプト

最初の分割マーカー前にページがある場合の警告機能をテストします。
"""

import sys
from pathlib import Path

# プロジェクトのルートディレクトリをパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.service.pdf_splitter_service import PDFSplitterService
from src.config.config_manager import ConfigManager

def test_warning_functionality():
    """警告機能のテストを実行"""
    print("警告機能テスト開始...")
    
    try:
        # サービスの初期化
        service = PDFSplitterService()
        print("✅ サービス初期化成功")
        
        # 警告テスト用ファイルを処理
        input_file = Path("C:/Temp/INPUT/warning_test.pdf")
        
        if not input_file.exists():
            print(f"❌ テストファイルが見つかりません: {input_file}")
            return
        
        print(f"🔍 テストファイル: {input_file.name}")
        
        # PDF分割処理を実行
        result = service.process_pdf(str(input_file))
        
        print("\n📊 処理結果:")
        print(f"  - ステータス: {result.status}")
        print(f"  - 成功: {result.is_success}")
        print(f"  - 分割数: {result.split_count}")
        print(f"  - エラー: {result.errors}")
        print(f"  - 警告: {result.warnings}")
        print(f"  - 総ページ数: {result.total_pages}")
        print(f"  - 分割ファイル: {result.split_files}")
        print(f"  - 処理時間: {result.processing_time:.3f}秒")
        
        # 出力ファイルの確認
        output_dir = Path("C:/Temp/OUTPUT")
        output_files = list(output_dir.glob("*.pdf"))
        
        print(f"\n📂 出力ファイル: {len(output_files)}個")
        for file in output_files:
            print(f"  - {file.name} ({file.stat().st_size} bytes)")
        
    except Exception as e:
        print(f"❌ エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_warning_functionality()
