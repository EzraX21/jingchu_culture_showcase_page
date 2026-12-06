"""轻量限流：滑动窗口计数，线程安全，进程内。

用于保护写接口（如资源包发布）不被暴力调用。生产环境若有网关/Redis，
应在更外层做全局限流；这里提供单实例可用的兜底。
"""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Deque

_LOCK = threading.RLock()
_HITS: dict[str, Deque[float]] = {}
_MAX_KEYS = 5000


def allow(key: str, *, limit: int, window_seconds: float) -> bool:
    """在 window_seconds 内最多允许 limit 次；超限返回 False。"""
    if limit <= 0:
        return True
    now = time.monotonic()
    cutoff = now - window_seconds
    with _LOCK:
        bucket = _HITS.get(key)
        if bucket is None:
            if len(_HITS) >= _MAX_KEYS:
                _HITS.clear()
            bucket = deque()
            _HITS[key] = bucket
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True


def reset(key: str | None = None) -> None:
    with _LOCK:
        if key is None:
            _HITS.clear()
        else:
            _HITS.pop(key, None)
