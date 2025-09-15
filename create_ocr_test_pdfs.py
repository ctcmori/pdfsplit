#!/usr/bin/env python3
"""
OCRテスト用PDF作成スクリプト

テキストが埋め込まれていない、画像ベースの分割マーカーを含むPDFを作成します。
これによりOCR機能の実際のテストが可能になります。

作成されるPDFの種類:
1. 画像ベース分割マーカーPDF - スキャン文書風
2. 手書き風分割マーカーPDF - 手書き文字風
3. 低解像度PDF - OCR精度テスト用
4. ノイズ付きPDF - ノイズ耐性テスト用
"""

import os
import sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import black, white, gray
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import tempfile

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("⚠️  PIL(Pillow)が利用できません。画像ベースPDF生成機能が制限されます。")

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    print("⚠️  NumPyが利用できません。一部の画像処理機能が制限されます。")

def register_japanese_font():
    """日本語フォントを登録"""
    try:
        # Windows環境でのMSゴシック
        font_path = "C:/Windows/Fonts/msgothic.ttc"
        if Path(font_path).exists():
            pdfmetrics.registerFont(TTFont('MSGothic', font_path))
            print(f"✅ 日本語フォント登録成功: {font_path}")
            return True
    except Exception as e:
        print(f"❌ 日本語フォント登録エラー: {e}")
    
    # フォールバック
    try:
        pdfmetrics.registerFont(TTFont('MSGothic', 'msgothic.ttc'))
        print("✅ 日本語フォント登録成功: システムフォント")
        return True
    except:
        print("⚠️  日本語フォント登録失敗、デフォルトフォントを使用")
        return False

def create_text_image(text, width=800, height=200, font_size=48):
    """テキストを画像として生成（OCRテスト用）"""
    if not PIL_AVAILABLE:
        return None
        
    # 白背景の画像を作成
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    try:
        # システムフォントを試行
        font = ImageFont.truetype("arial.ttf", font_size)
    except:
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", font_size)
        except:
            # デフォルトフォントを使用
            font = ImageFont.load_default()
    
    # テキストのサイズを取得
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    # 中央に配置
    x = (width - text_width) // 2
    y = (height - text_height) // 2
    
    # テキストを描画
    draw.text((x, y), text, fill='black', font=font)
    
    return img

def add_noise_to_image(img, noise_level=0.1):
    """画像にノイズを追加"""
    if not NUMPY_AVAILABLE or not PIL_AVAILABLE:
        return img
        
    img_array = np.array(img)
    noise = np.random.randint(0, int(255 * noise_level), img_array.shape)
    noisy_array = np.clip(img_array.astype(np.int16) + noise - int(255 * noise_level / 2), 0, 255).astype(np.uint8)
    return Image.fromarray(noisy_array)

def create_image_based_split_pdf():
    """画像ベースの分割マーカーを含むPDFを作成"""
    output_dir = Path("C:/Temp/INPUT")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    filename = output_dir / "ocr_image_split_test.pdf"
    
    c = canvas.Canvas(str(filename), pagesize=A4)
    width, height = A4
    
    print(f"画像ベース分割マーカーPDFを {output_dir} に生成中...")
    
    # ページ1: 通常コンテンツ
    c.drawString(50, height - 50, "OCR Test Document - Page 1")
    c.drawString(50, height - 100, "This is regular text content before split marker.")
    c.drawString(50, height - 130, "これは分割マーカーより前の通常テキストです。")
    
    # 画像ベースの分割マーカーを作成して挿入
    if PIL_AVAILABLE:
        marker_text = "@分割区切りページ:OCRテストセクション"
        marker_img = create_text_image(marker_text, 600, 100)
        
        if marker_img:
            # 一時ファイルに保存
            import tempfile
            tmp_fd, tmp_path = tempfile.mkstemp(suffix='.png')
            try:
                os.close(tmp_fd)  # ファイルディスクリプタを閉じる
                marker_img.save(tmp_path, 'PNG')
                
                # PDFに画像として挿入
                c.drawImage(tmp_path, 50, height - 250, width=400, height=50)
            finally:
                # 一時ファイルを削除
                try:
                    os.unlink(tmp_path)
                except:
                    pass
    else:
        # PIL未使用時は通常テキスト
        c.drawString(50, height - 200, "@分割区切りページ:OCRテストセクション")
    
    c.showPage()
    
    # ページ2: OCRテストセクション
    c.drawString(50, height - 50, "OCR Test Section - Page 1")
    c.drawString(50, height - 100, "This content should be extracted into OCRテストセクション.pdf")
    c.drawString(50, height - 130, "このコンテンツはOCRテストセクション.pdfに抽出されるべきです。")
    c.showPage()
    
    # ページ3: OCRテストセクション続き
    c.drawString(50, height - 50, "OCR Test Section - Page 2")
    c.drawString(50, height - 100, "Second page of the OCR test section.")
    c.drawString(50, height - 130, "OCRテストセクションの2ページ目です。")
    c.showPage()
    
    c.save()
    print(f"✅ 生成完了: {filename.name}")
    return filename

