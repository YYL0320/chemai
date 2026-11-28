"""ChemAI 后端应用骨架:默认全拒认证中间件(22 号 §7.1,ADR-0005)。"""

from __future__ import annotations

import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import applications, auth, bindings, classes, parent_auth, parents
from app.core.exemptions import is_exempt
from app.core.jwt import JwtError, verify_access


def create_app() -> FastAPI:
    if not os.environ.get("JWT_SECRET"):
        # 22 号 §8.1:密钥缺失时启动即失败,不允许无密钥起服务后首请求才爆
        raise RuntimeError("JWT_SECRET 未设置,拒绝启动")
    application = FastAPI(
        title="ChemAI 智辅化学",
        description="统一账户认证与访问控制(教师端/学生端/家长端)",
    )

    @application.middleware("http")
    async def auth_gate(request: Request, call_next):
        # L1 中间件:豁免精确匹配,其余一律要求 Bearer token
        if is_exempt(request.method, request.url.path):
            return await call_next(request)

        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return JSONResponse({"detail": "缺少 Bearer token"}, status_code=401)
        try:
            claims = verify_access(header[len("Bearer "):])
        except JwtError as exc:
            return JSONResponse({"detail": str(exc)}, status_code=401)
        request.state.claims = claims  # L2/L3 经 request.state 取用户上下文
        return await call_next(request)

    @application.get("/health", tags=["meta"])
    async def health() -> dict:
        return {"status": "ok"}

    application.include_router(auth.router)
    application.include_router(parent_auth.router)
    application.include_router(parents.router)
    application.include_router(applications.router)
    application.include_router(bindings.router)
    application.include_router(classes.router)

    return application


app = create_app()
