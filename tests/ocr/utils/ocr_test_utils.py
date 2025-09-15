"""
OCRテスト用ユーティリティ - 共通機能とテスト補助ツール

このモジュールは、テストファイル管理、一時ディレクトリ処理、リソースクリーンアップ、
デバッグ支援機能とテスト補助ツールを提供します。
"""

import hashlib
import json
import os
import shutil
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, List, Optional, Any, Iterator, Union
import traceback

from src.file.file_manager import FileManager


class OCRTestUtilsError(Exception):
    """OCRテスト用ユーティリティの例外"""
    pass


class OCRTestUtils:
    """
    OCRテスト用ユーティリティ
    
    OCRテストの共通機能とユーティリティを提供し、
    FileManagerを活用したファイル管理、リソースクリーンアップ、
    デバッグ支援機能を実現します。
    """
    
    def __init__(self, file_manager: Optional[FileManager] = None):
        """
        OCRテスト用ユーティリティを初期化
        
        Args:
            file_manager: ファイルマネージャー
        """
        self._file_manager = file_manager or FileManager()
        self._temp_directories: List[Path] = []
        self._temp_files: List[Path] = []
        self._debug_mode = False
    
    @contextmanager
    def temporary_directory(self, prefix: str = "ocr_test_") -> Iterator[Path]:
        """
        一時ディレクトリの作成と自動クリーンアップ
        
        Args:
            prefix: ディレクトリ名のプレフィックス
            
        Yields:
            Path: 一時ディレクトリのパス
        """
        temp_dir = None
        try:
            temp_dir = Path(tempfile.mkdtemp(prefix=prefix))
            self._temp_directories.append(temp_dir)
            yield temp_dir
        finally:
            if temp_dir and temp_dir.exists():
                try:
                    shutil.rmtree(temp_dir)
                    if temp_dir in self._temp_directories:
                        self._temp_directories.remove(temp_dir)
                except Exception as e:
                    if self._debug_mode:
                        print(f"一時ディレクトリ削除エラー: {e}")
    
    @contextmanager
    def temporary_file(
        self,
        suffix: str = ".tmp",
        prefix: str = "ocr_test_",
        content: Optional[Union[str, bytes]] = None
    ) -> Iterator[Path]:
        """
        一時ファイルの作成と自動クリーンアップ
        
        Args:
            suffix: ファイル拡張子
            prefix: ファイル名のプレフィックス
            content: ファイル内容
            
        Yields:
            Path: 一時ファイルのパス
        """
        temp_file = None
        try:
            # 一時ファイル作成
            fd, temp_path = tempfile.mkstemp(suffix=suffix, prefix=prefix)
            temp_file = Path(temp_path)
            
            # ファイルディスクリプターを閉じる
            os.close(fd)
            
            # 内容を書き込み
            if content is not None:
                if isinstance(content, str):
                    temp_file.write_text(content, encoding='utf-8')
                else:
                    temp_file.write_bytes(content)
            
            self._temp_files.append(temp_file)
            yield temp_file
            
        finally:
            if temp_file and temp_file.exists():
                try:
                    temp_file.unlink()
                    if temp_file in self._temp_files:
                        self._temp_files.remove(temp_file)
                except Exception as e:
                    if self._debug_mode:
                        print(f"一時ファイル削除エラー: {e}")
    
    def create_test_directory_structure(
        self,
        base_path: Path,
        structure: Dict[str, Any]
    ) -> Path:
        """
        テスト用ディレクトリ構造を作成
        
        Args:
            base_path: ベースパス
            structure: ディレクトリ構造の定義
            
        Returns:
            Path: 作成されたベースディレクトリのパス
        """
        try:
            base_path.mkdir(parents=True, exist_ok=True)
            
            def create_structure(current_path: Path, struct: Dict[str, Any]):
                for name, content in struct.items():
                    item_path = current_path / name
                    
                    if isinstance(content, dict):
                        # ディレクトリ
                        item_path.mkdir(exist_ok=True)
                        create_structure(item_path, content)
                    else:
                        # ファイル
                        if isinstance(content, str):
                            item_path.write_text(content, encoding='utf-8')
                        elif isinstance(content, bytes):
                            item_path.write_bytes(content)
                        else:
                            # その他の場合はJSON形式で保存
                            item_path.write_text(json.dumps(content, indent=2), encoding='utf-8')
            
            create_structure(base_path, structure)
            return base_path
            
        except Exception as e:
            raise OCRTestUtilsError(f"ディレクトリ構造作成エラー: {str(e)}") from e
    
    def calculate_file_hash(self, file_path: Path, algorithm: str = "sha256") -> str:
        """
        ファイルのハッシュ値を計算
        
        Args:
            file_path: ファイルパス
            algorithm: ハッシュアルゴリズム
            
        Returns:
            str: ハッシュ値
        """
        try:
            hasher = hashlib.new(algorithm)
            
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)
            
            return hasher.hexdigest()
            
        except Exception as e:
            raise OCRTestUtilsError(f"ハッシュ計算エラー: {str(e)}") from e
    
    def compare_files(self, file1: Path, file2: Path) -> Dict[str, Any]:
        """
        ファイルの比較
        
        Args:
            file1: 比較ファイル1
            file2: 比較ファイル2
            
        Returns:
            Dict[str, Any]: 比較結果
        """
        try:
            if not file1.exists():
                return {"error": f"ファイルが見つかりません: {file1}"}
            
            if not file2.exists():
                return {"error": f"ファイルが見つかりません: {file2}"}
            
            # サイズ比較
            size1 = file1.stat().st_size
            size2 = file2.stat().st_size
            
            # ハッシュ比較
            hash1 = self.calculate_file_hash(file1)
            hash2 = self.calculate_file_hash(file2)
            
            return {
                "files_identical": hash1 == hash2,
                "size_match": size1 == size2,
                "file1_size": size1,
                "file2_size": size2,
                "file1_hash": hash1,
                "file2_hash": hash2
            }
            
        except Exception as e:
            return {"error": f"ファイル比較エラー: {str(e)}"}
    
    def backup_file(self, file_path: Path, backup_dir: Optional[Path] = None) -> Path:
        """
        ファイルのバックアップ作成
        
        Args:
            file_path: バックアップ対象ファイル
            backup_dir: バックアップディレクトリ
            
        Returns:
            Path: バックアップファイルのパス
        """
        try:
            if not file_path.exists():
                raise OCRTestUtilsError(f"バックアップ対象ファイルが見つかりません: {file_path}")
            
            if backup_dir is None:
                backup_dir = file_path.parent / "backups"
            
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            # タイムスタンプ付きのバックアップファイル名
            timestamp = int(time.time())
            backup_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
            backup_path = backup_dir / backup_name
            
            # ファイルコピー
            shutil.copy2(file_path, backup_path)
            
            return backup_path
            
        except Exception as e:
            raise OCRTestUtilsError(f"バックアップ作成エラー: {str(e)}") from e
    
    def restore_file(self, backup_path: Path, original_path: Path) -> bool:
        """
        ファイルの復元
        
        Args:
            backup_path: バックアップファイルパス
            original_path: 復元先パス
            
        Returns:
            bool: 復元成功フラグ
        """
        try:
            if not backup_path.exists():
                raise OCRTestUtilsError(f"バックアップファイルが見つかりません: {backup_path}")
            
            # 元ファイルが存在する場合はバックアップ
            if original_path.exists():
                temp_backup = self.backup_file(original_path)
            
            # 復元
            shutil.copy2(backup_path, original_path)
            
            return True
            
        except Exception as e:
            if self._debug_mode:
                print(f"ファイル復元エラー: {e}")
            return False
    
    def cleanup_temp_resources(self):
        """一時リソースのクリーンアップ"""
        cleanup_errors = []
        
        # 一時ファイルの削除
        for temp_file in self._temp_files.copy():
            try:
                if temp_file.exists():
                    temp_file.unlink()
                self._temp_files.remove(temp_file)
            except Exception as e:
                cleanup_errors.append(f"ファイル削除エラー {temp_file}: {e}")
        
        # 一時ディレクトリの削除
        for temp_dir in self._temp_directories.copy():
            try:
                if temp_dir.exists():
                    shutil.rmtree(temp_dir)
                self._temp_directories.remove(temp_dir)
            except Exception as e:
                cleanup_errors.append(f"ディレクトリ削除エラー {temp_dir}: {e}")
        
        if cleanup_errors and self._debug_mode:
            for error in cleanup_errors:
                print(error)
    
    def safe_file_operation(self, operation: callable, *args, **kwargs) -> Dict[str, Any]:
        """
        安全なファイル操作の実行
        
        Args:
            operation: 実行する操作
            *args: 操作の引数
            **kwargs: 操作のキーワード引数
            
        Returns:
            Dict[str, Any]: 操作結果
        """
        try:
            start_time = time.time()
            result = operation(*args, **kwargs)
            end_time = time.time()
            
            return {
                "success": True,
                "result": result,
                "execution_time": end_time - start_time,
                "error": None
            }
            
        except Exception as e:
            return {
                "success": False,
                "result": None,
                "execution_time": 0,
                "error": str(e),
                "traceback": traceback.format_exc() if self._debug_mode else None
            }
    
    def create_test_config_file(
        self,
        config_data: Dict[str, Any],
        file_path: Path
    ) -> Path:
        """
        テスト用設定ファイルの作成
        
        Args:
            config_data: 設定データ
            file_path: ファイルパス
            
        Returns:
            Path: 作成されたファイルのパス
        """
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
            
            return file_path
            
        except Exception as e:
            raise OCRTestUtilsError(f"設定ファイル作成エラー: {str(e)}") from e
    
    def validate_test_environment(self) -> Dict[str, Any]:
        """
        テスト環境の検証
        
        Returns:
            Dict[str, Any]: 検証結果
        """
        validation_results = {}
        
        # ディスク容量チェック
        try:
            import shutil
            disk_usage = shutil.disk_usage(".")
            free_space_gb = disk_usage.free / (1024**3)
            validation_results["disk_space"] = {
                "free_gb": round(free_space_gb, 2),
                "sufficient": free_space_gb > 1.0  # 1GB以上
            }
        except Exception as e:
            validation_results["disk_space"] = {"error": str(e)}
        
        # 書き込み権限チェック
        try:
            with tempfile.NamedTemporaryFile() as tmp:
                validation_results["write_permission"] = True
        except Exception:
            validation_results["write_permission"] = False
        
        # 一時ディレクトリアクセスチェック
        try:
            temp_dir = Path(tempfile.gettempdir())
            validation_results["temp_directory"] = {
                "path": str(temp_dir),
                "exists": temp_dir.exists(),
                "writable": temp_dir.is_dir() and os.access(temp_dir, os.W_OK)
            }
        except Exception as e:
            validation_results["temp_directory"] = {"error": str(e)}
        
        return validation_results
    
    def set_debug_mode(self, enabled: bool):
        """デバッグモードの設定"""
        self._debug_mode = enabled
    
    def get_temp_resource_count(self) -> Dict[str, int]:
        """一時リソースの数を取得"""
        return {
            "temp_files": len(self._temp_files),
            "temp_directories": len(self._temp_directories)
        }
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup_temp_resources()