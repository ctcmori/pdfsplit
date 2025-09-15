#!/usr/bin/env python3
"""
テスト用PDFファイル生成スクリプト

このスクリプトは、PDF分割アプリケーションのテスト用に
さまざまな種類のPDFファイルを生成します。
"""

import os
from pathlib import Path
from reportlab.lib.pagesizes import A4, letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.units import cm
import platform

def register_japanese_font():
    """日本語フォントを登録する"""
    try:
        # Windowsの場合
        if platform.system() == "Windows":
            # MS Gothic フォントを使用
            font_path = "C:/Windows/Fonts/msgothic.ttc"
            if os.path.exists(font_path):
                pdfmetrics.registerFont(TTFont('Japanese', font_path))
                return True
            
            # Yu Gothic フォントを試す
            font_path = "C:/Windows/Fonts/YuGothM.ttc"
            if os.path.exists(font_path):
                pdfmetrics.registerFont(TTFont('Japanese', font_path))
                return True
                
            # Meiryo フォントを試す
            font_path = "C:/Windows/Fonts/meiryo.ttc"
            if os.path.exists(font_path):
                pdfmetrics.registerFont(TTFont('Japanese', font_path))
                return True
        
        print("⚠️ 日本語フォントが見つかりません。デフォルトフォントを使用します。")
        return False
        
    except Exception as e:
        print(f"⚠️ フォント登録エラー: {e}")
        return False

def create_test_pdfs():
    """テスト用PDFファイルを生成する"""
    
    # 出力ディレクトリ
    output_dir = Path("C:/Temp/INPUT")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"テスト用PDFファイルを {output_dir} に生成中...")
    
    # 日本語フォントの登録
    font_registered = register_japanese_font()
    
    # スタイルシートの取得
    styles = getSampleStyleSheet()
    
    # 日本語フォントが利用可能な場合は使用
    font_name = 'Japanese' if font_registered else 'Helvetica'
    
    # カスタムスタイルの作成
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Title'],
        fontSize=16,
        spaceAfter=30,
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
        'MarkerStyle',
        parent=styles['Normal'],
        fontSize=14,
        spaceAfter=12,
        alignment=TA_CENTER,
        textColor='red',
        fontName=font_name
    )
    
    # 1. 基本的な分割マーカー付きPDF（英語版も作成）
    create_basic_split_pdf(output_dir, title_style, normal_style, marker_style)
    create_basic_split_pdf_english(output_dir, title_style, normal_style, marker_style)
    
    # 2. 複数分割マーカー付きPDF
    create_multiple_split_pdf(output_dir, title_style, normal_style, marker_style)
    
    # 3. 分割マーカーなしPDF
    create_no_split_pdf(output_dir, title_style, normal_style)
    
    # 4. 長い文書PDF
    create_long_document_pdf(output_dir, title_style, normal_style, marker_style)
    
    # 5. 契約書風PDF
    create_contract_pdf(output_dir, title_style, normal_style, marker_style)
    
    print("✅ テスト用PDFファイルの生成が完了しました！")
    
    # 生成されたファイルの一覧表示
    print("\n📂 生成されたファイル:")
    for pdf_file in sorted(output_dir.glob("*.pdf")):
        print(f"  - {pdf_file.name}")

def create_basic_split_pdf(output_dir, title_style, normal_style, marker_style):
    """基本的な分割マーカー付きPDFを作成"""
    filename = output_dir / "基本分割テスト.pdf"
    doc = SimpleDocTemplate(str(filename), pagesize=A4)
    
    story = []
    
    # ページ1
    story.append(Paragraph("基本分割テスト文書", title_style))
    story.append(Paragraph("これは1ページ目の内容です。", normal_style))
    story.append(Paragraph("この文書では、3ページ目に分割マーカーが配置されています。", normal_style))
    story.append(Paragraph("PDF分割アプリケーションのテストに使用します。", normal_style))
    
    story.append(PageBreak())
    
    # ページ2
    story.append(Paragraph("2ページ目", title_style))
    story.append(Paragraph("ここは2ページ目です。まだ分割マーカーはありません。", normal_style))
    story.append(Paragraph("このページには一般的な文書の内容が含まれています。", normal_style))
    story.append(Paragraph("次のページで分割が発生する予定です。", normal_style))
    
    story.append(PageBreak())
    
    # ページ3（分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:セクション1", marker_style))
    
    story.append(PageBreak())
    
    # ページ4（分割後の新しい文書）
    story.append(Paragraph("新しい文書の開始", title_style))
    story.append(Paragraph("これは分割後の新しい文書の1ページ目です。", normal_style))
    story.append(Paragraph("前のページの分割マーカーにより、このページから新しいファイルになります。", normal_style))
    
    story.append(PageBreak())
    
    # ページ5（分割後の文書の続き）
    story.append(Paragraph("新しい文書の2ページ目", title_style))
    story.append(Paragraph("分割後の文書の続きです。", normal_style))
    story.append(Paragraph("この文書は2ページ構成になります。", normal_style))
    
    doc.build(story)
    print(f"✅ 生成完了: {filename.name}")

