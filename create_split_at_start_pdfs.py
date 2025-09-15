"""
先頭に区切り文字があるPDFファイル作成スクリプト

最初のページから分割マーカーが存在する場合の動作をテストするためのPDFファイルを作成します。
このケースでは警告ファイルが生成されないことを確認します。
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

def create_split_at_start_pdf():
    """先頭に分割マーカーがあるPDFファイルを作成"""
    # 出力ディレクトリの設定
    output_dir = Path("C:/Temp/INPUT")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"先頭分割マーカー付きPDFファイルを {output_dir} に生成中...")
    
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
    
    # 先頭分割マーカー付きPDFファイルを作成
    filename = output_dir / "split_at_start_test.pdf"
    doc = SimpleDocTemplate(str(filename), pagesize=A4)
    
    story = []
    
    # ページ1（最初のページに分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:即座分割セクション", marker_style))
    
    story.append(PageBreak())
    
    # ページ2（分割後の新しい文書の開始）
    story.append(Paragraph("即座分割テスト文書", title_style))
    story.append(Paragraph("このページは1ページ目の分割マーカーによって分割された文書です。", normal_style))
    story.append(Paragraph("先頭に分割マーカーがある場合、警告ファイルは生成されません。", normal_style))
    story.append(Paragraph("Split at start test - No warning file should be generated", normal_style))
    
    story.append(PageBreak())
    
    # ページ3（分割後の文書の2ページ目）
    story.append(Paragraph("分割後文書の2ページ目", title_style))
    story.append(Paragraph("これは即座分割セクションの2ページ目です。", normal_style))
    story.append(Paragraph("このファイルは警告なしで処理される予定です。", normal_style))
    story.append(Paragraph("Second page of immediate split section", normal_style))
    
    story.append(PageBreak())
    
    # ページ4（2つ目の分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:第2セクション", marker_style))
    
    story.append(PageBreak())
    
    # ページ5（2つ目の分割後文書）
    story.append(Paragraph("第2セクション", title_style))
    story.append(Paragraph("これは2つ目の分割マーカーによる新しいセクションです。", normal_style))
    story.append(Paragraph("複数の分割マーカーがある場合のテストです。", normal_style))
    story.append(Paragraph("Second section after multiple split markers", normal_style))
    
    doc.build(story)
    print(f"✅ 生成完了: {filename.name}")
    print(f"📄 構成:")
    print(f"  - ページ1: 分割マーカー（@分割区切りページ:即座分割セクション）")
    print(f"  - ページ2-3: 即座分割セクション（警告ファイルなし）")
    print(f"  - ページ4: 分割マーカー（@分割区切りページ:第2セクション）")
    print(f"  - ページ5: 第2セクション")

def create_multiple_markers_at_start_pdf():
    """先頭から連続して分割マーカーがあるPDFファイルを作成"""
    # 出力ディレクトリの設定
    output_dir = Path("C:/Temp/INPUT")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"連続分割マーカー付きPDFファイルを {output_dir} に生成中...")
    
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
    
    # 連続分割マーカー付きPDFファイルを作成
    filename = output_dir / "consecutive_markers_test.pdf"
    doc = SimpleDocTemplate(str(filename), pagesize=A4)
    
    story = []
    
    # ページ1（1つ目の分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:第1セクション", marker_style))
    
    story.append(PageBreak())
    
    # ページ2（2つ目の分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:第2セクション", marker_style))
    
    story.append(PageBreak())
    
    # ページ3（3つ目の分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:第3セクション", marker_style))
    
    story.append(PageBreak())
    
    # ページ4（第3セクションの内容）
    story.append(Paragraph("第3セクション", title_style))
    story.append(Paragraph("これは連続する分割マーカー後の最初のコンテンツページです。", normal_style))
    story.append(Paragraph("第1、第2セクションには内容がなく、第3セクションのみ内容があります。", normal_style))
    story.append(Paragraph("Consecutive markers test - Only Section 3 has content", normal_style))
    
    story.append(PageBreak())
    
    # ページ5（第3セクションの続き）
    story.append(Paragraph("第3セクション - 2ページ目", title_style))
    story.append(Paragraph("第3セクションの2ページ目です。", normal_style))
    story.append(Paragraph("空のセクションがどのように処理されるかのテストです。", normal_style))
    story.append(Paragraph("Testing how empty sections are handled", normal_style))
    
    doc.build(story)
    print(f"✅ 生成完了: {filename.name}")
    print(f"📄 構成:")
    print(f"  - ページ1: 分割マーカー（第1セクション）")
    print(f"  - ページ2: 分割マーカー（第2セクション）")
    print(f"  - ページ3: 分割マーカー（第3セクション）")
    print(f"  - ページ4-5: 第3セクションの内容（第1、第2は空）")

if __name__ == "__main__":
    print("先頭分割マーカー付きPDFファイル生成開始...")
    
    # 1. 先頭に分割マーカーがあるファイル
    create_split_at_start_pdf()
    
    print("\n" + "="*50 + "\n")
    
    # 2. 連続して分割マーカーがあるファイル
    create_multiple_markers_at_start_pdf()
    
    print("\n✅ すべてのテストファイル生成が完了しました！")
    print("これらのファイルで以下をテストできます：")
    print("1. 先頭に分割マーカーがある場合の動作（警告ファイルなし）")
    print("2. 連続する分割マーカーの処理（空のセクション）")
    print("3. 複数分割での適切なファイル生成")
