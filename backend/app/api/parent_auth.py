"""家长独立登录通道与子女数据边界(22 号 §四、ADR-0001、spec R2/R9)。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, get_current_user, get_parent_id
from app.core.jwt import sign_access, sign_refresh
from app.core.ratelimit import not_locked, record_failure, record_success
from app.db import get_db
from app.models import Account, Student, StudentParentBinding
from app.models.enums import BindingStatus

router = APIRouter(prefix="/api/parent", tags=["parent-auth"])


class ParentLoginIn(BaseModel):
    username: str
    password: str


@router.post("/login")
def parent_login(body: ParentLoginIn, request: Request, db: Session = Depends(get_db)):
    key = f"parent-login:{request.client.host}:{body.username}"
    if not not_locked(key):
        raise HTTPException(status_code=429, detail="失败次数过多,请 15 分钟后重试")

    account = db.query(Account).filter_by(username=body.username).first()
    from app.core.security import verify_password

    if (
        account is None
        or account.role.value != "parent"
        or not verify_password(body.password, account.password_hash)
    ):
        record_failure(key)
        raise HTTPException(status_code=401, detail="手机号或密码错误")

    record_success(key)
    return {
        "access_token": sign_access(user_id=account.id, role="parent"),
        "refresh_token": sign_refresh(user_id=account.id, role="parent"),
        "token_type": "bearer",
        "role": "parent",
    }


@router.get("/children/{student_id}")
def child_summary(
    student_id: int,
    db: Session = Depends(get_db),
    user: AuthContext = Depends(get_current_user),
):
    """每个家长端数据查询端点前置验证绑定 active(22 号 §4.3)。"""
    parent_id = get_parent_id(user)
    binding = (
        db.query(StudentParentBinding)
        .filter_by(
            parent_id=parent_id,
            student_id=student_id,
            status=BindingStatus.ACTIVE,
        )
        .first()
    )
    if binding is None:
        raise HTTPException(status_code=403, detail="无有效绑定关系")

    student = db.get(Student, student_id)
    # 最小可见:只回自家子女的学习数据(22 号 §4.1)
    return {
        "id": student.id,
        "name": student.name,
        "practice_count": student.practice_count,
        "barrier_concept": student.barrier_concept,
        "barrier_reading": student.barrier_reading,
        "barrier_expression": student.barrier_expression,
    }
