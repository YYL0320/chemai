"""绑定码生成(学生)与亲子绑定(家长;22 号 §四,spec R9,默认值 #5 限速)。"""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, get_current_user, get_parent_id, require_permission
from app.core.ratelimit import not_locked, record_failure, record_success
from app.db import get_db
from app.models import Student, StudentParentBinding
from app.models.enums import BindingStatus

router = APIRouter(tags=["bindings"])


class BindIn(BaseModel):
    student_id: int
    bind_code: str
    relation: str = "guardian"


@router.post("/api/bindings/code")
def generate_bind_code(
    db: Session = Depends(get_db),
    user: AuthContext = Depends(require_permission("bind_code", "create")),
):
    """学生生成 6 位绑定码;旧码被覆盖。"""
    student = db.get(Student, user.account.role_id)
    if student is None:
        raise HTTPException(status_code=404, detail="学生不存在")
    code = f"{secrets.randbelow(10**6):06d}"
    student.bind_code = code
    db.commit()
    return {"bind_code": code}


@router.post("/api/bindings", status_code=201)
def bind(body: BindIn, request: Request, db: Session = Depends(get_db), user: AuthContext = Depends(get_current_user)):
    parent_id = get_parent_id(user)
    key = f"bind:{request.client.host}:{parent_id}:{body.student_id}"
    if not not_locked(key):
        raise HTTPException(status_code=429, detail="失败次数过多,请 15 分钟后重试")

    student = db.get(Student, body.student_id)
    if student is None or student.bind_code != body.bind_code:
        record_failure(key)
        raise HTTPException(status_code=400, detail="绑定码不匹配")
    record_success(key)

    binding = (
        db.query(StudentParentBinding)
        .filter_by(parent_id=parent_id, student_id=body.student_id)
        .first()
    )
    if binding is None:
        binding = StudentParentBinding(
            student_id=body.student_id,
            parent_id=parent_id,
            relation=body.relation,
            status=BindingStatus.ACTIVE,
        )
        db.add(binding)
    else:
        # REVOKED 记录复用:重新绑定翻回 active(33 号绑定状态模型)
        binding.status = BindingStatus.ACTIVE
        binding.relation = body.relation
    db.commit()
    return {"id": binding.id, "status": "active"}
