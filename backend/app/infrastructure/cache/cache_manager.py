from __future__ import annotations

import hashlib
import pickle
import threading
import time
from pathlib import Path
from typing import Callable, Generic, TypeVar

T = TypeVar("T")


class PersistentTTLCache(Generic[T]):
    """Disk-backed cache with in-memory hot storage for API-heavy workloads."""

    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self._memory_cache: dict[str, tuple[float, T]] = {}
        self._lock = threading.Lock()

    def _file_path(self, key: str) -> Path:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        return self.root_dir / f"{digest}.pkl"

    def get_or_set(self, key: str, ttl_seconds: int, loader: Callable[[], T]) -> T:
        now = time.time()

        with self._lock:
            if key in self._memory_cache:
                expires_at, value = self._memory_cache[key]
                if expires_at > now:
                    return value
                del self._memory_cache[key]

        path = self._file_path(key)
        if path.exists():
            try:
                with path.open("rb") as file_obj:
                    expires_at, value = pickle.load(file_obj)
                if expires_at > now:
                    with self._lock:
                        self._memory_cache[key] = (expires_at, value)
                    return value
            except (pickle.PickleError, EOFError, ValueError):
                path.unlink(missing_ok=True)

        value = loader()
        expires_at = now + ttl_seconds
        with self._lock:
            self._memory_cache[key] = (expires_at, value)
        try:
            with path.open("wb") as file_obj:
                pickle.dump((expires_at, value), file_obj)
        except Exception:
            path.unlink(missing_ok=True)
        self._garbage_collect()
        return value

    def _garbage_collect(self, max_files: int = 1000) -> None:
        files = sorted(
            self.root_dir.glob("*.pkl"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for stale_file in files[max_files:]:
            stale_file.unlink(missing_ok=True)

    def clear(self) -> None:
        with self._lock:
            self._memory_cache.clear()
        for path in self.root_dir.glob("*.pkl"):
            path.unlink(missing_ok=True)