def create_basic_split_pdf_english(output_dir, title_style, normal_style, marker_style):
    """基本的な分割マーカー付きPDF（英語版）を作成"""
    filename = output_dir / "basic_split_test_english.pdf"
    doc = SimpleDocTemplate(str(filename), pagesize=A4)
    
    story = []
    
    # Page 1
    story.append(Paragraph("Basic Split Test Document", title_style))
    story.append(Paragraph("This is the content of page 1.", normal_style))
    story.append(Paragraph("This document has a split marker on page 3.", normal_style))
    story.append(Paragraph("Used for testing PDF splitting application.", normal_style))
    
    story.append(PageBreak())
    
    # Page 2
    story.append(Paragraph("Page 2", title_style))
    story.append(Paragraph("This is page 2. No split marker yet.", normal_style))
    story.append(Paragraph("This page contains general document content.", normal_style))
    story.append(Paragraph("Split will occur on the next page.", normal_style))
    
    story.append(PageBreak())
    
    # Page 3 (Split marker only)
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:Section1", marker_style))
    
    story.append(PageBreak())
    
    # Page 4 (New document after split)
    story.append(Paragraph("New Document Start", title_style))
    story.append(Paragraph("This is the first page of the new document after split.", normal_style))
    story.append(Paragraph("This page becomes a new file due to the split marker on the previous page.", normal_style))
    
    story.append(PageBreak())
    
    # Page 5 (Continuation of split document)
    story.append(Paragraph("New Document Page 2", title_style))
    story.append(Paragraph("Continuation of the split document.", normal_style))
    story.append(Paragraph("This document will have 2 pages.", normal_style))
    
    doc.build(story)
    print(f"✅ 生成完了: {filename.name}")

def create_multiple_split_pdf(output_dir, title_style, normal_style, marker_style):
    """複数の分割マーカー付きPDFを作成"""
    filename = output_dir / "複数分割テスト.pdf"
    doc = SimpleDocTemplate(str(filename), pagesize=A4)
    
    story = []
    
    # ページ1
    story.append(Paragraph("複数分割テスト文書", title_style))
    story.append(Paragraph("この文書には複数の分割マーカーが含まれています。", normal_style))
    story.append(Paragraph("合計で3つのセクションに分割される予定です。", normal_style))
    
    story.append(PageBreak())
    
    # ページ2（第1分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:第1章", marker_style))
    
    story.append(PageBreak())
    
    # ページ3（第1章の開始）
    story.append(Paragraph("第1章：導入", title_style))
    story.append(Paragraph("これは第1章の内容です。", normal_style))
    story.append(Paragraph("導入部分について説明します。", normal_style))
    
    story.append(PageBreak())
    
    # ページ4（第1章の続き）
    story.append(Paragraph("第1章の続き", title_style))
    story.append(Paragraph("第1章の詳細な内容がここに続きます。", normal_style))
    story.append(Paragraph("次のページで第2章への分割マーカーがあります。", normal_style))
    
    story.append(PageBreak())
    
    # ページ5（第2分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:第2章", marker_style))
    
    story.append(PageBreak())
    
    # ページ6（第2章の開始）
    story.append(Paragraph("第2章：本論", title_style))
    story.append(Paragraph("これは第2章の内容です。", normal_style))
    story.append(Paragraph("本論について詳しく説明します。", normal_style))
    
    story.append(PageBreak())
    
    # ページ7（第2章の続き）
    story.append(Paragraph("第2章の続き", title_style))
    story.append(Paragraph("第2章の詳細な分析と考察が含まれています。", normal_style))
    story.append(Paragraph("次のページで第3章への分割マーカーがあります。", normal_style))
    
    story.append(PageBreak())
    
    # ページ8（第3分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:第3章", marker_style))
    
    story.append(PageBreak())
    
    # ページ9（第3章の開始）
    story.append(Paragraph("第3章：結論", title_style))
    story.append(Paragraph("これは第3章の内容です。", normal_style))
    story.append(Paragraph("結論と今後の展望について述べます。", normal_style))
    
    doc.build(story)
    print(f"✅ 生成完了: {filename.name}")

def create_no_split_pdf(output_dir, title_style, normal_style):
    """分割マーカーなしPDFを作成"""
    filename = output_dir / "分割マーカーなし.pdf"
    doc = SimpleDocTemplate(str(filename), pagesize=A4)
    
    story = []
    
    # ページ1
    story.append(Paragraph("分割マーカーなし文書", title_style))
    story.append(Paragraph("この文書には分割マーカーが含まれていません。", normal_style))
    story.append(Paragraph("アプリケーションは分割を行わず、警告を表示するはずです。", normal_style))
    story.append(Paragraph("元のファイルがそのまま保持されることを確認します。", normal_style))
    
    story.append(PageBreak())
    
    # ページ2
    story.append(Paragraph("2ページ目", title_style))
    story.append(Paragraph("ここは2ページ目です。", normal_style))
    story.append(Paragraph("分割マーカーはありませんが、通常の文書内容が続きます。", normal_style))
    story.append(Paragraph("OCR処理のテストにも使用できます。", normal_style))
    
    story.append(PageBreak())
    
    # ページ3
    story.append(Paragraph("3ページ目", title_style))
    story.append(Paragraph("最後のページです。", normal_style))
    story.append(Paragraph("分割マーカーがないため、この文書は分割されません。", normal_style))
    story.append(Paragraph("この動作が正常であることを確認してください。", normal_style))
    
    doc.build(story)
    print(f"✅ 生成完了: {filename.name}")