def create_noisy_split_pdf():
    """ノイズ付き画像ベース分割マーカーPDFを作成"""
    output_dir = Path("C:/Temp/INPUT")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    filename = output_dir / "ocr_noisy_split_test.pdf"
    
    c = canvas.Canvas(str(filename), pagesize=A4)
    width, height = A4
    
    print(f"ノイズ付き分割マーカーPDFを {output_dir} に生成中...")
    
    # ページ1: 通常コンテンツ
    c.drawString(50, height - 50, "Noisy OCR Test Document - Page 1")
    c.drawString(50, height - 100, "This document tests OCR with noisy images.")
    c.drawString(50, height - 130, "このドキュメントはノイズ付き画像でOCRをテストします。")
    
    # ノイズ付き画像ベースの分割マーカーを作成
    if PIL_AVAILABLE and NUMPY_AVAILABLE:
        marker_text = "@分割区切りページ:ノイズテストセクション"
        marker_img = create_text_image(marker_text, 600, 100)
        
        if marker_img:
            # ノイズを追加
            noisy_img = add_noise_to_image(marker_img, 0.15)
            
            # 一時ファイルに保存
            tmp_fd, tmp_path = tempfile.mkstemp(suffix='.png')
            try:
                os.close(tmp_fd)
                noisy_img.save(tmp_path, 'PNG')
                
                # PDFに画像として挿入
                c.drawImage(tmp_path, 50, height - 250, width=400, height=50)
            finally:
                # 一時ファイルを削除
                try:
                    os.unlink(tmp_path)
                except:
                    pass
    else:
        # フォールバック
        c.drawString(50, height - 200, "@分割区切りページ:ノイズテストセクション")
    
    c.showPage()
    
    # ページ2: ノイズテストセクション
    c.drawString(50, height - 50, "Noisy Test Section")
    c.drawString(50, height - 100, "This is content with noisy split marker.")
    c.drawString(50, height - 130, "ノイズ付き分割マーカーを持つコンテンツです。")
    c.showPage()
    
    c.save()
    print(f"✅ 生成完了: {filename.name}")
    return filename

def create_low_resolution_split_pdf():
    """低解像度画像ベース分割マーカーPDFを作成"""
    output_dir = Path("C:/Temp/INPUT")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    filename = output_dir / "ocr_lowres_split_test.pdf"
    
    c = canvas.Canvas(str(filename), pagesize=A4)
    width, height = A4
    
    print(f"低解像度分割マーカーPDFを {output_dir} に生成中...")
    
    # ページ1: 通常コンテンツ
    c.drawString(50, height - 50, "Low Resolution OCR Test - Page 1")
    c.drawString(50, height - 100, "Testing OCR with low resolution images.")
    c.drawString(50, height - 130, "低解像度画像でのOCRテストです。")
    
    # 低解像度画像ベースの分割マーカーを作成
    if PIL_AVAILABLE:
        marker_text = "@分割区切りページ:低解像度セクション"
        marker_img = create_text_image(marker_text, 300, 50, 24)  # 小さいサイズ
        
        if marker_img:
            # 解像度を下げる
            small_img = marker_img.resize((150, 25), Image.NEAREST)
            lowres_img = small_img.resize((400, 50), Image.NEAREST)
            
            # 一時ファイルに保存
            tmp_fd, tmp_path = tempfile.mkstemp(suffix='.png')
            try:
                os.close(tmp_fd)
                lowres_img.save(tmp_path, 'PNG')
                
                # PDFに画像として挿入
                c.drawImage(tmp_path, 50, height - 250, width=400, height=50)
            finally:
                # 一時ファイルを削除
                try:
                    os.unlink(tmp_path)
                except:
                    pass
    else:
        # フォールバック
        c.drawString(50, height - 200, "@分割区切りページ:低解像度セクション")
    
    c.showPage()
    
    # ページ2: 低解像度セクション
    c.drawString(50, height - 50, "Low Resolution Test Section")
    c.drawString(50, height - 100, "Content extracted from low resolution marker.")
    c.drawString(50, height - 130, "低解像度マーカーから抽出されたコンテンツ。")
    c.showPage()
    
    c.save()
    print(f"✅ 生成完了: {filename.name}")
    return filename

