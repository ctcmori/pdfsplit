#!/usr/bin/env python3
"""
OCRテスト画像生成器の実機テスト

実際に画像を生成してOCRテスト画像生成器の動作を確認します。
"""

import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_pdf_generation():
    """PDFファイル生成のテスト"""
    print("🔧 PDF生成テスト開始")
    print("=" * 50)
    
    try:
        from tests.ocr.generators.ocr_test_image_generator import OCRTestImageGenerator, GenerationConfig
        
        # 設定作成
        config = GenerationConfig(
            output_directory="test_sample_images",
            dpi=150  # テスト用に解像度を下げる
        )
        
        # 生成器作成
        generator = OCRTestImageGenerator(config)
        print("✅ 画像生成器作成成功")
        
        # 1. クリーンスキャンPDF生成
        print("\n📄 クリーンスキャンPDF生成中...")
        clean_pdf = generator.generate_clean_scan_pdf("test_clean.pdf", num_pages=1)
        print(f"✅ クリーンスキャンPDF生成完了: {clean_pdf}")
        
        # 2. ノイズ含有PDF生成
        print("\n📄 ノイズ含有PDF生成中...")
        noisy_pdf = generator.generate_noisy_scan_pdf("test_noisy.pdf", noise_level=0.05, num_pages=1)
        print(f"✅ ノイズ含有PDF生成完了: {noisy_pdf}")
        
        # 3. 低解像度PDF生成
        print("\n📄 低解像度PDF生成中...")
        low_res_pdf = generator.generate_low_resolution_pdf("test_lowres.pdf", target_dpi=72, num_pages=1)
        print(f"✅ 低解像度PDF生成完了: {low_res_pdf}")
        
        # 4. 回転PDF生成
        print("\n📄 回転PDF生成中...")
        rotated_pdf = generator.generate_rotated_pdf("test_rotated.pdf", rotation_angle=10, num_pages=1)
        print(f"✅ 回転PDF生成完了: {rotated_pdf}")
        
        # 5. 手書きスタイルPDF生成
        print("\n📄 手書きスタイルPDF生成中...")
        handwritten_pdf = generator.generate_handwritten_style_pdf("test_handwritten.pdf", num_pages=1)
        print(f"✅ 手書きスタイルPDF生成完了: {handwritten_pdf}")
        
        # ファイルサイズチェック
        print("\n📊 生成ファイル情報")
        print("-" * 30)
        
        generated_files = [clean_pdf, noisy_pdf, low_res_pdf, rotated_pdf, handwritten_pdf]
        total_size = 0
        
        for pdf_file in generated_files:
            if pdf_file.exists():
                size_kb = pdf_file.stat().st_size / 1024
                total_size += size_kb
                print(f"📄 {pdf_file.name}: {size_kb:.1f} KB")
            else:
                print(f"❌ {pdf_file.name}: ファイルが見つかりません")
        
        print(f"\n📊 合計サイズ: {total_size:.1f} KB")
        
        return True
        
    except Exception as e:
        print(f"❌ PDF生成エラー: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_suite_generation():
    """テストスイート生成のテスト"""
    print("\n🧪 テストスイート生成テスト")
    print("=" * 50)
    
    try:
        from tests.ocr.generators.ocr_test_image_generator import OCRTestImageGenerator, GenerationConfig, generate_basic_test_set
        from tests.ocr.models.ocr_test_models import OCRTestConfig, ImageQuality
        
        # 基本テストセット生成
        print("📦 基本テストセット生成中...")
        test_files = generate_basic_test_set("basic_test_set")
        
        print("✅ 基本テストセット生成完了:")
        for test_type, file_path in test_files.items():
            if file_path.exists():
                size_kb = file_path.stat().st_size / 1024
                print(f"   📄 {test_type}: {file_path.name} ({size_kb:.1f} KB)")
            else:
                print(f"   ❌ {test_type}: ファイル生成失敗")
        
        return True
        
    except Exception as e:
        print(f"❌ テストスイート生成エラー: {e}")
        import traceback
        traceback.print_exc()
        return False

def cleanup_test_files():
    """テストファイルのクリーンアップ"""
    print("\n🧹 テストファイルクリーンアップ")
    print("=" * 50)
    
    try:
        test_dirs = ["test_sample_images", "basic_test_set", "test_images"]
        
        for test_dir in test_dirs:
            test_path = Path(test_dir)
            if test_path.exists():
                # PDFファイルを削除
                pdf_files = list(test_path.glob("*.pdf"))
                for pdf_file in pdf_files:
                    pdf_file.unlink()
                    print(f"🗑️ 削除: {pdf_file}")
                
                # ディレクトリが空なら削除
                try:
                    test_path.rmdir()
                    print(f"📁 ディレクトリ削除: {test_path}")
                except OSError:
                    print(f"📁 ディレクトリは空ではありません: {test_path}")
        
        print("✅ クリーンアップ完了")
        
    except Exception as e:
        print(f"⚠️ クリーンアップエラー: {e}")

def main():
    """メイン実行関数"""
    print("🔧 OCRテスト画像生成器実機テスト開始")
    print("=" * 60)
    
    # PDF生成テスト
    pdf_ok = test_pdf_generation()
    
    # テストスイート生成テスト
    suite_ok = test_suite_generation()
    
    # 結果サマリー
    print("\n📊 実機テスト結果")
    print("=" * 50)
    
    if pdf_ok:
        print("✅ PDF生成機能: 正常動作")
    else:
        print("❌ PDF生成機能: エラーあり")
    
    if suite_ok:
        print("✅ テストスイート生成: 正常動作")
    else:
        print("❌ テストスイート生成: エラーあり")
    
    if pdf_ok and suite_ok:
        print("\n🎉 OCRテスト画像生成器が正常に動作しています！")
    else:
        print("\n⚠️ 一部の機能でエラーが発生しました")
    
    # クリーンアップの確認
    print("\n🧹 テストファイルをクリーンアップしますか？")
    response = input("y/n: ").lower().strip()
    if response in ['y', 'yes']:
        cleanup_test_files()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n⚡ テスト中断されました")
    except Exception as e:
        print(f"❌ 予期しないエラー: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)