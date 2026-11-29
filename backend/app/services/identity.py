"""身份创建的单一入口(ADR-0002)。

role_id(Account 多态指针)与 account_id(身份表反向指针)必须在这一处
同步写入,不允许绕开本模块直接造 Account 或身份记录——一致性由这里的
同事务写入保证,并由 tests/unit/test_models_identity.py 钉死。
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Account, Parent, Student, Teacher
from app.models.enums import AccountRole, AccountStatus, TeacherRole


def default_password(phone: str | None) -> str:
    """初始密码 = 手机号后 6 位(22 号 §5.1);无手机号时随机。"""
    if phone and len(phone) >= 6:
        return phone[-6:]
    import secrets

    return secrets.token_urlsafe(8)


def _create_account(
    session: Session, *, role: AccountRole, role_id: int, username: str, password: str
) -> Account:
    """单一账户创建点:role 多态指针在此写入。"""
    account = Account(
        username=username,
        password_hash=hash_password(password),
        role=role,
        role_id=role_id,
    )
    session.add(account)
    session.flush()  # 拿到 account.id 供反向指针使用
    return account


def create_teacher_with_account(
    session: Session,
    *,
    name: str,
    phone: str,
    school_id: int,
    role: TeacherRole = TeacherRole.TEACHER,
    password: str | None = None,
    account_status: AccountStatus = AccountStatus.APPROVED,
) -> tuple[Teacher, Account]:
    """教师入驻审批通过后的开户路径:同事务建 Teacher + Account。"""
    teacher = Teacher(
        name=name,
        phone=phone,
        school_id=school_id,
        role=role,
        account_status=account_status or AccountStatus.APPROVED,
    )
    session.add(teacher)
    session.flush()  # 拿到 teacher.id 写入 Account.role_id

    account = _create_account(
        session,
        role=AccountRole.TEACHER,
        role_id=teacher.id,
        username=phone,
        password=password or default_password(phone),
    )
    teacher.account_id = account.id
    session.flush()
    return teacher, account


def create_parent_with_account(
    session: Session,
    *,
    name: str,
    phone: str,
    email: str | None = None,
    password: str | None = None,
) -> tuple[Parent, Account]:
    """家长开户路径(默认值 #1:管理员后台建):同事务建 Parent + Account。"""
    parent = Parent(name=name, phone=phone, email=email)
    session.add(parent)
    session.flush()

    account = _create_account(
        session,
        role=AccountRole.PARENT,
        role_id=parent.id,
        username=phone,
        password=password or default_password(phone),
    )
    parent.account_id = account.id
    session.flush()
    return parent, account


def create_student_with_account(
    session: Session,
    *,
    name: str,
    class_id: int,
    username: str,
    password: str,
) -> tuple[Student, Account]:
    """学生开户路径(spec R1 学生登录的必要前置):同事务建 Student + Account。

    生产消费方:学生管理 change(当前仅测试使用,ADR-0002 一致性不变)。"""
    student = Student(name=name, class_id=class_id)
    session.add(student)
    session.flush()

    account = _create_account(
        session,
        role=AccountRole.STUDENT,
        role_id=student.id,
        username=username,
        password=password,
    )
    student.account_id = account.id
    session.flush()
    return student, account