def create_handwritten_style_split_pdf():
    """手書き風分割マーカーPDFを作成"""
    output_dir = Path("C:/Temp/INPUT")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    filename = output_dir / "ocr_handwritten_split_test.pdf"
    
    c = canvas.Canvas(str(filename), pagesize=A4)
    width, height = A4
    
    print(f"手書き風分割マーカーPDFを {output_dir} に生成中...")
    
    # ページ1: 通常コンテンツ
    c.drawString(50, height - 50, "Handwritten Style OCR Test")
    c.drawString(50, height - 100, "Testing OCR with handwritten-style markers.")
    c.drawString(50, height - 130, "手書き風マーカーでのOCRテストです。")
    
    # 手書き風画像を作成（PIL使用時）
    if PIL_AVAILABLE:
        marker_text = "@分割区切りページ:手書きセクション"
        marker_img = create_text_image(marker_text, 600, 100, 36)
        
        if marker_img:
            # 手書き風効果を追加（ぼかし + 軽いノイズ）
            blurred = marker_img.filter(ImageFilter.GaussianBlur(0.5))
            if NUMPY_AVAILABLE:
                handwritten_img = add_noise_to_image(blurred, 0.05)
            else:
                handwritten_img = blurred
            
            # 一時ファイルに保存
            tmp_fd, tmp_path = tempfile.mkstemp(suffix='.png')
            try:
                os.close(tmp_fd)
                handwritten_img.save(tmp_path, 'PNG')
                
                # PDFに画像として挿入
                c.drawImage(tmp_path, 50, height - 250, width=400, height=50)
            finally:
                # 一時ファイルを削除
                try:
                    os.unlink(tmp_path)
                except:
                    pass
    else:
        # フォールバック
        c.drawString(50, height - 200, "@分割区切りページ:手書きセクション")
    
    c.showPage()
    
    # ページ2: 手書きセクション
    c.drawString(50, height - 50, "Handwritten Test Section")
    c.drawString(50, height - 100, "Content from handwritten-style marker.")
    c.drawString(50, height - 130, "手書き風マーカーからのコンテンツ。")
    c.showPage()
    
    c.save()
    print(f"✅ 生成完了: {filename.name}")
    return filename

def main():
    """メイン処理"""
    print("OCRテスト用PDFファイル生成開始...")
    print("=" * 50)
    
    # 日本語フォント登録
    register_japanese_font()
    
    if not PIL_AVAILABLE:
        print("⚠️  注意: PILが利用できないため、画像ベース機能が制限されます。")
        print("   pip install Pillow でインストールしてください。")
    
    if not NUMPY_AVAILABLE:
        print("⚠️  注意: NumPyが利用できないため、ノイズ処理が制限されます。")
        print("   pip install numpy でインストールしてください。")
    
    print()
    
    # 各種OCRテストPDFを作成
    created_files = []
    
    try:
        # 1. 画像ベース分割マーカーPDF
        file1 = create_image_based_split_pdf()
        created_files.append(file1)
        
        # 2. ノイズ付きPDF
        file2 = create_noisy_split_pdf()
        created_files.append(file2)
        
        # 3. 低解像度PDF
        file3 = create_low_resolution_split_pdf()
        created_files.append(file3)
        
        # 4. 手書き風PDF
        file4 = create_handwritten_style_split_pdf()
        created_files.append(file4)
        
        print()
        print("=" * 50)
        print("✅ すべてのOCRテストファイル生成が完了しました！")
        print()
        print("作成されたファイル:")
        for i, file_path in enumerate(created_files, 1):
            print(f"  {i}. {file_path.name}")
        
        print()
        print("これらのファイルで以下をテストできます:")
        print("1. 画像ベース分割マーカーの認識精度")
        print("2. ノイズ耐性のテスト")
        print("3. 低解像度画像での認識能力")
        print("4. 手書き風テキストの認識")
        print()
        print("OCR機能をテストするには: python main.py -v")
        
    except Exception as e:
        print(f"❌ エラーが発生しました: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
