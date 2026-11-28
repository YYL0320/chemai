"""core/jwt seam:签发/校验公共函数(ADR-0003/0004,实现库 PyJWT)。

这些测试捕获:签名篡改被接受、算法降级(alg=none / 非 HS256)被接受、
type 混用(access 当 refresh)、过期 token 被放行、密钥缺失时静默运行。

漏掉:并发签发的时钟一致性、真实网络传输(归集成测试)。
"""

from __future__ import annotations

import pytest

from app.core import jwt as jwt_mod
from app.core.jwt import (
    JwtError,
    sign_access,
    sign_refresh,
    verify_access,
    verify_refresh,
)

USER = {"user_id": 7, "role": "teacher", "school_id": 3}


@pytest.fixture(autouse=True)
def secret_env(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret")


def test_access_roundtrip_contains_contract_claims():
    token = sign_access(**USER)
    claims = verify_access(token)
    assert claims["user_id"] == 7
    assert claims["role"] == "teacher"
    assert claims["school_id"] == 3
    assert claims["type"] == "access"


def test_access_token_expires_in_two_hours():
    claims = verify_access(sign_access(**USER))
    # ADR-0004:access 2h = 7200s,允许签发耗时 5s 抖动
    assert 7195 <= claims["exp"] - claims["iat"] <= 7200


def test_refresh_token_expires_in_seven_days():
    claims = verify_refresh(sign_refresh(user_id=8, role="student"))
    assert claims["type"] == "refresh"
    # 7d = 604800s
    assert 604795 <= claims["exp"] - claims["iat"] <= 604800


def test_access_token_cannot_be_used_as_refresh():
    with pytest.raises(JwtError):
        verify_refresh(sign_access(**USER))


def test_expired_access_token_rejected(monkeypatch):
    token = sign_access(**USER)
    monkeypatch.setattr(jwt_mod, "_ACCESS_TTL", -1)
    expired = sign_access(**USER)
    monkeypatch.setattr(jwt_mod, "_ACCESS_TTL", 7200)
    with pytest.raises(JwtError):
        verify_access(expired)


def test_tampered_signature_rejected():
    token = sign_access(**USER)
    header, payload, signature = token.split(".")
    with pytest.raises(JwtError):
        verify_access(f"{header}.{payload}.{'A' * len(signature)}")


def test_alg_none_rejected():
    import jwt as pyjwt

    forged = pyjwt.encode(
        {"user_id": 7, "role": "sys_admin", "type": "access"},
        key=None,
        algorithm="none",
    )
    with pytest.raises(JwtError):
        verify_access(forged)


def test_non_hs256_algorithm_rejected():
    import jwt as pyjwt

    forged = pyjwt.encode(
        {"user_id": 7, "role": "sys_admin", "type": "access", "exp": 9999999999},
        key="test-secret",
        algorithm="HS512",
    )
    with pytest.raises(JwtError):
        verify_access(forged)


def test_missing_secret_fails_loudly(monkeypatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)
    with pytest.raises(JwtError):
        sign_access(**USER)
