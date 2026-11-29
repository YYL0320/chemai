"""L2/L3 依赖:用户上下文(每请求查账户状态,ADR-0004)与权限声明。"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.permissions import can
from app.db import get_db
from app.models import Account, Class, Grade, Student, Teacher
from app.models.enums import AccountStatus

_STAFF_ROLES = ("sys_admin", "academic_admin", "subject_lead", "teacher")


def _coarse_role(fine_role: str) -> str:
    """claim 里的 6 值岗位 → AccountRole 粗粒度,用于与 account.role 对账。"""
    return fine_role if fine_role in ("student", "parent") else "teacher"


@dataclass
class AuthContext:
    account: Account
    role: str  # 6 值联合(ADR-0003)
    school_id: int | None


def get_current_user(request: Request, db: Session = Depends(get_db)) -> AuthContext:
    """L2 检查器第一段:JWT 已由中间件验签,这里查账户状态(ADR-0004)。

    不变量:所有受保护端点必须经由 get_current_user / require_permission
    取用户上下文——即时失效(spec R3)只在这里生效,L1 只验签。"""
    claims = getattr(request.state, "claims", None)
    if claims is None:
        raise HTTPException(status_code=401, detail="未认证")
    account = db.get(Account, claims["user_id"])
    if account is None or account.role.value != _coarse_role(claims.get("role", "")):
        raise HTTPException(status_code=401, detail="账户与凭证不符")

    role = claims["role"]
    if role == "parent":
        return AuthContext(account=account, role=role, school_id=None)

    if role == "student":
        student = db.get(Student, account.role_id)
        if student is None or student.status != AccountStatus.APPROVED:
            raise HTTPException(status_code=401, detail="学生账户不可用")
        clazz = db.get(Class, student.class_id)
        grade = db.get(Grade, clazz.grade_id) if clazz else None
        return AuthContext(account=account, role=role, school_id=grade.school_id if grade else None)

    if role in _STAFF_ROLES:
        teacher = db.get(Teacher, account.role_id)
        if teacher is None or teacher.account_status != AccountStatus.APPROVED:
            raise HTTPException(status_code=401, detail="教师账户不可用")
        return AuthContext(account=account, role=role, school_id=teacher.school_id)

    raise HTTPException(status_code=401, detail="未知角色")


def require_permission(resource: str, action: str):
    """L3 声明:require_permission(resource, action) 返回依赖,矩阵查不到即 403。"""

    def dependency(user: AuthContext = Depends(get_current_user)) -> AuthContext:
        if not can(user.role, resource, action):
            raise HTTPException(status_code=403, detail=f"无 {resource}:{action} 权限")
        return user

    return dependency


def get_parent_id(user: AuthContext) -> int:
    """家长身份的 role_id(默认值 #1:Parent 与 Account 一对一)。"""
    if user.role != "parent":
        raise HTTPException(status_code=403, detail="仅家长可访问")
    return user.account.role_id
