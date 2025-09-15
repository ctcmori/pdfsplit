"""
Tesseract用カスタム辞書管理モジュール

このモジュールは、OCR精度向上のためのTesseract辞書機能を提供します。
- カスタム辞書の作成・管理・更新
- split_markerの自動検出と辞書への追加
- 動的学習機能とファイル管理

目的: 特定パターンのOCR精度向上とsplit_marker認識の強化
"""

import os
import re
import tempfile
import shutil
from pathlib import Path
from typing import List, Set, Optional, Tuple, Dict, Any
from dataclasses import dataclass
import logging

from ..config.config_manager import ConfigManager
from ..file.file_manager import FileManager


@dataclass
class DictionaryEntry:
    """辞書エントリを表すデータクラス"""
    word: str
    confidence_boost: float = 1.0  # Tesseract confidence値の向上度
    category: str = "general"  # エントリのカテゴリ（general, split_marker, etc.）
    usage_count: int = 0  # 使用回数（動的学習用）
    source: str = "manual"  # 追加元（manual, auto_detected, learning）
    
    def __post_init__(self):
        """入力値の検証とフォーマット"""
        self.word = self.word.strip()
        if not self.word:
            raise ValueError("辞書エントリの単語は空にできません")
        
        if self.confidence_boost < 0:
            self.confidence_boost = 0.0
        elif self.confidence_boost > 10.0:  # Tesseractの最大値制限
            self.confidence_boost = 10.0


@dataclass
class DictionaryStats:
    """辞書統計情報"""
    total_entries: int
    split_marker_entries: int
    general_entries: int
    learning_entries: int
    last_updated: str
    file_size_bytes: int
    dictionary_file_path: str


