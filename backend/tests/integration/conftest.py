"""集成测试公共夹具:独立 SQLite 库 + 应用客户端 + 种子数据助手。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


@pytest.fixture()
def db_url(monkeypatch, tmp_path):
    """每个测试独享一个 SQLite 文件库,环境变量先于引擎创建生效。"""
    url = f"sqlite:///{tmp_path}/test.db"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    from app import db as db_mod

    db_mod.reset_engine()
    return url


@pytest.fixture()
def db_session(db_url):
    from app import db as db_mod
    from app.models.base import Base

    engine = db_mod.get_engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture(autouse=True)
def _clean_rate_limiters():
    from app.core.ratelimit import reset_all

    reset_all()
    yield
    reset_all()


@pytest.fixture()
def client(db_session):
    from app.main import create_app

    return TestClient(create_app())


class Seeder:
    """业务种子数据:全部经由单一创建入口,保证双指针一致。"""

    def __init__(self, session: Session):
        self.session = session

    def school_grade_class(self) -> int:
        from app.models import Class, Grade, School

        school = School(name="示范中学")
        self.session.add(school)
        self.session.flush()
        grade = Grade(name="高一", school_id=school.id)
        self.session.add(grade)
        self.session.flush()
        clazz = Class(name="高一(3)班", grade_id=grade.id)
        self.session.add(clazz)
        self.session.commit()
        return clazz.id

    def teacher(self, *, name="李老师", phone="13800000001", class_id=None, status="approved"):
        from app.models.enums import TeacherAccountStatus, TeacherRole
        from app.services.identity import create_teacher_with_account

        status_map = {
            "approved": TeacherAccountStatus.APPROVED,
            "pending": TeacherAccountStatus.PENDING,
            "rejected": TeacherAccountStatus.REJECTED,
        }
        teacher, account = create_teacher_with_account(
            self.session,
            name=name,
            phone=phone,
            school_id=1,
            role=TeacherRole.TEACHER,
            account_status=status_map[status],
        )
        if class_id is not None:
            from app.models import TeacherClassSubject

            self.session.add(
                TeacherClassSubject(teacher_id=teacher.id, class_id=class_id, subject="化学")
            )
        self.session.commit()
        return {"id": teacher.id, "username": phone, "password": phone[-6:], "account_id": account.id}

    def student(self, *, name="张三", class_id=1, username="stu1001", password="pass1234", bind_code=None):
        from app.services.identity import create_student_with_account

        student, account = create_student_with_account(
            self.session, name=name, class_id=class_id, username=username, password=password
        )
        if bind_code is not None:
            student.bind_code = bind_code
        self.session.commit()
        return {"id": student.id, "username": username, "password": password}

    def admin(self, *, role_value="sys_admin", phone="13000000000"):
        from app.models.enums import TeacherAccountStatus, TeacherRole
        from app.services.identity import create_teacher_with_account

        role = TeacherRole(role_value)
        teacher, account = create_teacher_with_account(
            self.session,
            name=f"{role.value}管理员",
            phone=phone,
            school_id=1,
            role=role,
            account_status=TeacherAccountStatus.APPROVED,
        )
        self.session.commit()
        return {"id": teacher.id, "username": phone, "password": phone[-6:], "account_id": account.id}

    def parent(self, *, name="王家长", phone="13900000002"):
        from app.services.identity import create_parent_with_account

        parent, account = create_parent_with_account(self.session, name=name, phone=phone)
        self.session.commit()
        return {"id": parent.id, "username": phone, "password": phone[-6:], "account_id": account.id}


@pytest.fixture()
def seed(db_session):
    return Seeder(db_session)


def login(client: TestClient, path: str, username: str, password: str):
    return client.post(path, json={"username": username, "password": password})
