#!/usr/bin/env python3
"""
OCRテスト用デバッグスクリプト

画像ベース分割マーカーPDFから実際に抽出されるテキストを確認し、
OCR処理が正しく動作しているかをデバッグします。
"""

import sys
import os
from pathlib import Path
from pypdf import PdfReader
import re

# プロジェクトのsrcディレクトリをパスに追加
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))
sys.path.insert(0, str(current_dir / "src"))

# 環境変数でPYTHONPATHを設定
os.environ['PYTHONPATH'] = str(current_dir / "src")

# 相対インポートを避けて直接インポート
try:
    from src.ocr.ocr_engine import OCREngine
    from src.pdf.pdf_processor import PDFProcessor
except ImportError:
    print("⚠️  モジュールインポートエラー。main.pyから直接実行することをお勧めします。")
    OCREngine = None
    PDFProcessor = None

def debug_pdf_text_extraction(pdf_path):
    """PDFからのテキスト抽出をデバッグ"""
    print(f"\n=== PDFテキスト抽出デバッグ: {pdf_path.name} ===")
    
    try:
        # pypdfでの直接テキスト抽出
        reader = PdfReader(str(pdf_path))
        print(f"ページ数: {len(reader.pages)}")
        
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            print(f"\nページ {i+1}:")
            print(f"  抽出テキスト長: {len(text)} 文字")
            print(f"  トリム後の長さ: {len(text.strip())} 文字")
            if text.strip():
                print(f"  抽出内容: {repr(text[:200])}")
            else:
                print(f"  抽出内容: (空)")
                
            # OCR対象になるかチェック
            if len(text.strip()) < 10:
                print(f"  → OCR対象ページ (テキスト < 10文字)")
            else:
                print(f"  → 通常テキスト処理 (テキスト >= 10文字)")
                
    except Exception as e:
        print(f"❌ エラー: {e}")

def test_ocr_engine(pdf_path):
    """OCRエンジンのテスト"""
    print(f"\n=== OCRエンジンテスト: {pdf_path.name} ===")
    
    try:
        ocr_engine = OCREngine()
        
        reader = PdfReader(str(pdf_path))
        for page_num in range(len(reader.pages)):
            print(f"\nページ {page_num + 1} OCR処理:")
            try:
                ocr_result = ocr_engine.extract_text_from_pdf_page(pdf_path, page_num)
                print(f"  OCR結果長: {len(ocr_result.text)} 文字")
                print(f"  OCR成功: {ocr_result.success}")
                if ocr_result.text.strip():
                    print(f"  OCR内容: {repr(ocr_result.text[:200])}")
                    
                    # 分割マーカーパターンをチェック
                    pattern = re.compile(r"@分割区切りページ:(.+)")
                    match = pattern.search(ocr_result.text)
                    if match:
                        print(f"  ✅ 分割マーカー発見: {match.group(1)}")
                    else:
                        print(f"  ❌ 分割マーカーなし")
                else:
                    print(f"  OCR結果: (空)")
                    
                if ocr_result.error_message:
                    print(f"  ⚠️  OCRエラーメッセージ: {ocr_result.error_message}")
                    
            except Exception as e:
                print(f"  ❌ OCRエラー: {e}")
                
    except Exception as e:
        print(f"❌ OCRエンジン初期化エラー: {e}")

def test_pdf_processor_integration(pdf_path):
    """PDFプロセッサーとの統合テスト"""
    print(f"\n=== PDFプロセッサー統合テスト: {pdf_path.name} ===")
    
    try:
        processor = PDFProcessor(pdf_path)
        ocr_engine = OCREngine()
        
        # パターン設定
        split_pattern = r"@分割区切りページ:(.+)"
        
        # 分割マーカー検索
        markers = processor._find_markers_with_ocr(split_pattern, ocr_engine)
        
        print(f"検出された分割マーカー数: {len(markers)}")
        for page_num, filename in markers:
            print(f"  ページ {page_num}: {filename}")
            
    except Exception as e:
        print(f"❌ 統合テストエラー: {e}")

def main():
    """メイン処理"""
    input_dir = Path("C:/Temp/INPUT")
    
    # OCRテスト用PDFファイルを特定
    ocr_test_files = [
        "ocr_image_split_test.pdf",
        "ocr_noisy_split_test.pdf", 
        "ocr_lowres_split_test.pdf",
        "ocr_handwritten_split_test.pdf"
    ]
    
    print("OCRテスト用PDFデバッグ開始...")
    print("=" * 60)
    
    for filename in ocr_test_files:
        pdf_path = input_dir / filename
        if pdf_path.exists():
            debug_pdf_text_extraction(pdf_path)
            test_ocr_engine(pdf_path)
            test_pdf_processor_integration(pdf_path)
            print("\n" + "=" * 60)
        else:
            print(f"⚠️  ファイルが見つかりません: {pdf_path}")
    
    print("\nデバッグ完了")

if __name__ == "__main__":
    main()
