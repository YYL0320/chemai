"""core/ratelimit seam:锁定/解锁/成功重置(默认值 #5,任务 5.4"窗口期后恢复")。"""

from __future__ import annotations

import time

import pytest

from app.core import ratelimit
from app.core.ratelimit import is_locked, record_failure, record_success, reset_all


@pytest.fixture(autouse=True)
def _clean():
    reset_all()
    yield
    reset_all()


def test_locks_after_max_failures():
    for _ in range(5):
        record_failure("k")
    assert is_locked("k") is True


def test_unlocks_after_window(monkeypatch):
    for _ in range(5):
        record_failure("k")
    assert is_locked("k") is True

    real_time = time.time
    monkeypatch.setattr(ratelimit.time, "time", lambda: real_time() + 901)
    assert is_locked("k") is False  # 15 分钟窗口过后解锁


def test_success_resets_failures():
    record_failure("k")
    record_failure("k")
    record_success("k")
    for _ in range(4):
        record_failure("k")
    assert is_locked("k") is False  # 未达 5 次:成功清零后 4 次不锁


def test_keys_are_independent():
    for _ in range(5):
        record_failure("a")
    assert is_locked("a") is True
    assert is_locked("b") is False