def create_long_document_pdf(output_dir, title_style, normal_style, marker_style):
    """長い文書PDFを作成（パフォーマンステスト用）"""
    filename = output_dir / "長文書テスト.pdf"
    doc = SimpleDocTemplate(str(filename), pagesize=A4)
    
    story = []
    
    # ページ1
    story.append(Paragraph("長文書テスト（パフォーマンステスト用）", title_style))
    story.append(Paragraph("この文書は処理性能のテストに使用します。", normal_style))
    story.append(Paragraph("多数のページと複数の分割マーカーが含まれています。", normal_style))
    
    # 10ページ分の内容を生成
    for i in range(1, 11):
        story.append(PageBreak())
        
        if i == 5:  # 5ページ目に分割マーカーのみ
            story.append(Spacer(1, 3*cm))
            story.append(Paragraph("@分割区切りページ:パート1", marker_style))
        elif i == 8:  # 8ページ目に分割マーカーのみ
            story.append(Spacer(1, 3*cm))
            story.append(Paragraph("@分割区切りページ:パート2", marker_style))
        else:
            story.append(Paragraph(f"ページ {i}", title_style))
            story.append(Paragraph(f"これは {i} ページ目の内容です。", normal_style))
            story.append(Paragraph("長文書の処理性能をテストするため、" * 5, normal_style))
            story.append(Paragraph("複数の段落を含む詳細な内容が記載されています。" * 3, normal_style))
            story.append(Paragraph("OCR処理とパターンマッチングの負荷テストに使用します。", normal_style))
    
    doc.build(story)
    print(f"✅ 生成完了: {filename.name}")

def create_contract_pdf(output_dir, title_style, normal_style, marker_style):
    """契約書風PDFを作成"""
    filename = output_dir / "サンプル契約書.pdf"
    doc = SimpleDocTemplate(str(filename), pagesize=A4)
    
    story = []
    
    # ページ1（表紙）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("業務委託契約書", title_style))
    story.append(Spacer(1, 2*cm))
    story.append(Paragraph("契約番号：2024-001", normal_style))
    story.append(Paragraph("契約日：2024年4月1日", normal_style))
    story.append(Spacer(1, 2*cm))
    story.append(Paragraph("甲：サンプル株式会社", normal_style))
    story.append(Paragraph("乙：テスト有限会社", normal_style))
    
    story.append(PageBreak())
    
    # ページ2（第1条分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:第1条", marker_style))
    
    story.append(PageBreak())
    
    # ページ3（第1条の内容）
    story.append(Paragraph("第1条（目的）", title_style))
    story.append(Paragraph("本契約は、甲が乙に対して業務を委託することに関し、" +
                          "必要な事項を定めることを目的とする。", normal_style))
    story.append(Paragraph("業務の詳細については、別紙仕様書に定めるところによる。", normal_style))
    
    story.append(PageBreak())
    
    # ページ4（第2条分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:第2条", marker_style))
    
    story.append(PageBreak())
    
    # ページ5（第2条の内容）
    story.append(Paragraph("第2条（業務内容）", title_style))
    story.append(Paragraph("乙は甲に対し、以下の業務を提供するものとする。", normal_style))
    story.append(Paragraph("（1）システム開発業務", normal_style))
    story.append(Paragraph("（2）保守運用業務", normal_style))
    story.append(Paragraph("（3）その他甲が必要と認める業務", normal_style))
    
    story.append(PageBreak())
    
    # ページ6（第3条分割マーカーのみ）
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("@分割区切りページ:第3条", marker_style))
    
    story.append(PageBreak())
    
    # ページ7（第3条の内容）
    story.append(Paragraph("第3条（契約期間）", title_style))
    story.append(Paragraph("本契約の期間は、2024年4月1日から2025年3月31日までとする。", normal_style))
    story.append(Paragraph("ただし、両当事者が合意した場合は、期間を延長することができる。", normal_style))
    
    story.append(PageBreak())
    
    # ページ5（署名欄）
    story.append(Paragraph("署名欄", title_style))
    story.append(Spacer(1, 2*cm))
    story.append(Paragraph("甲：サンプル株式会社", normal_style))
    story.append(Paragraph("代表取締役　　　　　　印", normal_style))
    story.append(Spacer(1, 1*cm))
    story.append(Paragraph("乙：テスト有限会社", normal_style))
    story.append(Paragraph("代表取締役　　　　　　印", normal_style))
    
    doc.build(story)
    print(f"✅ 生成完了: {filename.name}")

if __name__ == "__main__":
    create_test_pdfs()
