"""Utility functions for cleanup tasks used during final integration and release.

This module provides minimal helpers for temporary file cleanup in CI and local runs.
"""

import os
from pathlib import Path


def remove_files_with_suffix(root: Path, suffix: str):
    for p in root.rglob(f'*{suffix}'):
        try:
            p.unlink()
        except Exception:
            continue
