"""
警告テスト用PDFファイル作成スクリプト

最初の分割マーカー前にページがある場合の動作をテストするためのPDFファイルを作成します。
"""

import sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, PageBreak, Spacer
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def register_japanese_font():
    """日本語フォントを登録"""
    try:
        # Windows標準フォントを試行
        font_paths = [
            "C:/Windows/Fonts/msgothic.ttc",
            "C:/Windows/Fonts/YuGothM.ttc", 
            "C:/Windows/Fonts/meiryo.ttc"
        ]
        
        font_name = None
        for font_path in font_paths:
            if Path(font_path).exists():
                try:
                    pdfmetrics.registerFont(TTFont('JapaneseFont', font_path))
                    font_name = 'JapaneseFont'
                    print(f"✅ 日本語フォント登録成功: {font_path}")
                    break
                except Exception as e:
                    print(f"⚠️  フォント登録失敗 {font_path}: {e}")
                    continue
        
        if not font_name:
            print("⚠️  日本語フォントが見つかりません。デフォルトフォントを使用します。")
            font_name = 'Helvetica'
            
        return font_name
        
    except Exception as e:
        print(f"⚠️  フォント登録エラー: {e}")
        return 'Helvetica'

def create_warning_test_pdf():
    """警告テスト用PDFファイルを作成"""
    # 出力ディレクトリの設定
    output_dir = Path("C:/Temp/INPUT")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"警告テスト用PDFファイルを {output_dir} に生成中...")
    
    # 日本語フォントの登録
    font_name = register_japanese_font()
    
    # スタイルの定義
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Title'],
        fontSize=16,
        spaceAfter=20,
        alignment=TA_CENTER,
        fontName=font_name
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=12,
        alignment=TA_LEFT,
        fontName=font_name
    )
    
    marker_style = ParagraphStyle(
        'CustomMarker',
        parent=styles['Normal'],
        fontSize=14,
        spaceAfter=12,
        alignment=TA_CENTER,
        textColor='red',
        fontName=font_name
    )
    
    # 警告テスト用PDFファイルを作成
    filename = output_dir / "warning_test.pdf"
    doc = SimpleDocTemplate(str(filename), pagesize=A4)
    
    story = []
    
    # ページ1（分割マーカー前の警告対象ページ）
    story.append(Paragraph("警告テスト文書", title_style))
    story.append(Paragraph("このページは最初の分割マーカーより前にあります。", normal_style))
    story.append(Paragraph("このページは警告ファイルとして出力される予定です。", normal_style))
    story.append(Paragraph("Warning Test Document - Page before first split marker", normal_style))
    
    story.append(PageBreak())
    
    # ページ2（分割マーカー前の警告対象ページ）
    story.append(Paragraph("2ページ目（警告対象）", title_style))
    story.append(Paragraph("このページも最初の分割マーカーより前にあります。", normal_style))
    story.append(Paragraph("警告ファイルに含まれる2ページ目です。", normal_style))
    story.append(Paragraph("Page 2 - Also before first split marker", normal_style))
    
    story.append(PageBreak())
    
    # ページ3（最初の分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:FirstSection", marker_style))
    
    story.append(PageBreak())
    
    # ページ4（分割後の新しい文書）
    story.append(Paragraph("分割後の文書開始", title_style))
    story.append(Paragraph("これは分割マーカー後の最初のページです。", normal_style))
    story.append(Paragraph("FirstSection.pdfとして出力される予定です。", normal_style))
    story.append(Paragraph("First section content after split marker", normal_style))
    
    story.append(PageBreak())
    
    # ページ5（分割後の文書の続き）
    story.append(Paragraph("分割後の文書2ページ目", title_style))
    story.append(Paragraph("FirstSectionの2ページ目です。", normal_style))
    story.append(Paragraph("この文書は2ページ構成になります。", normal_style))
    story.append(Paragraph("Second page of FirstSection", normal_style))
    
    doc.build(story)
    print(f"✅ 生成完了: {filename.name}")
    print(f"📄 構成:")
    print(f"  - ページ1-2: 分割マーカー前（警告対象）")
    print(f"  - ページ3: 分割マーカー（@分割区切りページ:FirstSection）")
    print(f"  - ページ4-5: 分割後の文書")

if __name__ == "__main__":
    create_warning_test_pdf()
