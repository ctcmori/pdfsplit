# PDF Splitter Application Dockerfile
# Python 3.11ベースイメージを使用
FROM python:3.11-slim

# メタデータラベル
LABEL maintainer="PDF Splitter Development Team <dev@pdfsplitter.example.com>"
LABEL description="PDF分割アプリケーション - OCR対応でPDFを自動分割"
LABEL version="1.0.0"
LABEL org.opencontainers.image.source="https://github.com/yourusername/pdf-splitter"

# 環境変数
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# 作業ディレクトリを設定
WORKDIR /app

# システムパッケージを更新し、必要な依存関係をインストール
RUN apt-get update && apt-get install -y \
    # Tesseract OCR
    tesseract-ocr \
    tesseract-ocr-jpn \
    tesseract-ocr-eng \
    # PDF処理用ライブラリ
    poppler-utils \
    # 画像処理ライブラリ
    libjpeg-dev \
    libpng-dev \
    libtiff-dev \
    # 一般的なシステムライブラリ
    gcc \
    g++ \
    libfreetype6-dev \
    libffi-dev \
    # クリーンアップ
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Pythonの依存関係ファイルをコピー
COPY requirements.txt requirements-test.txt ./

# Python依存関係をインストール
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements.txt

# アプリケーションコードをコピー
COPY . .

# パッケージをインストール
RUN pip install -e .

# デフォルトディレクトリを作成
RUN mkdir -p /app/input /app/output /app/logs

# 設定ファイルテンプレートをコピー
RUN cp config.json.template config.json

# 非rootユーザーを作成
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

# ボリュームを定義
VOLUME ["/app/input", "/app/output", "/app/logs", "/app/config"]

# ポート設定（将来のWeb UI用）
EXPOSE 8080

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.path.insert(0, '/app'); from src.service.pdf_splitter_service import PDFSplitterService; service = PDFSplitterService(); stats = service.get_processing_statistics(); exit(0 if stats else 1)"

# デフォルトコマンド
CMD ["python", "main.py"]

# 使用例:
# ビルド: docker build -t pdf-splitter .
# 実行: docker run -v /path/to/input:/app/input -v /path/to/output:/app/output pdf-splitter
# 対話実行: docker run -it -v /path/to/input:/app/input -v /path/to/output:/app/output pdf-splitter bash
