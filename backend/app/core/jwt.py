"""JWT 签发/校验(PyJWT,HS256 白名单)。

ADR-0003:role claim 装 6 值联合(sys_admin/academic_admin/subject_lead/
teacher/student/parent),单一 claim 无歧义。
ADR-0004:access 2h、refresh 7d、无轮换;泄露靠更换 JWT_SECRET 兜底。
22 号 §8.1 的"JWT密钥配置"落地为环境变量 JWT_SECRET,缺失即拒绝签发。
"""

from __future__ import annotations

import os
import time

import jwt

_ACCESS_TTL = 7200  # 2h(ADR-0004)
_REFRESH_TTL = 604800  # 7d
_ALGORITHM = "HS256"


class JwtError(Exception):
    """签发或校验失败(过期/篡改/算法不符/类型混用/密钥缺失)。"""


def _secret() -> str:
    secret = os.environ.get("JWT_SECRET")
    if not secret:
        raise JwtError("JWT_SECRET 未设置,拒绝签发/校验(22 号 §8.1)")
    return secret


def _encode(payload: dict) -> str:
    return jwt.encode(payload, _secret(), algorithm=_ALGORITHM)


def _decode(token: str) -> dict:
    """算法白名单 HS256:alg=none 与其他算法一律拒绝。"""
    try:
        return jwt.decode(token, _secret(), algorithms=[_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise JwtError(f"token 校验失败:{exc}") from exc


def sign_access(*, user_id: int, role: str, school_id: int | None = None) -> str:
    now = int(time.time())
    payload: dict = {
        "user_id": user_id,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + _ACCESS_TTL,
    }
    if school_id is not None:
        payload["school_id"] = school_id  # 家长 token 不含 school_id(ADR-0001)
    return _encode(payload)


def sign_refresh(*, user_id: int, role: str, school_id: int | None = None) -> str:
    now = int(time.time())
    payload: dict = {
        "user_id": user_id,
        "role": role,
        "type": "refresh",
        "iat": now,
        "exp": now + _REFRESH_TTL,
    }
    if school_id is not None:
        payload["school_id"] = school_id
    return _encode(payload)


def verify_access(token: str) -> dict:
    claims = _decode(token)
    if claims.get("type") != "access":
        raise JwtError("type 不是 access,拒绝作为访问凭证")
    return claims


def verify_refresh(token: str) -> dict:
    claims = _decode(token)
    if claims.get("type") != "refresh":
        raise JwtError("type 不是 refresh,拒绝用于换取 access")
    return claims