class DictionaryManager:
    """
    Tesseract用カスタム辞書管理器
    
    機能:
    - Tesseract辞書ファイルの作成・管理・更新
    - split_markerの自動検出と辞書への追加
    - 動的学習機能とパフォーマンス追跡
    """
    
    def __init__(self, config_manager: ConfigManager, file_manager: FileManager):
        """
        DictionaryManagerの初期化
        
        Args:
            config_manager: 設定管理器
            file_manager: ファイル管理器
        """
        self.config_manager = config_manager
        self.file_manager = file_manager
        self.logger = logging.getLogger(__name__)
        
        # 設定から辞書ディレクトリを取得
        self.dictionary_dir = self._get_dictionary_directory()
        self.dictionary_file = self.dictionary_dir / "custom_dictionary.txt"
        self.backup_dir = self.dictionary_dir / "backups"
        
        # 辞書エントリのメモリキャッシュ
        self._dictionary_cache: Dict[str, DictionaryEntry] = {}
        self._cache_dirty = True
        
        # 初期化
        self._initialize_directories()
        self._load_dictionary_cache()
    
    def _get_dictionary_directory(self) -> Path:
        """辞書ディレクトリのパスを取得"""
        base_dir = Path(self.config_manager.folders.output_folder).parent / "tesseract_dictionaries"
        return base_dir
    
    def _initialize_directories(self):
        """必要なディレクトリの作成"""
        try:
            self.dictionary_dir.mkdir(parents=True, exist_ok=True)
            self.backup_dir.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"辞書ディレクトリを初期化: {self.dictionary_dir}")
        except Exception as e:
            self.logger.error(f"辞書ディレクトリの初期化に失敗: {e}")
            raise
    
    def _load_dictionary_cache(self):
        """辞書ファイルからキャッシュへロード"""
        self._dictionary_cache.clear()
        
        if not self.dictionary_file.exists():
            self.logger.info("辞書ファイルが存在しません。新規作成します。")
            self._create_initial_dictionary()
            return
        
        try:
            with open(self.dictionary_file, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    # Tesseract辞書形式: word [confidence] [category] [usage_count] [source]
                    parts = line.split('\t')
                    if len(parts) < 1:
                        continue
                    
                    word = parts[0]
                    confidence_boost = float(parts[1]) if len(parts) > 1 else 1.0
                    category = parts[2] if len(parts) > 2 else "general"
                    usage_count = int(parts[3]) if len(parts) > 3 else 0
                    source = parts[4] if len(parts) > 4 else "manual"
                    
                    entry = DictionaryEntry(
                        word=word,
                        confidence_boost=confidence_boost,
                        category=category,
                        usage_count=usage_count,
                        source=source
                    )
                    
                    self._dictionary_cache[word] = entry
            
            self._cache_dirty = False
            self.logger.info(f"辞書キャッシュをロード: {len(self._dictionary_cache)} エントリ")
            
        except Exception as e:
            self.logger.error(f"辞書ファイルの読み込みに失敗: {e}")
            # エラー時は空の辞書で初期化
            self._create_initial_dictionary()
    
    def _create_initial_dictionary(self):
        """初期辞書ファイルの作成"""
        try:
            split_marker = self.config_manager.processing.split_marker
            
            # 正規表現からキーワードを抽出
            split_keywords = self._extract_keywords_from_pattern(split_marker)
            
            initial_entries = []
            
            # split_marker関連の基本エントリ
            for keyword in split_keywords:
                entry = DictionaryEntry(
                    word=keyword,
                    confidence_boost=2.0,
                    category="split_marker",
                    source="auto_detected"
                )
                initial_entries.append(entry)
                self._dictionary_cache[keyword] = entry
            
            # 一般的なOCR誤認識対策エントリ
            common_corrections = [
                ("分割", 1.5, "split_marker"),
                ("区切り", 1.5, "split_marker"),
                ("ページ", 1.5, "split_marker"),
                ("＠", 2.0, "split_marker"),  # 全角アットマーク
                ("@", 2.0, "split_marker"),   # 半角アットマーク
            ]
            
            for word, boost, category in common_corrections:
                if word not in self._dictionary_cache:
                    entry = DictionaryEntry(
                        word=word,
                        confidence_boost=boost,
                        category=category,
                        source="auto_detected"
                    )
                    initial_entries.append(entry)
                    self._dictionary_cache[word] = entry
            
            # 辞書ファイルに保存
            self._save_dictionary_to_file()
            self.logger.info(f"初期辞書を作成: {len(initial_entries)} エントリ")
            
        except Exception as e:
            self.logger.error(f"初期辞書の作成に失敗: {e}")
            raise
    
    def _extract_keywords_from_pattern(self, pattern: str) -> List[str]:
        """正規表現パターンからキーワードを抽出"""
        keywords = []
        
        # 基本的な文字列部分を抽出
        # 正規表現の特殊文字を除去して実際のテキスト部分を取得
        cleaned_pattern = re.sub(r'[.*+?^${}()|[\]\\]', ' ', pattern)
        
        # 意味のある単語を抽出
        words = cleaned_pattern.split()
        for word in words:
            word = word.strip()
            if len(word) >= 2:  # 2文字以上の単語のみ
                keywords.append(word)
        
        # パターン固有のキーワードも追加
        if "@" in pattern or "＠" in pattern:
            keywords.extend(["@", "＠"])
        
        if "分割" in pattern:
            keywords.append("分割")
        
        if "区切り" in pattern:
            keywords.append("区切り")
            
        if "ページ" in pattern:
            keywords.append("ページ")
        
        return list(set(keywords))  # 重複除去
    
    def check_and_add_split_marker(self) -> bool:
        """
        現在の設定のsplit_markerを確認し、辞書に追加
        
        Returns:
            bool: 新しいエントリが追加された場合True
        """
        try:
            split_marker = self.config_manager.processing.split_marker
            
            # パターンからキーワードを抽出
            keywords = self._extract_keywords_from_pattern(split_marker)
            
            added_count = 0
            for keyword in keywords:
                if keyword not in self._dictionary_cache:
                    entry = DictionaryEntry(
                        word=keyword,
                        confidence_boost=2.0,
                        category="split_marker",
                        source="auto_detected"
                    )
                    
                    self._dictionary_cache[keyword] = entry
                    added_count += 1
                    self.logger.info(f"split_markerキーワードを辞書に追加: {keyword}")
            
            if added_count > 0:
                self._cache_dirty = True
                self._save_dictionary_to_file()
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"split_markerの確認・追加に失敗: {e}")
            return False
    
    def add_entry(self, word: str, confidence_boost: float = 1.0, 
                  category: str = "general", source: str = "manual") -> bool:
        """
        辞書エントリを追加
        
        Args:
            word: 追加する単語
            confidence_boost: 信頼度向上度
            category: カテゴリ
            source: 追加元
            
        Returns:
            bool: 追加が成功した場合True
        """
        try:
            entry = DictionaryEntry(
                word=word,
                confidence_boost=confidence_boost,
                category=category,
                source=source
            )
            
            self._dictionary_cache[word] = entry
            self._cache_dirty = True
            
            self.logger.info(f"辞書エントリを追加: {word} (カテゴリ: {category})")
            return True
            
        except Exception as e:
            self.logger.error(f"辞書エントリの追加に失敗 '{word}': {e}")
            return False
    
    def remove_entry(self, word: str) -> bool:
        """
        辞書エントリを削除
        
        Args:
            word: 削除する単語
            
        Returns:
            bool: 削除が成功した場合True
        """
        if word in self._dictionary_cache:
            del self._dictionary_cache[word]
            self._cache_dirty = True
            self.logger.info(f"辞書エントリを削除: {word}")
            return True
        else:
            self.logger.warning(f"削除対象の辞書エントリが見つかりません: {word}")
            return False
    
    def update_usage_count(self, word: str) -> bool:
        """
        単語の使用回数を更新（動的学習）
        
        Args:
            word: 更新する単語
            
        Returns:
            bool: 更新が成功した場合True
        """
        if word in self._dictionary_cache:
            self._dictionary_cache[word].usage_count += 1
            self._cache_dirty = True
            return True
        return False
    
    def get_tesseract_dictionary_path(self) -> str:
        """
        TesseractのOCR処理で使用する辞書ファイルのパスを取得
        
        Returns:
            str: 辞書ファイルのパス
        """
        if self._cache_dirty:
            self._save_dictionary_to_file()
        
        return str(self.dictionary_file)
    
    def _save_dictionary_to_file(self):
        """辞書キャッシュをファイルに保存"""
        if not self._cache_dirty:
            return
        
        try:
            # バックアップ作成
            if self.dictionary_file.exists():
                self._create_backup()
            
            # 辞書ファイルに保存（Tesseract形式）
            with open(self.dictionary_file, 'w', encoding='utf-8') as f:
                # ヘッダーコメント
                f.write("# Tesseract Custom Dictionary\n")
                f.write("# Format: word[TAB]confidence_boost[TAB]category[TAB]usage_count[TAB]source\n")
                f.write("# Generated by DictionaryManager\n\n")
                
                # エントリをソートして保存（カテゴリ別、使用回数順）
                sorted_entries = sorted(
                    self._dictionary_cache.values(),
                    key=lambda x: (x.category, -x.usage_count, x.word)
                )
                
                for entry in sorted_entries:
                    line = f"{entry.word}\t{entry.confidence_boost}\t{entry.category}\t{entry.usage_count}\t{entry.source}\n"
                    f.write(line)
            
            self._cache_dirty = False
            self.logger.info(f"辞書ファイルを保存: {self.dictionary_file}")
            
        except Exception as e:
            self.logger.error(f"辞書ファイルの保存に失敗: {e}")
            raise
    
    def _create_backup(self):
        """辞書ファイルのバックアップを作成"""
        try:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = self.backup_dir / f"dictionary_backup_{timestamp}.txt"
            
            shutil.copy2(self.dictionary_file, backup_file)
            self.logger.info(f"辞書バックアップを作成: {backup_file}")
            
            # 古いバックアップをクリーンアップ（最新5個まで保持）
            self._cleanup_old_backups()
            
        except Exception as e:
            self.logger.warning(f"辞書バックアップの作成に失敗: {e}")
    
    def _cleanup_old_backups(self, keep_count: int = 5):
        """古いバックアップファイルをクリーンアップ"""
        try:
            backup_files = list(self.backup_dir.glob("dictionary_backup_*.txt"))
            backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            for old_backup in backup_files[keep_count:]:
                old_backup.unlink()
                self.logger.debug(f"古いバックアップを削除: {old_backup}")
                
        except Exception as e:
            self.logger.warning(f"バックアップクリーンアップに失敗: {e}")
    
    def get_dictionary_stats(self) -> DictionaryStats:
        """辞書統計情報を取得"""
        try:
            total_entries = len(self._dictionary_cache)
            split_marker_entries = sum(1 for e in self._dictionary_cache.values() if e.category == "split_marker")
            general_entries = sum(1 for e in self._dictionary_cache.values() if e.category == "general")
            learning_entries = sum(1 for e in self._dictionary_cache.values() if e.source == "learning")
            
            last_updated = ""
            file_size = 0
            if self.dictionary_file.exists():
                import datetime
                mtime = self.dictionary_file.stat().st_mtime
                last_updated = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
                file_size = self.dictionary_file.stat().st_size
            
            return DictionaryStats(
                total_entries=total_entries,
                split_marker_entries=split_marker_entries,
                general_entries=general_entries,
                learning_entries=learning_entries,
                last_updated=last_updated,
                file_size_bytes=file_size,
                dictionary_file_path=str(self.dictionary_file)
            )
            
        except Exception as e:
            self.logger.error(f"辞書統計情報の取得に失敗: {e}")
            raise
    
    def rebuild_dictionary(self) -> bool:
        """
        辞書を再構築（重複除去、最適化）
        
        Returns:
            bool: 再構築が成功した場合True
        """
        try:
            self.logger.info("辞書の再構築を開始")
            
            # 現在の辞書をバックアップ
            if self.dictionary_file.exists():
                self._create_backup()
            
            # split_markerの確認・追加
            self.check_and_add_split_marker()
            
            # キャッシュをファイルに保存
            self._save_dictionary_to_file()
            
            self.logger.info("辞書の再構築が完了")
            return True
            
        except Exception as e:
            self.logger.error(f"辞書の再構築に失敗: {e}")
            return False
    
    def cleanup(self):
        """リソースのクリーンアップ"""
        try:
            if self._cache_dirty:
                self._save_dictionary_to_file()
            self.logger.info("DictionaryManagerのクリーンアップが完了")
        except Exception as e:
            self.logger.error(f"クリーンアップに失敗: {e}")