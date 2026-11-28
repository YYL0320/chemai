"""认证豁免清单 —— 默认全拒的显式例外(ADR-0005,默认值 #3)。

精确 (方法, 路径) 匹配:同前缀路径一律不豁免(旧 /api/auth/ 前缀事故的反制)。
新增豁免必须同时更新 22 号文档 §7.1 表格,tests/unit/test_exemption_alignment.py
会把两边的漂移拦在测试阶段。
"""

from __future__ import annotations

EXEMPT_ENDPOINTS: frozenset[tuple[str, str]] = frozenset(
    {
        ("POST", "/api/auth/login"),
        ("POST", "/api/auth/refresh"),
        ("POST", "/api/parent/login"),
        ("POST", "/api/teacher-applications"),
        ("GET", "/health"),
        ("GET", "/docs"),
        ("GET", "/redoc"),
        ("GET", "/openapi.json"),
    }
)


def is_exempt(method: str, path: str) -> bool:
    """精确 (方法, 路径) 匹配;查不到 = 需要认证。"""
    return (method.upper(), path) in EXEMPT_ENDPOINTS
