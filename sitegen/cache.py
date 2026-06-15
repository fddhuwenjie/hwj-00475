"""增量构建与缓存管理"""

import os
import json
import hashlib
import time
from typing import Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, field, asdict


@dataclass
class BuildStats:
    """构建统计信息"""
    total_pages: int = 0
    newly_added: int = 0
    updated: int = 0
    skipped: int = 0
    build_time: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'total_pages': self.total_pages,
            'newly_added': self.newly_added,
            'updated': self.updated,
            'skipped': self.skipped,
            'build_time_seconds': round(self.build_time, 3)
        }

    def print_summary(self):
        """打印构建统计摘要"""
        print("\n" + "=" * 50)
        print("构建统计 / Build Statistics")
        print("=" * 50)
        print(f"  总页面数 / Total pages:    {self.total_pages}")
        print(f"  新增页面 / Newly added:    {self.newly_added}")
        print(f"  更新页面 / Updated:        {self.updated}")
        print(f"  跳过页面 / Skipped:        {self.skipped}")
        print(f"  构建耗时 / Build time:     {self.build_time:.3f}s")
        print("=" * 50)


@dataclass
class FileCacheEntry:
    """单个文件的缓存条目"""
    mtime: float = 0.0
    content_hash: str = ""
    last_build_time: float = 0.0


@dataclass
class BuildCache:
    """构建缓存数据"""
    source_hash: str = ""
    template_hash: str = ""
    files: Dict[str, FileCacheEntry] = field(default_factory=dict)
    build_time: float = 0.0


class CacheManager:
    """缓存管理器"""

    CACHE_FILENAME = '.sitegen_cache.json'

    def __init__(self, source_dir: str):
        self.source_dir = os.path.abspath(source_dir)
        self.cache_path = os.path.join(self.source_dir, self.CACHE_FILENAME)
        self.cache = BuildCache()
        self.stats = BuildStats()
        self._build_start_time = 0.0
        self._force_rebuild = False

    def load_cache(self, force: bool = False) -> BuildCache:
        """加载缓存文件"""
        self._force_rebuild = force
        if force:
            print("Force rebuild enabled: ignoring cache")
            self.cache = BuildCache()
            return self.cache

        if os.path.exists(self.cache_path):
            try:
                with open(self.cache_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.cache = BuildCache(
                    source_hash=data.get('source_hash', ''),
                    template_hash=data.get('template_hash', ''),
                    build_time=data.get('build_time', 0.0),
                    files={
                        k: FileCacheEntry(
                            mtime=v.get('mtime', 0.0),
                            content_hash=v.get('content_hash', ''),
                            last_build_time=v.get('last_build_time', 0.0)
                        )
                        for k, v in data.get('files', {}).items()
                    }
                )
                print(f"Loaded cache with {len(self.cache.files)} entries")
            except Exception as e:
                print(f"Warning: Failed to load cache: {e}")
                self.cache = BuildCache()
        else:
            print("No existing cache found, will do full build")
            self.cache = BuildCache()

        return self.cache

    def save_cache(self):
        """保存缓存文件"""
        self.cache.build_time = self.stats.build_time
        data = {
            'source_hash': self.cache.source_hash,
            'template_hash': self.cache.template_hash,
            'build_time': self.cache.build_time,
            'files': {
                k: asdict(v) for k, v in self.cache.files.items()
            }
        }
        try:
            with open(self.cache_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"Cache saved to {self.cache_path}")
        except Exception as e:
            print(f"Warning: Failed to save cache: {e}")

    def clean_cache(self):
        """清理缓存文件"""
        if os.path.exists(self.cache_path):
            try:
                os.remove(self.cache_path)
                print(f"Cache file removed: {self.cache_path}")
            except Exception as e:
                print(f"Warning: Failed to remove cache: {e}")

    def start_build(self):
        """开始构建，记录开始时间"""
        self._build_start_time = time.time()
        self.stats = BuildStats()

    def end_build(self):
        """结束构建，计算耗时"""
        self.stats.build_time = time.time() - self._build_start_time

    def check_templates_changed(self, template_dir: Optional[str]) -> bool:
        """检查模板文件是否有变化。如果有，需要全量重建"""
        if self._force_rebuild:
            return True

        if not template_dir or not os.path.exists(template_dir):
            return False

        current_hash = self._compute_template_dir_hash(template_dir)
        if current_hash != self.cache.template_hash:
            print(f"Templates changed: {template_dir}")
            self.cache.template_hash = current_hash
            return True

        return False

    def _compute_template_dir_hash(self, template_dir: str) -> str:
        """计算模板目录的整体hash"""
        hasher = hashlib.sha256()
        for root, dirs, files in os.walk(template_dir):
            for filename in sorted(files):
                if filename.endswith('.html') or filename.endswith('.css') or filename.endswith('.js'):
                    filepath = os.path.join(root, filename)
                    try:
                        stat = os.stat(filepath)
                        hasher.update(filename.encode('utf-8'))
                        hasher.update(str(stat.st_mtime).encode('utf-8'))
                        hasher.update(str(stat.st_size).encode('utf-8'))
                    except OSError:
                        pass
        return hasher.hexdigest()

    def is_file_changed(self, filepath: str) -> Tuple[bool, str]:
        """检查文件是否有变化。返回 (是否变化, 当前内容hash)"""
        filepath = os.path.abspath(filepath)
        if self._force_rebuild:
            current_hash = self._compute_file_hash(filepath)
            return True, current_hash

        try:
            stat = os.stat(filepath)
            current_mtime = stat.st_mtime
            current_hash = self._compute_file_hash(filepath)

            if filepath in self.cache.files:
                cached = self.cache.files[filepath]
                if cached.mtime == current_mtime and cached.content_hash == current_hash:
                    return False, current_hash

            return True, current_hash

        except OSError as e:
            print(f"Warning: Could not stat file {filepath}: {e}")
            return True, ""

    def update_file_cache(self, filepath: str, content_hash: str):
        """更新文件缓存条目"""
        filepath = os.path.abspath(filepath)
        try:
            mtime = os.path.getmtime(filepath)
        except OSError:
            mtime = time.time()

        self.cache.files[filepath] = FileCacheEntry(
            mtime=mtime,
            content_hash=content_hash,
            last_build_time=time.time()
        )

    def mark_page(self, page_path: str, changed: bool, is_new: bool):
        """标记一个页面的构建状态"""
        self.stats.total_pages += 1
        if is_new:
            self.stats.newly_added += 1
        elif changed:
            self.stats.updated += 1
        else:
            self.stats.skipped += 1

    def cleanup_removed_files(self, current_files: Set[str]):
        """清理已删除文件的缓存条目"""
        removed = set(self.cache.files.keys()) - current_files
        if removed:
            for filepath in removed:
                del self.cache.files[filepath]
            if removed:
                print(f"Cleaned up {len(removed)} removed files from cache")

    @staticmethod
    def _compute_file_hash(filepath: str) -> str:
        """计算文件内容的SHA256 hash"""
        hasher = hashlib.sha256()
        try:
            with open(filepath, 'rb') as f:
                while chunk := f.read(8192):
                    hasher.update(chunk)
        except OSError:
            return ""
        return hasher.hexdigest()
