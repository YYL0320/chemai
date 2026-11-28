"""身份域模型与账户一致性(ADR-0002 的必要证明)。

Seam:身份创建服务的公共函数 + 模型映射。这些测试捕获:
- 反向指针 account_id 与 Account.role_id 失配(单一创建函数被绕开或写错)
- Student.status 缺省丢失(pending 学生会被误放行)
- TeacherApplication 状态机字段缺失(审批流无处落)

漏掉:跨表并发写入的一致性(单测内存库无法模拟,归集成测试)。
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Account, Parent, Student, Teacher, TeacherApplication
from app.models.base import Base
from app.models.enums import AccountRole, TeacherAccountStatus, TeacherRole
from app.services.identity import (
    create_parent_with_account,
    create_teacher_with_account,
)


@pytest.fixture()
def session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def test_all_identity_tables_map_and_create():
    """mapper 配置与建表不炸:relationship 字符串、新列全部可解析。"""
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)  # configure_mappers 惰性触发


def test_student_status_defaults_approved(session):
    student = Student(name="张三", class_id=1)
    session.add(student)
    session.flush()
    assert student.status == TeacherAccountStatus.APPROVED


def test_teacher_and_parent_have_account_pointer_columns(session):
    teacher = Teacher(name="李老师", school_id=1)
    parent = Parent(name="王家长")
    session.add_all([teacher, parent])
    session.flush()
    assert teacher.account_id is None  # 未开户的教师是合法状态
    assert parent.account_id is None


def test_create_teacher_with_account_writes_consistent_pointers(session):
    teacher, account = create_teacher_with_account(
        session,
        name="李老师",
        phone="13800000001",
        school_id=1,
        role=TeacherRole.TEACHER,
    )
    assert teacher.account_id == account.id
    assert account.role_id == teacher.id
    assert account.role == AccountRole.TEACHER
    assert account.username == "13800000001"
    # 初始密码 = 手机号后 6 位(22 号 §5.1)
    assert account.password_hash.startswith("pbkdf2_sha256$")


def test_create_parent_with_account_writes_consistent_pointers(session):
    parent, account = create_parent_with_account(
        session, name="王家长", phone="13900000002"
    )
    assert parent.account_id == account.id
    assert account.role_id == parent.id
    assert account.role == AccountRole.PARENT
    assert account.password_hash.startswith("pbkdf2_sha256$")


def test_teacher_application_defaults_pending(session):
    application = TeacherApplication(
        name="赵老师", phone="13700000003", school_name="示范中学", subject="化学"
    )
    session.add(application)
    session.flush()
    assert application.status == TeacherAccountStatus.PENDING
    assert application.approver_account_id is None
    assert application.approved_at is None
