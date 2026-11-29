"""统一登录与 refresh(spec R1/R3;豁免:POST /api/auth/login、/api/auth/refresh)。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.jwt import JwtError, sign_access, sign_refresh, verify_refresh
from app.core.ratelimit import is_locked, record_failure, record_success
from app.core.security import verify_password
from app.db import get_db
from app.models import Account, Class, Grade, Student, Teacher
from app.models.enums import AccountRole, AccountStatus

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


def _student_school_id(db: Session, student: Student) -> int | None:
    """class→grade→school 三跳派生(默认值 #4:登录时写入)。"""
    clazz = db.get(Class, student.class_id)
    grade = db.get(Grade, clazz.grade_id) if clazz else None
    return grade.school_id if grade else None


def _school_id_for(db: Session, account: Account) -> int | None:
    if account.role.value == "teacher":
        teacher = db.get(Teacher, account.role_id)
        return teacher.school_id if teacher else None
    if account.role.value == "student":
        student = db.get(Student, account.role_id)
        return _student_school_id(db, student) if student else None
    return None  # parent:token 不含 school_id(ADR-0001)


def _jwt_role(db: Session, account: Account) -> str:
    """ADR-0003:staff 的 claim 装 6 值联合的岗位值,而非粗粒度 AccountRole。

    Account.role=TEACHER 时上探 Teacher.role(sys_admin/academic_admin/
    subject_lead/teacher);student/parent 直接用 AccountRole。"""
    if account.role == AccountRole.TEACHER:
        teacher = db.get(Teacher, account.role_id)
        return teacher.role.value if teacher else "teacher"
    return account.role.value


def _status_rejected(db: Session, account: Account) -> bool:
    if account.role.value == "teacher":
        teacher = db.get(Teacher, account.role_id)
        return teacher is None or teacher.account_status != AccountStatus.APPROVED
    if account.role.value == "student":
        student = db.get(Student, account.role_id)
        return student is None or student.status != AccountStatus.APPROVED
    return False


@router.post("/login")
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    key = f"login:{request.client.host}:{body.username}"
    if is_locked(key):
        raise HTTPException(status_code=429, detail="失败次数过多,请 15 分钟后重试")

    account = db.query(Account).filter_by(username=body.username).first()
    if account is None or not verify_password(body.password, account.password_hash):
        record_failure(key)
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if account.role.value == "parent":
        record_failure(key)
        raise HTTPException(status_code=401, detail="家长请使用独立登录通道 /api/parent/login")
    if _status_rejected(db, account):
        record_failure(key)
        raise HTTPException(status_code=401, detail="账号待审核或已被拒绝")

    record_success(key)
    role = _jwt_role(db, account)
    return {
        "access_token": sign_access(
            user_id=account.id, role=role, school_id=_school_id_for(db, account)
        ),
        "refresh_token": sign_refresh(
            user_id=account.id, role=role, school_id=_school_id_for(db, account)
        ),
        "token_type": "bearer",
        "role": role,
    }


@router.post("/refresh")
def refresh(body: RefreshIn, db: Session = Depends(get_db)):
    try:
        claims = verify_refresh(body.refresh_token)
    except JwtError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    account = db.get(Account, claims["user_id"])
    if account is None:
        raise HTTPException(status_code=401, detail="账户不存在")
    if _status_rejected(db, account):
        # ADR-0004/spec R3:被拒账户连 refresh 通道也即时失效
        raise HTTPException(status_code=401, detail="账号待审核或已被拒绝")
    role = _jwt_role(db, account)
    return {
        "access_token": sign_access(
            user_id=account.id, role=role, school_id=_school_id_for(db, account)
        ),
        "token_type": "bearer",
    }
