import os
from pathlib import Path
import pytest

from src.file.file_manager import FileManager, FileOperationError


def test_sanitize_and_unique(tmp_path):
    fm = FileManager(base_directory=tmp_path)

    # sanitize invalid chars and reserved names
    raw = 'CON<>:"|?*\\/ name...'
    sanitized = fm.sanitize_filename(raw)
    assert isinstance(sanitized, str) and sanitized

    # create a file and test unique name generation
    filename = 'example.txt'
    file_path = tmp_path / filename
    file_path.write_text('hello')

    unique = fm.generate_unique_filename(tmp_path, filename)
    assert unique != filename
    assert unique.startswith('example')


def test_write_read_copy_move_delete_and_info(tmp_path):
    fm = FileManager(base_directory=tmp_path)

    src = tmp_path / 'src.txt'
    fm.write_file(src, 'payload')
    assert src.exists()

    content = fm.read_file(src)
    assert content == 'payload'

    # copy
    dest = tmp_path / 'dest' / 'copied.txt'
    copied = fm.copy_file(src, dest)
    assert copied.exists()

    # move
    moved_to = tmp_path / 'moved' / 'moved.txt'
    moved = fm.move_file(copied, moved_to)
    assert moved.exists()

    # get_file_info and get_file_size
    info = fm.get_file_info(moved)
    assert info['exists'] is True
    assert fm.get_file_size(moved) == moved.stat().st_size

    # delete
    fm.delete_file(moved)
    assert not moved.exists()


def test_cleanup_empty_directories(tmp_path):
    fm = FileManager(base_directory=tmp_path)

    base = tmp_path / 'base'
    (base / 'a' / 'b').mkdir(parents=True)
    (base / 'a' / 'b' / 'file.txt').write_text('x')

    # remove file then cleanup
    (base / 'a' / 'b' / 'file.txt').unlink()
    removed = fm.cleanup_empty_directories(base)
    assert isinstance(removed, int)
    assert removed >= 1
