"""Lightweight in-memory caches for Module 12."""

from __future__ import annotations

import json
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Dict, Optional


class LRUCache:
    def __init__(self, max_size: int) -> None:
        self.max_size = max(1, max_size)
        self._data: "OrderedDict[str, Any]" = OrderedDict()

    def get(self, key: str) -> Optional[Any]:
        if key not in self._data:
            return None
        self._data.move_to_end(key)
        return self._data[key]

    def set(self, key: str, value: Any) -> None:
        if key in self._data:
            self._data.move_to_end(key)
        self._data[key] = value
        if len(self._data) > self.max_size:
            self._data.popitem(last=False)

    def clear(self) -> None:
        self._data.clear()


@dataclass
class CacheManager:
    retrieval_cache: Optional[LRUCache]
    answer_cache: Optional[LRUCache]
    signature: str

    def clear_all(self) -> None:
        if self.retrieval_cache:
            self.retrieval_cache.clear()
        if self.answer_cache:
            self.answer_cache.clear()


_CACHE_MANAGER: Optional[CacheManager] = None


def _config_signature(cfg: Dict[str, Any]) -> str:
    perf = cfg.get("performance", {}) or {}
    return json.dumps(perf, sort_keys=True)


def get_cache_manager(cfg: Dict[str, Any]) -> CacheManager:
    global _CACHE_MANAGER
    signature = _config_signature(cfg)
    if _CACHE_MANAGER is None or _CACHE_MANAGER.signature != signature:
        perf = cfg.get("performance", {}) or {}
        cache_cfg = perf.get("cache", {}) or {}
        retrieval_cfg = cache_cfg.get("retrieval", {}) or {}
        answer_cfg = cache_cfg.get("answer", {}) or {}

        retrieval_cache = None
        if retrieval_cfg.get("enabled", True):
            retrieval_cache = LRUCache(int(retrieval_cfg.get("max_size", 128)))

        answer_cache = None
        if answer_cfg.get("enabled", True):
            answer_cache = LRUCache(int(answer_cfg.get("max_size", 128)))

        _CACHE_MANAGER = CacheManager(
            retrieval_cache=retrieval_cache,
            answer_cache=answer_cache,
            signature=signature,
        )
    return _CACHE_MANAGER


def invalidate_all() -> None:
    global _CACHE_MANAGER
    if _CACHE_MANAGER is not None:
        _CACHE_MANAGER.clear_all()
