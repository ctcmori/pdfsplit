"""
ログ管理モジュール - LoggerManagerクラス

このモジュールはアプリケーション全体の統一されたログ出力機能を提供します。
コンソールとファイルの両方にログを出力し、適切なフォーマットと
ログレベル管理を行います。

主な機能:
- コンソールとファイルへの同時ログ出力
- ログレベルによる出力制御
- ログファイルのローテーション
- スレッドセーフなログ出力
- 機密情報の漏洩防止

作成者: PDF分割アプリケーション開発チーム
バージョン: 1.0.0
作成日: 2025-09-11
"""

import logging
import logging.handlers
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
import re
import sys
import traceback


class LoggerManagerError(Exception):
    """
    ログ管理関連のエラー
    
    ログ設定、出力で発生するエラーを表します。
    """
    pass


class LoggerManager:
    """
    アプリケーション全体のログ管理を行うクラス
    
    Pythonの標準loggingモジュールを活用し、コンソールとファイルの
    両方に統一されたフォーマットでログを出力します。
    スレッドセーフな実装により、マルチスレッド環境でも安全に動作します。
    
    Attributes:
        _logger (logging.Logger): メインのロガーインスタンス
        _log_level (str): 現在のログレベル
        _log_to_file (bool): ファイルログの有効/無効
        _log_to_console (bool): コンソールログの有効/無効
        _log_file_path (Path): ログファイルのパス
        _file_handler (logging.FileHandler): ファイルハンドラー
        _console_handler (logging.StreamHandler): コンソールハンドラー
        _lock (threading.RLock): スレッドセーフ用のロック
        _initialized (bool): 初期化完了フラグ
    """
    
    # ログフォーマット定義
    FILE_LOG_FORMAT = (
        "%(asctime)s | %(levelname)-8s | %(name)s | "
        "%(funcName)s:%(lineno)d | %(message)s"
    )
    
    CONSOLE_LOG_FORMAT = (
        "%(asctime)s | %(levelname)-8s | %(message)s"
    )
    
    # 日時フォーマット
    DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
    
    # 有効なログレベル
    VALID_LOG_LEVELS = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL
    }
    
    # 機密情報のパターン（ログから除外する）
    SENSITIVE_PATTERNS = [
        r'password["\s]*[:=]["\s]*[^"\s\n]+',
        r'token["\s]*[:=]["\s]*[^"\s\n]+',
        r'secret["\s]*[:=]["\s]*[^"\s\n]+',
        r'key["\s]*[:=]["\s]*[^"\s\n]+',
        r'api[_-]?key["\s]*[:=]["\s]*[^"\s\n]+',
    ]
    
    def __init__(
        self,
        logger_name: str = "PDFSplitter",
        log_level: str = "INFO",
        log_to_file: bool = True,
        log_file_path: Optional[Path] = None,
        log_to_console: bool = True,
        console_output: Optional[bool] = None,  # エイリアス
        max_file_size_mb: int = 10,
        backup_count: int = 5
    ):
        """
        LoggerManagerを初期化する
        
        Args:
            logger_name (str): ロガーの名前
            log_level (str): ログレベル（DEBUG, INFO, WARNING, ERROR, CRITICAL）
            log_to_file (bool): ファイルへのログ出力を行うか
            log_file_path (Optional[Path]): ログファイルのパス
            log_to_console (bool): コンソールへのログ出力を行うか
            max_file_size_mb (int): ログファイルの最大サイズ（MB）
            backup_count (int): ローテーションで保持するファイル数
            
        Raises:
            ValueError: 無効なログレベルが指定された場合
            OSError: ログファイルの作成に失敗した場合
        """
        # 初期化フラグ
        self._initialized = False
        
        # スレッドセーフ用のロック
        self._lock = threading.RLock()
        
        with self._lock:
            # パラメータの検証
            if log_level.upper() not in self.VALID_LOG_LEVELS:
                raise ValueError(
                    f"無効なログレベル: {log_level}\n"
                    f"有効なレベル: {', '.join(self.VALID_LOG_LEVELS.keys())}"
                )
            
            # console_outputエイリアスの処理
            if console_output is not None:
                log_to_console = console_output
            
            # 設定の保存
            self._logger_name = logger_name
            self._log_level = log_level.upper()
            self._log_to_file = log_to_file
            self._log_to_console = log_to_console
            self._max_file_size_mb = max_file_size_mb
            self._backup_count = backup_count
            
            # ログファイルパスの設定
            if log_to_file:
                if log_file_path is None:
                    # デフォルトのログファイルパスを設定
                    self._log_file_path = Path("./logs/pdf_splitter.log")
                else:
                    self._log_file_path = Path(log_file_path)
            else:
                self._log_file_path = None
            
            # ハンドラーの初期化
            self._file_handler: Optional[logging.handlers.RotatingFileHandler] = None
            self._console_handler: Optional[logging.StreamHandler] = None
            
            # メインロガーの取得と設定
            self._logger = logging.getLogger(self._logger_name)
            
            # ロガーの初期化
            self._initialize_logger()
            
            # 初期化完了
            self._initialized = True
            
            # 初期化完了のログ出力
            self.info(f"LoggerManager initialized: {self._logger_name}")
    
    def _initialize_logger(self) -> None:
        """
        ロガーの初期化を行う
        
        既存のハンドラーをクリアし、新しいハンドラーを設定します。
        
        Raises:
            OSError: ログファイルの作成に失敗した場合
        """
        # 既存のハンドラーをクリア
        self._logger.handlers.clear()
        
        # ログレベルの設定
        self._logger.setLevel(self.VALID_LOG_LEVELS[self._log_level])
        
        # 親ロガーへの伝播を無効化（重複ログを防ぐ）
        self._logger.propagate = False
        
        # ファイルハンドラーの設定
        if self._log_to_file and self._log_file_path:
            self._setup_file_handler()
        
        # コンソールハンドラーの設定
        if self._log_to_console:
            self._setup_console_handler()
        
        # ハンドラーが1つも設定されていない場合の警告
        if not self._logger.handlers:
            # 最低限のコンソールハンドラーを設定
            console_handler = logging.StreamHandler(sys.stderr)
            console_handler.setFormatter(
                logging.Formatter(self.CONSOLE_LOG_FORMAT, self.DATE_FORMAT)
            )
            self._logger.addHandler(console_handler)
            self._logger.warning("ログハンドラーが設定されていないため、デフォルトのコンソールハンドラーを使用します")
    
    def _setup_file_handler(self) -> None:
        """
        ファイルハンドラーを設定する
        
        Raises:
            OSError: ログファイルの作成に失敗した場合
        """
        try:
            # ログディレクトリの作成
            self._log_file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # ローテーションファイルハンドラーの作成
            max_bytes = self._max_file_size_mb * 1024 * 1024  # MB to bytes
            self._file_handler = logging.handlers.RotatingFileHandler(
                filename=self._log_file_path,
                maxBytes=max_bytes,
                backupCount=self._backup_count,
                encoding='utf-8'
            )
            
            # ファイルハンドラーのフォーマット設定
            file_formatter = logging.Formatter(self.FILE_LOG_FORMAT, self.DATE_FORMAT)
            self._file_handler.setFormatter(file_formatter)
            
            # ロガーにハンドラーを追加
            self._logger.addHandler(self._file_handler)
            
        except OSError as e:
            raise OSError(f"ログファイルの作成に失敗しました: {self._log_file_path}\nエラー: {e}")
    
    def _setup_console_handler(self) -> None:
        """コンソールハンドラーを設定する"""
        # コンソールハンドラーの作成（stderr使用）
        self._console_handler = logging.StreamHandler(sys.stderr)
        
        # コンソールハンドラーのフォーマット設定
        console_formatter = logging.Formatter(self.CONSOLE_LOG_FORMAT, self.DATE_FORMAT)
        self._console_handler.setFormatter(console_formatter)
        
        # ロガーにハンドラーを追加
        self._logger.addHandler(self._console_handler)
    
    def _sanitize_message(self, message: str) -> str:
        """
        ログメッセージから機密情報を除去する
        
        Args:
            message (str): 元のメッセージ
            
        Returns:
            str: サニタイズされたメッセージ
        """
        sanitized = message
        
        for pattern in self.SENSITIVE_PATTERNS:
            # 機密情報を [REDACTED] に置換
            sanitized = re.sub(pattern, r'[REDACTED]', sanitized, flags=re.IGNORECASE)
        
        return sanitized
    
    def _log_with_context(
        self,
        level: int,
        message: str,
        exc_info: bool = False,
        extra: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        コンテキスト情報付きでログを出力する
        
        Args:
            level (int): ログレベル
            message (str): ログメッセージ
            exc_info (bool): 例外情報を含めるか
            extra (Optional[Dict[str, Any]]): 追加情報
        """
        if not self._initialized:
            return
        
        with self._lock:
            try:
                # メッセージのサニタイズ
                sanitized_message = self._sanitize_message(message)
                
                # ログの出力
                self._logger.log(
                    level=level,
                    msg=sanitized_message,
                    exc_info=exc_info,
                    extra=extra or {}
                )
                
            except Exception as e:
                # ログ出力でエラーが発生した場合の緊急処理
                print(f"ログ出力エラー: {e}", file=sys.stderr)
                print(f"元のメッセージ: {message}", file=sys.stderr)
    
    # 基本ログメソッド
    
    def debug(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """
        DEBUGレベルのログを出力する
        
        Args:
            message (str): ログメッセージ
            extra (Optional[Dict[str, Any]]): 追加情報
        """
        self._log_with_context(logging.DEBUG, message, extra=extra)
    
    def info(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """
        INFOレベルのログを出力する
        
        Args:
            message (str): ログメッセージ
            extra (Optional[Dict[str, Any]]): 追加情報
        """
        self._log_with_context(logging.INFO, message, extra=extra)
    
    def warning(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """
        WARNINGレベルのログを出力する
        
        Args:
            message (str): ログメッセージ
            extra (Optional[Dict[str, Any]]): 追加情報
        """
        self._log_with_context(logging.WARNING, message, extra=extra)
    
    def error(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """
        ERRORレベルのログを出力する
        
        Args:
            message (str): ログメッセージ
            extra (Optional[Dict[str, Any]]): 追加情報
        """
        self._log_with_context(logging.ERROR, message, extra=extra)
    
    def critical(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """
        CRITICALレベルのログを出力する
        
        Args:
            message (str): ログメッセージ
            extra (Optional[Dict[str, Any]]): 追加情報
        """
        self._log_with_context(logging.CRITICAL, message, extra=extra)
    
    # 例外ログメソッド
    
    def exception(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """
        例外情報付きでERRORレベルのログを出力する
        
        現在のスレッドで発生している例外のスタックトレースも含めて出力します。
        
        Args:
            message (str): ログメッセージ
            extra (Optional[Dict[str, Any]]): 追加情報
        """
        self._log_with_context(logging.ERROR, message, exc_info=True, extra=extra)
    
    def log_exception(
        self,
        exception: Exception,
        message: str = "",
        level: str = "ERROR"
    ) -> None:
        """
        例外オブジェクトから詳細なログを出力する
        
        Args:
            exception (Exception): 例外オブジェクト
            message (str): 追加メッセージ
            level (str): ログレベル
        """
        level_int = self.VALID_LOG_LEVELS.get(level.upper(), logging.ERROR)
        
        # 例外の詳細情報を構築
        exc_type = type(exception).__name__
        exc_message = str(exception)
        
        full_message = f"{message} | 例外タイプ: {exc_type} | 詳細: {exc_message}"
        
        if level.upper() == "DEBUG":
            # DEBUGレベルではスタックトレースも含める
            full_message += f"\nスタックトレース:\n{''.join(traceback.format_tb(exception.__traceback__))}"
        
        self._log_with_context(level_int, full_message)
    
    # ユーティリティメソッド
    
    def log_function_entry(self, function_name: str, args: tuple = (), kwargs: Dict[str, Any] = None) -> None:
        """
        関数の開始をログに記録する
        
        Args:
            function_name (str): 関数名
            args (tuple): 位置引数
            kwargs (Dict[str, Any]): キーワード引数
        """
        kwargs = kwargs or {}
        
        # 引数情報の構築（機密情報をサニタイズ）
        args_str = ", ".join([str(arg) for arg in args])
        kwargs_str = ", ".join([f"{k}={v}" for k, v in kwargs.items()])
        
        all_args = ", ".join(filter(None, [args_str, kwargs_str]))
        
        message = f"関数開始: {function_name}({all_args})"
        self.debug(message)
    
    def log_function_exit(self, function_name: str, result: Any = None, execution_time: Optional[float] = None) -> None:
        """
        関数の終了をログに記録する
        
        Args:
            function_name (str): 関数名
            result (Any): 戻り値
            execution_time (Optional[float]): 実行時間（秒）
        """
        message = f"関数終了: {function_name}"
        
        if execution_time is not None:
            message += f" (実行時間: {execution_time:.3f}秒)"
        
        if result is not None:
            message += f" -> {result}"
        
        self.debug(message)
    
    def log_performance(self, operation: str, duration: float, details: Optional[Dict[str, Any]] = None) -> None:
        """
        パフォーマンス情報をログに記録する
        
        Args:
            operation (str): 操作名
            duration (float): 実行時間（秒）
            details (Optional[Dict[str, Any]]): 詳細情報
        """
        message = f"パフォーマンス: {operation} - {duration:.3f}秒"
        
        if details:
            details_str = ", ".join([f"{k}={v}" for k, v in details.items()])
            message += f" ({details_str})"
        
        self.info(message)
    
    def log_file_operation(self, operation: str, file_path: Path, success: bool = True, details: str = "") -> None:
        """
        ファイル操作をログに記録する
        
        Args:
            operation (str): 操作名（読み取り、書き込み、削除など）
            file_path (Path): ファイルパス
            success (bool): 操作の成功/失敗
            details (str): 詳細情報
        """
        status = "成功" if success else "失敗"
        message = f"ファイル{operation} {status}: {file_path}"
        
        if details:
            message += f" ({details})"
        
        if success:
            self.info(message)
        else:
            self.error(message)
    
    # 設定管理メソッド
    
    def set_log_level(self, level: str) -> None:
        """
        ログレベルを変更する
        
        Args:
            level (str): 新しいログレベル
            
        Raises:
            ValueError: 無効なログレベルが指定された場合
        """
        level = level.upper()
        if level not in self.VALID_LOG_LEVELS:
            raise ValueError(
                f"無効なログレベル: {level}\n"
                f"有効なレベル: {', '.join(self.VALID_LOG_LEVELS.keys())}"
            )
        
        with self._lock:
            self._log_level = level
            self._logger.setLevel(self.VALID_LOG_LEVELS[level])
            self.info(f"ログレベルを {level} に変更しました")
    
    def get_log_level(self) -> str:
        """
        現在のログレベルを取得する
        
        Returns:
            str: 現在のログレベル
        """
        return self._log_level
    
    def get_log_file_path(self) -> Optional[Path]:
        """
        ログファイルのパスを取得する
        
        Returns:
            Optional[Path]: ログファイルのパス（ファイルログが無効の場合はNone）
        """
        return self._log_file_path
    
    def is_file_logging_enabled(self) -> bool:
        """
        ファイルログが有効かどうかを確認する
        
        Returns:
            bool: ファイルログの有効/無効
        """
        return self._log_to_file
    
    def is_console_logging_enabled(self) -> bool:
        """
        コンソールログが有効かどうかを確認する
        
        Returns:
            bool: コンソールログの有効/無効
        """
        return self._log_to_console
    
    def rotate_log_file(self) -> None:
        """
        ログファイルを手動でローテーションする
        
        現在のログファイルをバックアップし、新しいログファイルを開始します。
        """
        if self._file_handler and hasattr(self._file_handler, 'doRollover'):
            with self._lock:
                self._file_handler.doRollover()
                self.info("ログファイルをローテーションしました")
    
    def flush(self) -> None:
        """
        すべてのハンドラーのバッファをフラッシュする
        
        バッファリングされているログをすべて出力します。
        """
        with self._lock:
            for handler in self._logger.handlers:
                handler.flush()
    
    def close(self) -> None:
        """
        LoggerManagerを終了し、リソースを解放する
        
        すべてのハンドラーを閉じ、ログファイルを適切に終了します。
        """
        with self._lock:
            if self._initialized:
                self.info("LoggerManagerを終了します")
                
                # すべてのハンドラーを閉じる
                for handler in self._logger.handlers[:]:
                    handler.close()
                    self._logger.removeHandler(handler)
                
                self._initialized = False

    def get_logger(self, name: Optional[str] = None) -> logging.Logger:
        """
        ロガーインスタンスを取得する
        
        Args:
            name (Optional[str]): ロガー名（指定しない場合はメインロガーを返す）
            
        Returns:
            logging.Logger: ロガーインスタンス
        """
        if name is None:
            return self._logger
        else:
            # 子ロガーを作成（メインロガーの設定を継承）
            child_logger = self._logger.getChild(name)
            return child_logger
    
    # コンテキストマネージャー対応
    
    def __enter__(self):
        """コンテキストマネージャーの開始"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """コンテキストマネージャーの終了"""
        self.close()
    
    def __str__(self) -> str:
        """LoggerManagerの文字列表現を返す"""
        return (
            f"LoggerManager(\n"
            f"  name={self._logger_name},\n"
            f"  level={self._log_level},\n"
            f"  file_logging={self._log_to_file},\n"
            f"  console_logging={self._log_to_console},\n"
            f"  log_file={self._log_file_path}\n"
            f")"
        )
    
    def __repr__(self) -> str:
        """LoggerManagerのデバッグ用文字列表現を返す"""
        return self.__str__()
