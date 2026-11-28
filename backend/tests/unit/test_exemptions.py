"""core/exemptions seam:豁免清单精确匹配(ADR-0005,默认值 #3)。

这些测试捕获:前缀匹配回潮(旧白名单事故)、方法维度丢失(GET 冒充 POST)、
清单意外扩大。

漏掉:中间件与路由的集成行为(归 tests/integration/test_middleware.py)。
"""

from __future__ import annotations

import pytest

from app.core.exemptions import EXEMPT_ENDPOINTS, is_exempt


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/api/auth/login"),
        ("POST", "/api/auth/refresh"),
        ("POST", "/api/parent/login"),
        ("POST", "/api/teacher-applications"),
        ("GET", "/health"),
        ("GET", "/docs"),
        ("GET", "/redoc"),
        ("GET", "/openapi.json"),
    ],
)
def test_listed_endpoints_are_exempt(method, path):
    assert is_exempt(method, path)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        # 方法维度必须命中:GET 不能冒充 POST 豁免
        ("GET", "/api/auth/login"),
        ("DELETE", "/api/teacher-applications"),
        # 同前缀路径不享受豁免(旧 /api/auth/ 前缀事故的反制)
        ("POST", "/api/auth/logout"),
        ("POST", "/api/auth/login2"),
        ("GET", "/api/auth/anything"),
        ("POST", "/api/teacher-applications/1/approve"),
        # 核心业务面一律不豁免(原型期大名单废弃)
        ("GET", "/api/question/"),
        ("POST", "/api/agent/chat"),
        ("GET", "/api/classes/"),
        ("GET", "/api/ocr/result"),
    ],
)
def test_unlisted_endpoints_are_not_exempt(method, path):
    assert is_exempt(method, path) is False


def test_exemption_list_is_frozen_and_exact_size():
    assert isinstance(EXEMPT_ENDPOINTS, frozenset)
    assert len(EXEMPT_ENDPOINTS) == 8
