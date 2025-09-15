"""
FileManagerクラスの単体テスト

ファイル操作、ファイル名サニタイズ、重複処理をテストします。
"""

import unittest
import tempfile
from pathlib import Path
import sys
import os

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.file.file_manager import FileManager, FileManagerError


class TestFileManager(unittest.TestCase):
    """FileManagerのテストクラス"""
    
    def setUp(self):
        """各テストの前に実行される準備処理"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.file_manager = FileManager()
    
    def tearDown(self):
        """各テストの後に実行される後処理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_sanitize_filename_basic(self):
        """基本的なファイル名サニタイズテスト"""
        # 無効な文字を含むファイル名
        unsafe_filename = "test<>:\"/\\|?*.txt"
        safe_filename = self.file_manager.sanitize_filename(unsafe_filename)
        
        # 無効な文字が除去または置換されていることを確認
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            self.assertNotIn(char, safe_filename)
    
    def test_sanitize_filename_japanese(self):
        """日本語ファイル名のサニタイズテスト"""
        japanese_filename = "契約書_田中太郎.pdf"
        safe_filename = self.file_manager.sanitize_filename(japanese_filename)
        
        # 日本語文字が保持されていることを確認
        self.assertEqual(safe_filename, "契約書_田中太郎.pdf")
    
    def test_sanitize_filename_empty(self):
        """空のファイル名のサニタイズテスト"""
        empty_filename = ""
        safe_filename = self.file_manager.sanitize_filename(empty_filename)
        
        # デフォルトのファイル名が設定されることを確認
        self.assertNotEqual(safe_filename, "")
        self.assertTrue(len(safe_filename) > 0)

    def test_generate_unique_filename(self):
        """一意なファイル名生成テスト"""
        base = self.temp_dir / 'file.txt'
        base.write_text('a')
        unique = self.file_manager.generate_unique_filename(self.temp_dir, base.name)
        self.assertNotEqual(unique, base.name)
        self.assertFalse((self.temp_dir / unique).exists())

    def test_create_and_delete_directory(self):
        """ディレクトリ作成・空ディレクトリ削除テスト"""
        new_dir = self.temp_dir / 'subdir'
        self.file_manager.create_directory(new_dir)
        self.assertTrue(new_dir.exists())
        self.file_manager.cleanup_empty_directories(self.temp_dir)
        self.assertFalse(new_dir.exists())

    def test_write_and_read_file(self):
        """ファイル書き込み・読み込みテスト"""
        file_path = self.temp_dir / 'test.txt'
        self.file_manager.write_file(file_path, 'hello')
        content = self.file_manager.read_file(file_path)
        self.assertEqual(content, 'hello')

    def test_copy_and_move_file(self):
        """ファイルコピー・移動テスト"""
        src = self.temp_dir / 'src.txt'
        dst = self.temp_dir / 'dst.txt'
        src.write_text('abc')
        self.file_manager.copy_file(src, dst)
        self.assertTrue(dst.exists() and dst.read_text() == 'abc')
        moved = self.temp_dir / 'moved.txt'
        self.file_manager.move_file(dst, moved)
        self.assertTrue(moved.exists() and not dst.exists())

    def test_delete_file(self):
        """ファイル削除テスト"""
        f = self.temp_dir / 'del.txt'
        f.write_text('x')
        self.file_manager.delete_file(f)
        self.assertFalse(f.exists())

    def test_get_file_info(self):
        """ファイル情報取得テスト"""
        f = self.temp_dir / 'info.txt'
        f.write_text('data')
        info = self.file_manager.get_file_info(f)
        self.assertEqual(info['name'], 'info.txt')
        self.assertEqual(info['size'], 4)

    def test_list_files(self):
        """ファイル一覧取得テスト"""
        (self.temp_dir / 'a.txt').write_text('1')
        (self.temp_dir / 'b.txt').write_text('2')
        files = self.file_manager.list_files(self.temp_dir)
        names = [p.name for p in files]
        self.assertIn('a.txt', names)
        self.assertIn('b.txt', names)

    def test_backup_file(self):
        """バックアップファイル作成テスト"""
        f = self.temp_dir / 'bk.txt'
        f.write_text('backup')
        backup = self.file_manager.backup_file(f)
        self.assertTrue(backup.exists())
        self.assertEqual(backup.read_text(), 'backup')

    def test_get_available_space(self):
        """空き容量取得テスト"""
        space = self.file_manager.get_available_space(self.temp_dir)
        self.assertIsInstance(space, dict)
        self.assertIn('free_bytes', space)
        self.assertGreater(space['free_bytes'], 0)

    def test_is_safe_path(self):
        """パス安全性検証テスト"""
        safe = self.temp_dir / 'safe.txt'
        unsafe = '/etc/passwd' if os.name != 'nt' else 'C:\\Windows\\system32\\drivers\\etc\\hosts'
        self.assertTrue(self.file_manager.is_safe_path(safe, self.temp_dir))
        self.assertFalse(self.file_manager.is_safe_path(Path(unsafe), self.temp_dir))

    def test_ensure_directory_exists(self):
        """ディレクトリ存在保証テスト"""
        new_dir = self.temp_dir / 'ensure'
        self.file_manager.ensure_directory_exists(new_dir)
        self.assertTrue(new_dir.exists())

    def test_create_unique_filename(self):
        """一意ファイル名生成テスト"""
        f = self.temp_dir / 'uniq.txt'
        f.write_text('x')
        unique = self.file_manager.create_unique_filename(f.name, self.temp_dir)
        self.assertNotEqual(unique, f.name)

    def test_error_on_invalid_path(self):
        """無効パス例外テスト"""
        with self.assertRaises(FileManagerError):
            self.file_manager.read_file(Path('/invalid/path/doesnotexist.txt'))

    def test_str_and_repr(self):
        s = str(self.file_manager)
        r = repr(self.file_manager)
        self.assertIn('FileManager', s)
        self.assertIn('FileManager', r)
    
    def test_sanitize_filename_only_invalid_chars(self):
        """無効な文字のみのファイル名テスト"""
        invalid_only = "<>:\"/\\|?*"
        safe_filename = self.file_manager.sanitize_filename(invalid_only)
        
        # 有効なファイル名が生成されることを確認
        self.assertNotEqual(safe_filename, "")
        self.assertTrue(len(safe_filename) > 0)
    
    def test_create_unique_filename_no_duplicate(self):
        """重複なしでの一意ファイル名生成テスト"""
        base_filename = "test.pdf"
        target_dir = self.temp_dir
        
        unique_filename = self.file_manager.create_unique_filename(base_filename, target_dir)
        
        # 元のファイル名がそのまま返されることを確認
        self.assertEqual(unique_filename, "test.pdf")
    
    def test_create_unique_filename_with_duplicate(self):
        """重複ありでの一意ファイル名生成テスト"""
        base_filename = "test.pdf"
        target_dir = self.temp_dir
        
        # 重複ファイルを作成
        (target_dir / base_filename).touch()
        
        unique_filename = self.file_manager.create_unique_filename(base_filename, target_dir)
        
        # 連番が付加されていることを確認
        self.assertNotEqual(unique_filename, base_filename)
        self.assertTrue(unique_filename.startswith("test_"))
        self.assertTrue(unique_filename.endswith(".pdf"))
    
    def test_create_unique_filename_multiple_duplicates(self):
        """複数重複での一意ファイル名生成テスト"""
        base_filename = "test.pdf"
        target_dir = self.temp_dir
        
        # 複数の重複ファイルを作成
        (target_dir / "test.pdf").touch()
        (target_dir / "test_1.pdf").touch()
        (target_dir / "test_2.pdf").touch()
        
        unique_filename = self.file_manager.create_unique_filename(base_filename, target_dir)
        
        # 次の連番が付加されていることを確認
        self.assertEqual(unique_filename, "test_3.pdf")
    
    def test_ensure_directory_exists_new(self):
        """新規ディレクトリ作成テスト"""
        new_dir = self.temp_dir / "new_directory"
        
        # ディレクトリが存在しないことを確認
        self.assertFalse(new_dir.exists())
        
        self.file_manager.ensure_directory_exists(new_dir)
        
        # ディレクトリが作成されていることを確認
        self.assertTrue(new_dir.exists())
        self.assertTrue(new_dir.is_dir())
    
    def test_ensure_directory_exists_existing(self):
        """既存ディレクトリの確認テスト"""
        existing_dir = self.temp_dir / "existing"
        existing_dir.mkdir()
        
        # エラーが発生しないことを確認
        try:
            self.file_manager.ensure_directory_exists(existing_dir)
        except Exception as e:
            self.fail(f"既存ディレクトリでエラーが発生: {e}")
    
    def test_ensure_directory_exists_nested(self):
        """ネストしたディレクトリ作成テスト"""
        nested_dir = self.temp_dir / "level1" / "level2" / "level3"
        
        self.file_manager.ensure_directory_exists(nested_dir)
        
        # 全てのレベルのディレクトリが作成されていることを確認
        self.assertTrue(nested_dir.exists())
        self.assertTrue(nested_dir.is_dir())
    
    def test_is_safe_path_valid(self):
        """安全なパスの検証テスト"""
        safe_paths = [
            self.temp_dir / "normal_file.pdf",
            self.temp_dir / "subfolder" / "file.pdf",
            self.temp_dir / "日本語ファイル.pdf"
        ]
        
        for path in safe_paths:
            self.assertTrue(self.file_manager.is_safe_path(path, self.temp_dir))
    
    def test_is_safe_path_directory_traversal(self):
        """ディレクトリトラバーサル攻撃の検証テスト"""
        unsafe_paths = [
            "../../../etc/passwd",
            "..\\..\\windows\\system32\\config",
            self.temp_dir.parent / "outside_file.txt"
        ]
        
        for path in unsafe_paths:
            self.assertFalse(self.file_manager.is_safe_path(path, self.temp_dir))
    
    def test_copy_file_basic(self):
        """基本的なファイルコピーテスト"""
        # ソースファイルを作成
        source_file = self.temp_dir / "source.txt"
        source_content = "テストファイルの内容"
        source_file.write_text(source_content, encoding='utf-8')
        
        # コピー先の設定
        dest_file = self.temp_dir / "destination.txt"
        
        # ファイルコピーを実行
        self.file_manager.copy_file(source_file, dest_file)
        
        # コピーが成功していることを確認
        self.assertTrue(dest_file.exists())
        self.assertEqual(dest_file.read_text(encoding='utf-8'), source_content)
    
    def test_copy_file_with_overwrite(self):
        """上書きオプション付きファイルコピーテスト"""
        # ソースファイルを作成
        source_file = self.temp_dir / "source.txt"
        source_content = "新しい内容"
        source_file.write_text(source_content, encoding='utf-8')
        
        # 既存のコピー先ファイルを作成
        dest_file = self.temp_dir / "destination.txt"
        dest_file.write_text("古い内容", encoding='utf-8')
        
        # 上書きコピーを実行
        self.file_manager.copy_file(source_file, dest_file, overwrite=True)
        
        # 内容が更新されていることを確認
        self.assertEqual(dest_file.read_text(encoding='utf-8'), source_content)
    
    def test_copy_file_no_overwrite(self):
        """上書き禁止ファイルコピーテスト"""
        # ソースファイルを作成
        source_file = self.temp_dir / "source.txt"
        source_file.write_text("新しい内容", encoding='utf-8')
        
        # 既存のコピー先ファイルを作成
        dest_file = self.temp_dir / "destination.txt"
        original_content = "古い内容"
        dest_file.write_text(original_content, encoding='utf-8')
        
        # 上書き禁止でコピーを実行
        with self.assertRaises(FileManagerError):
            self.file_manager.copy_file(source_file, dest_file, overwrite=False)
        
        # 元の内容が保持されていることを確認
        self.assertEqual(dest_file.read_text(encoding='utf-8'), original_content)
    
    def test_move_file_basic(self):
        """基本的なファイル移動テスト"""
        # ソースファイルを作成
        source_file = self.temp_dir / "source.txt"
        content = "移動テスト"
        source_file.write_text(content, encoding='utf-8')
        
        # 移動先の設定
        dest_file = self.temp_dir / "moved.txt"
        
        # ファイル移動を実行
        self.file_manager.move_file(source_file, dest_file)
        
        # 移動が成功していることを確認
        self.assertFalse(source_file.exists())
        self.assertTrue(dest_file.exists())
        self.assertEqual(dest_file.read_text(encoding='utf-8'), content)
    
    def test_delete_file_existing(self):
        """既存ファイルの削除テスト"""
        # テストファイルを作成
        test_file = self.temp_dir / "delete_me.txt"
        test_file.write_text("削除予定", encoding='utf-8')
        
        # ファイルが存在することを確認
        self.assertTrue(test_file.exists())
        
        # ファイル削除を実行
        self.file_manager.delete_file(test_file)
        
        # ファイルが削除されていることを確認
        self.assertFalse(test_file.exists())
    
    def test_delete_file_nonexistent(self):
        """存在しないファイルの削除テスト"""
        # 存在しないファイルパス
        nonexistent_file = self.temp_dir / "nonexistent.txt"
        
        # エラーが発生しないことを確認（ignore_errors=True）
        try:
            self.file_manager.delete_file(nonexistent_file, ignore_errors=True)
        except Exception as e:
            self.fail(f"存在しないファイルの削除でエラーが発生: {e}")
        
        # エラーが発生することを確認（ignore_errors=False）
        with self.assertRaises(FileManagerError):
            self.file_manager.delete_file(nonexistent_file, ignore_errors=False)
    
    def test_get_file_info(self):
        """ファイル情報取得テスト"""
        # テストファイルを作成
        test_file = self.temp_dir / "info_test.txt"
        content = "ファイル情報テスト"
        test_file.write_text(content, encoding='utf-8')
        
        # ファイル情報を取得
        file_info = self.file_manager.get_file_info(test_file)
        
        # 情報が正しく取得されていることを確認
        self.assertEqual(file_info['name'], "info_test.txt")
        self.assertEqual(file_info['size'], len(content.encode('utf-8')))
        self.assertTrue(file_info['exists'])
        self.assertIsNotNone(file_info['modified_time'])
        self.assertIsNotNone(file_info['created_time'])
    
    def test_cleanup_empty_directories(self):
        """空ディレクトリのクリーンアップテスト"""
        # 空のディレクトリ構造を作成
        empty_dir1 = self.temp_dir / "empty1"
        empty_dir2 = self.temp_dir / "empty2" / "nested_empty"
        non_empty_dir = self.temp_dir / "non_empty"
        
        empty_dir1.mkdir()
        empty_dir2.mkdir(parents=True)
        non_empty_dir.mkdir()
        
        # non_empty_dirにファイルを作成
        (non_empty_dir / "file.txt").write_text("内容", encoding='utf-8')
        
        # クリーンアップを実行
        removed_count = self.file_manager.cleanup_empty_directories(self.temp_dir)
        
        # 空のディレクトリが削除され、ファイルありディレクトリは保持されることを確認
        self.assertFalse(empty_dir1.exists())
        self.assertFalse(empty_dir2.exists())
        self.assertTrue(non_empty_dir.exists())
        self.assertGreater(removed_count, 0)


if __name__ == '__main__':
    unittest.main()
