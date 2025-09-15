#!/usr/bin/env python3
"""
日本語対応OCRテスト用PDF生成スクリプト

既存のOCRテスト用PDFファイルの日本語表示問題を修正し、
適切な日本語フォントを使用した新しいテストPDFを生成します。
"""

import sys
import os
from pathlib import Path

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    from PIL import Image, ImageDraw, ImageFont
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    import tempfile
    import random
    
    DEPENDENCIES_OK = True
except ImportError as e:
    print(f"依存関係のインポートエラー: {e}")
    DEPENDENCIES_OK = False


class JapaneseOCRTestGenerator:
    """日本語対応OCRテスト用PDF生成器"""
    
    def __init__(self, output_dir: str = "C:/Temp/INPUT"):
        """
        初期化
        
        Args:
            output_dir: 出力ディレクトリ
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # 日本語フォントを登録
        self.japanese_font = self._register_japanese_fonts()
        
        # テストコンテンツ（日本語）
        self.test_contents = [
            "これはOCRテスト用のサンプル文書です。",
            "日本語文字認識の精度を確認しています。",
            "ひらがな、カタカナ、漢字の混在テスト",
            "数字と記号: 123-456-7890 ¥@#$%",
            "長い文章のテスト: 吾輩は猫である。名前はまだ無い。",
            "OCR recognition test with Japanese characters.",
            "PDF分割機能のテストを実行中です...",
            "手書き風テキストの認識テスト",
            "様々なフォントサイズでの読み取り確認"
        ]
        
        # 分割マーカー
        self.split_markers = [
            "@分割区切りページ:手書きテスト",
            "@分割区切りページ:画像テスト", 
            "@分割区切りページ:低解像度テスト",
            "@分割区切りページ:ノイズテスト"
        ]
    
    def _register_japanese_fonts(self) -> str:
        """日本語フォントを登録"""
        japanese_fonts = [
            ("MSGothic", "C:/Windows/Fonts/msgothic.ttc"),
            ("MSMincho", "C:/Windows/Fonts/msmincho.ttc"),
            ("Meiryo", "C:/Windows/Fonts/meiryo.ttc"),
            ("YuGothic", "C:/Windows/Fonts/YuGothM.ttc"),
        ]
        
        for font_name, font_path in japanese_fonts:
            try:
                if Path(font_path).exists():
                    pdfmetrics.registerFont(TTFont(font_name, font_path))
                    print(f"✅ 日本語フォント登録成功: {font_name}")
                    return font_name
            except Exception as e:
                print(f"⚠️ フォント登録失敗 {font_name}: {e}")
                continue
        
        print("⚠️ 日本語フォントが見つかりません。デフォルトフォントを使用します。")
        return "Helvetica"
    
    def _get_japanese_pil_font(self, size: int = 16):
        """PIL用の日本語フォントを取得"""
        japanese_fonts = [
            "C:/Windows/Fonts/msgothic.ttc",
            "C:/Windows/Fonts/msmincho.ttc", 
            "C:/Windows/Fonts/meiryo.ttc",
            "C:/Windows/Fonts/YuGothM.ttc",
        ]
        
        for font_path in japanese_fonts:
            try:
                return ImageFont.truetype(font_path, size=size)
            except (OSError, IOError):
                continue
        
        return ImageFont.load_default()
    
    def generate_handwritten_test_pdf(self) -> Path:
        """手書き風OCRテストPDF生成"""
        filename = "ocr_handwritten_split_test.pdf"
        output_path = self.output_dir / filename
        
        # 画像ベースPDFを作成
        images = []
        
        for page_num in range(2):
            # A4サイズの画像を作成（300 DPI）
            img_width, img_height = 2480, 3508
            img = Image.new('RGB', (img_width, img_height), 'white')
            draw = ImageDraw.Draw(img)
            
            # 日本語フォント
            title_font = self._get_japanese_pil_font(32)
            content_font = self._get_japanese_pil_font(24)
            
            y_position = 100
            
            # ページタイトル
            title = f"手書き風テストページ {page_num + 1}"
            draw.text((100, y_position), title, fill='black', font=title_font)
            y_position += 80
            
            # テストコンテンツ
            for i, content in enumerate(self.test_contents[:6]):
                # 少しランダムな位置（手書き風）
                x_offset = random.randint(-10, 10)
                y_offset = random.randint(-5, 5)
                
                draw.text(
                    (120 + x_offset, y_position + y_offset),
                    content,
                    fill='black',
                    font=content_font
                )
                y_position += 60
                
                # 分割マーカーを挿入
                if page_num == 1 and i == 3:
                    y_position += 40
                    marker = self.split_markers[0]
                    draw.text((150, y_position), marker, fill='red', font=content_font)
                    y_position += 60
            
            images.append(img)
        
        # PDFとして保存
        images[0].save(
            output_path,
            "PDF",
            save_all=True,
            append_images=images[1:],
            resolution=300.0
        )
        
        print(f"✅ 手書き風テストPDF生成完了: {output_path}")
        return output_path
    
    def generate_image_test_pdf(self) -> Path:
        """画像OCRテストPDF生成"""
        filename = "ocr_image_split_test.pdf"
        output_path = self.output_dir / filename
        
        images = []
        
        for page_num in range(3):
            # A4サイズの画像を作成（300 DPI）
            img_width, img_height = 2480, 3508
            img = Image.new('RGB', (img_width, img_height), 'white')
            draw = ImageDraw.Draw(img)
            
            # 日本語フォント
            title_font = self._get_japanese_pil_font(36)
            content_font = self._get_japanese_pil_font(28)
            
            y_position = 120
            
            # ページタイトル
            title = f"画像OCRテストページ {page_num + 1}"
            draw.text((100, y_position), title, fill='navy', font=title_font)
            y_position += 100
            
            # テストコンテンツ
            page_content = self.test_contents[page_num * 3:(page_num + 1) * 3]
            for content in page_content:
                draw.text((120, y_position), content, fill='black', font=content_font)
                y_position += 80
            
            # 分割マーカーを追加
            if page_num == 1:
                y_position += 50
                marker = self.split_markers[1]
                draw.text((150, y_position), marker, fill='red', font=content_font)
            
            images.append(img)
        
        # PDFとして保存
        images[0].save(
            output_path,
            "PDF", 
            save_all=True,
            append_images=images[1:],
            resolution=300.0
        )
        
        print(f"✅ 画像テストPDF生成完了: {output_path}")
        return output_path
    
    def generate_lowres_test_pdf(self) -> Path:
        """低解像度OCRテストPDF生成"""
        filename = "ocr_lowres_split_test.pdf"
        output_path = self.output_dir / filename
        
        images = []
        
        for page_num in range(2):
            # 低解像度画像を作成（150 DPI）
            img_width, img_height = 1240, 1754
            img = Image.new('RGB', (img_width, img_height), 'white')
            draw = ImageDraw.Draw(img)
            
            # 小さめのフォント
            title_font = self._get_japanese_pil_font(18)
            content_font = self._get_japanese_pil_font(14)
            
            y_position = 60
            
            # ページタイトル
            title = f"低解像度テストページ {page_num + 1}"
            draw.text((50, y_position), title, fill='black', font=title_font)
            y_position += 50
            
            # テストコンテンツ
            for i, content in enumerate(self.test_contents[:5]):
                draw.text((60, y_position), content, fill='black', font=content_font)
                y_position += 35
                
                # 分割マーカー
                if page_num == 1 and i == 2:
                    y_position += 20
                    marker = self.split_markers[2]
                    draw.text((70, y_position), marker, fill='red', font=content_font)
                    y_position += 35
            
            images.append(img)
        
        # PDFとして保存
        images[0].save(
            output_path,
            "PDF",
            save_all=True,
            append_images=images[1:],
            resolution=150.0
        )
        
        print(f"✅ 低解像度テストPDF生成完了: {output_path}")
        return output_path
    
    def generate_noisy_test_pdf(self) -> Path:
        """ノイズ含有OCRテストPDF生成"""
        filename = "ocr_noisy_split_test.pdf"
        output_path = self.output_dir / filename
        
        images = []
        
        for page_num in range(2):
            # A4サイズの画像を作成
            img_width, img_height = 2480, 3508
            img = Image.new('RGB', (img_width, img_height), 'white')
            draw = ImageDraw.Draw(img)
            
            # ノイズを追加
            for _ in range(1000):
                x = random.randint(0, img_width - 1)
                y = random.randint(0, img_height - 1)
                color = random.choice(['lightgray', 'gray', 'darkgray'])
                draw.point((x, y), fill=color)
            
            # 日本語フォント
            title_font = self._get_japanese_pil_font(30)
            content_font = self._get_japanese_pil_font(22)
            
            y_position = 100
            
            # ページタイトル
            title = f"ノイズテストページ {page_num + 1}"
            draw.text((100, y_position), title, fill='black', font=title_font)
            y_position += 80
            
            # テストコンテンツ
            for i, content in enumerate(self.test_contents[:4]):
                draw.text((120, y_position), content, fill='black', font=content_font)
                y_position += 70
                
                # 分割マーカー
                if page_num == 0 and i == 2:
                    y_position += 30
                    marker = self.split_markers[3]
                    draw.text((150, y_position), marker, fill='red', font=content_font)
                    y_position += 50
            
            images.append(img)
        
        # PDFとして保存
        images[0].save(
            output_path,
            "PDF",
            save_all=True,
            append_images=images[1:],
            resolution=200.0
        )
        
        print(f"✅ ノイズテストPDF生成完了: {output_path}")
        return output_path
    
    def generate_all_test_pdfs(self):
        """全てのテストPDFを生成"""
        print("🚀 日本語対応OCRテスト用PDF生成を開始...")
        
        try:
            self.generate_handwritten_test_pdf()
            self.generate_image_test_pdf()
            self.generate_lowres_test_pdf()
            self.generate_noisy_test_pdf()
            
            print("🎉 全てのテストPDF生成が完了しました！")
            print(f"出力ディレクトリ: {self.output_dir}")
            
        except Exception as e:
            print(f"❌ PDF生成エラー: {e}")
            raise


def main():
    """メイン実行関数"""
    if not DEPENDENCIES_OK:
        print("❌ 必要な依存関係が不足しています。")
        print("以下のコマンドで依存関係をインストールしてください:")
        print("pip install pillow reportlab")
        return 1
    
    generator = JapaneseOCRTestGenerator()
    generator.generate_all_test_pdfs()
    return 0


if __name__ == "__main__":
    sys.exit(main())