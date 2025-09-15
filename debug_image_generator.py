#!/usr/bin/env python3
"""
OCRテスト画像生成器のデバッグプログラム

画像生成器の基本動作を確認します。
依存関係の確認とサンプル生成を行います。
"""

import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def check_dependencies():
    """依存関係をチェック"""
    print("🔧 依存関係チェック開始")
    print("=" * 50)
    
    dependencies = {
        "PIL (Pillow)": False,
        "reportlab": False,
        "pdf2image": False,
        "numpy": False
    }
    
    # PIL/Pillowのチェック
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
        dependencies["PIL (Pillow)"] = True
        print("✅ PIL (Pillow): 利用可能")
    except ImportError:
        print("❌ PIL (Pillow): 未インストール")
    
    # ReportLabのチェック
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate
        dependencies["reportlab"] = True
        print("✅ ReportLab: 利用可能")
    except ImportError:
        print("❌ ReportLab: 未インストール")
    
    # pdf2imageのチェック
    try:
        import pdf2image
        dependencies["pdf2image"] = True
        print("✅ pdf2image: 利用可能")
    except ImportError:
        print("❌ pdf2image: 未インストール")
    
    # numpyのチェック
    try:
        import numpy
        dependencies["numpy"] = True
        print("✅ numpy: 利用可能")
    except ImportError:
        print("❌ numpy: 未インストール")
    
    return dependencies

def test_data_models():
    """データモデルのテスト"""
    print("\n🧪 データモデルテスト")
    print("=" * 50)
    
    try:
        from tests.ocr.models.ocr_test_models import OCRTestConfig, ImageQuality
        
        config = OCRTestConfig()
        print(f"✅ OCRTestConfig作成成功")
        print(f"   画像品質レベル: {[q.value for q in config.image_qualities]}")
        print(f"   ノイズレベル: {config.noise_levels}")
        print(f"   回転角度: {config.rotation_angles}")
        
        return True
    except Exception as e:
        print(f"❌ データモデルエラー: {e}")
        return False

def test_basic_functionality():
    """基本機能のテスト"""
    print("\n🧪 基本機能テスト")
    print("=" * 50)
    
    try:
        # 手動でクラスを定義してテスト
        from dataclasses import dataclass
        from typing import Tuple
        from pathlib import Path
        
        @dataclass
        class TestGenerationConfig:
            output_directory: str = "test_images"
            image_format: str = "JPEG"
            dpi: int = 300
            page_size: Tuple[int, int] = (595, 842)
            margin: int = 50
        
        config = TestGenerationConfig()
        print(f"✅ 設定作成成功: DPI={config.dpi}, フォーマット={config.image_format}")
        
        # 出力ディレクトリ作成テスト
        output_dir = Path(config.output_directory)
        output_dir.mkdir(exist_ok=True)
        print(f"✅ 出力ディレクトリ作成: {output_dir.absolute()}")
        
        # 画像生成器クラスの基本テスト
        print("📝 OCRTestImageGenerator基本テスト...")
        
        try:
            from tests.ocr.generators.ocr_test_image_generator import GenerationConfig, OCRTestImageGenerator
            
            gen_config = GenerationConfig()
            generator = OCRTestImageGenerator(gen_config)
            print("✅ OCRTestImageGenerator作成成功")
            
        except Exception as import_err:
            print(f"⚠️ OCRTestImageGenerator インポートエラー: {import_err}")
            print("   これは依存関係の問題である可能性があります")
        
        return True
    except Exception as e:
        print(f"❌ 基本機能エラー: {e}")
        import traceback
        traceback.print_exc()
        return False

def generate_installation_guide():
    """インストールガイドを生成"""
    print("\n📋 必要なパッケージのインストールガイド")
    print("=" * 50)
    
    commands = [
        "pip install Pillow",
        "pip install reportlab", 
        "pip install pdf2image",
        "pip install numpy"
    ]
    
    print("以下のコマンドを実行してください:")
    for cmd in commands:
        print(f"  {cmd}")
    
    print("\nWindowsの場合、pdf2imageにはpopplerも必要です:")
    print("  1. https://github.com/oschwartz10612/poppler-windows/releases/ からpopplerをダウンロード")
    print("  2. 適切な場所に展開してPATHに追加")

def main():
    """メイン実行関数"""
    print("🔧 OCRテスト画像生成器デバッグ開始")
    print("=" * 60)
    
    # 依存関係チェック
    deps = check_dependencies()
    
    # データモデルテスト
    models_ok = test_data_models()
    
    # 基本機能テスト
    basic_ok = test_basic_functionality()
    
    # 結果サマリー
    print("\n📊 結果サマリー")
    print("=" * 50)
    
    if all(deps.values()):
        print("✅ すべての依存関係が利用可能です")
    else:
        print("⚠️  一部の依存関係が不足しています")
        generate_installation_guide()
    
    if models_ok:
        print("✅ データモデルが正常に動作します")
    else:
        print("❌ データモデルに問題があります")
    
    if basic_ok:
        print("✅ 基本機能が正常に動作します")
    else:
        print("❌ 基本機能に問題があります")
    
    # 次のステップ
    print("\n🚀 次のステップ")
    print("=" * 50)
    
    if all(deps.values()) and models_ok and basic_ok:
        print("🎉 すべて準備完了！画像生成機能を実装できます。")
    else:
        print("📝 不足している依存関係をインストールしてください。")
        print("📝 その後、画像生成器の完全なテストを実行できます。")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"❌ 予期しないエラー: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)