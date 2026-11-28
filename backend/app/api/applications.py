"""教师入驻申请与审批(22 号 §5,spec R7;豁免:POST /api/teacher-applications)。"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, require_permission
from app.db import get_db
from app.models import TeacherApplication
from app.models.enums import TeacherAccountStatus
from app.services.identity import create_teacher_with_account

router = APIRouter(prefix="/api/teacher-applications", tags=["applications"])


class ApplicationIn(BaseModel):
    name: str
    phone: str
    school_name: str
    subject: str


class ApproveIn(BaseModel):
    """admin 审批时确认申请者归属的学校记录(Teacher.school_id 外键)。"""

    school_id: int


class RejectIn(BaseModel):
    reason: str


@router.post("", status_code=201)
def submit(body: ApplicationIn, db: Session = Depends(get_db)):
    application = TeacherApplication(
        name=body.name, phone=body.phone, school_name=body.school_name, subject=body.subject
    )
    db.add(application)
    db.commit()
    return {"id": application.id, "status": "pending"}


@router.post("/{application_id}/approve")
def approve(
    application_id: int,
    body: ApproveIn,
    db: Session = Depends(get_db),
    user: AuthContext = Depends(require_permission("teacher", "create")),
):
    # 双重权限检查之二:内联角色校验(22 号 §5.3)——非 sys_admin 一律 403
    if user.role != "sys_admin":
        raise HTTPException(status_code=403, detail="审批仅限系统管理员")

    application = db.get(TeacherApplication, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if application.status != TeacherAccountStatus.PENDING:
        raise HTTPException(status_code=409, detail="该申请已处理(D8:重复审批返回 409)")

    teacher, account = create_teacher_with_account(
        db, name=application.name, phone=application.phone, school_id=body.school_id
    )
    application.status = TeacherAccountStatus.APPROVED
    application.approver_account_id = user.account.id
    application.approved_at = datetime.now(timezone.utc)
    db.commit()
    return {"teacher_id": teacher.id, "account_id": account.id}


@router.post("/{application_id}/reject")
def reject(
    application_id: int,
    body: RejectIn,
    db: Session = Depends(get_db),
    user: AuthContext = Depends(require_permission("teacher", "create")),
):
    """审批拒绝:记录审批人与原因(spec R7);仅 sys_admin,重复处理 409。"""
    if user.role != "sys_admin":
        raise HTTPException(status_code=403, detail="审批仅限系统管理员")

    application = db.get(TeacherApplication, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if application.status != TeacherAccountStatus.PENDING:
        raise HTTPException(status_code=409, detail="该申请已处理")

    application.status = TeacherAccountStatus.REJECTED
    application.approver_account_id = user.account.id
    application.reject_reason = body.reason
    application.approved_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": application.id, "status": "rejected"}
