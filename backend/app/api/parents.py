"""家长管理(默认值 #1:管理员后台建户;矩阵 parent:create 仅教务/admin)。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, require_permission
from app.db import get_db
from app.services.identity import create_parent_with_account, default_password

router = APIRouter(prefix="/api/parents", tags=["parents"])


class ParentIn(BaseModel):
    name: str
    phone: str
    email: str | None = None


@router.post("", status_code=201)
def create_parent(
    body: ParentIn,
    db: Session = Depends(get_db),
    user: AuthContext = Depends(require_permission("parent", "create")),
):
    parent, _account = create_parent_with_account(
        db, name=body.name, phone=body.phone, email=body.email
    )
    db.commit()
    # 初始密码 = 手机号后 6 位(22 号 §5.1 同款约定),仅创建响应返回一次
    return {"id": parent.id, "initial_password": default_password(body.phone)}
