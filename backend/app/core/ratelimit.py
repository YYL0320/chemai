"""登录/绑定端点限速(默认值 #5):内存计数,IP+账号双维键。

连续失败 >= 5 次锁 15 分钟;成功重置。多进程部署下失效(设计 Risks 已列,
届时换集中式存储)。
"""

from __future__ import annotations

import time

_MAX_FAILURES = 5
_LOCK_SECONDS = 900  # 15 分钟

_locks: dict[str, float] = {}
_failures: dict[str, int] = {}


def is_locked(key: str) -> bool:
    unlock_at = _locks.get(key)
    if unlock_at is None:
        return False
    if time.time() >= unlock_at:
        _locks.pop(key, None)
        _failures.pop(key, None)
        return False
    return True


def record_failure(key: str) -> None:
    _failures[key] = _failures.get(key, 0) + 1
    if _failures[key] >= _MAX_FAILURES:
        _locks[key] = time.time() + _LOCK_SECONDS


def record_success(key: str) -> None:
    _failures.pop(key, None)


def reset_all() -> None:
    """测试隔离用。"""
    _locks.clear()
    _failures.clear()
