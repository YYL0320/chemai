"""中间件集成:默认全拒在真实应用上生效(ADR-0005)。

这些测试捕获:中间件没装上、豁免路径误拦(全站锁死)、非豁免路径漏放
(401 缺失)、带垃圾 token 仍然放行。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    return TestClient(create_app())


def test_health_reachable_without_token(client):
    assert client.get("/health").status_code == 200


def test_docs_reachable_without_token(client):
    assert client.get("/docs").status_code == 200


def test_openapi_json_reachable_without_token(client):
    assert client.get("/openapi.json").status_code == 200


def test_unlisted_api_path_rejected_without_token(client):
    # 路由尚不存在(404)之前,中间件必须先拦下(401)——证明默认全拒在生效
    assert client.get("/api/question/").status_code == 401


def test_garbage_token_rejected(client):
    response = client.get(
        "/api/question/", headers={"Authorization": "Bearer garbage.token.here"}
    )
    assert response.status_code == 401


def test_missing_bearer_prefix_rejected(client):
    response = client.get("/api/question/", headers={"Authorization": "Basic abc"})
    assert response.status_code == 401


def test_exempt_api_path_passes_auth_gate(client):
    # 登录端点豁免:不应被 401 挡住(路由存在与否只影响 404/422,不影响 401)
    response = client.post("/api/auth/login", json={})
    assert response.status_code != 401


def test_valid_token_passes_gate_to_router(client):
    import os

    os.environ["JWT_SECRET"] = "test-secret"
    from app.core.jwt import sign_access

    token = sign_access(user_id=1, role="sys_admin", school_id=1)
    response = client.get(
        "/api/question/", headers={"Authorization": f"Bearer {token}"}
    )
    # 有效 token 通过认证门,进入路由层(路由不存在 → 404,而非 401)
    assert response.status_code == 404
