"""Group 6 集成:教师入驻申请/审批(spec R7,含 D8 的 409)。"""

from __future__ import annotations

from conftest import login


def test_submit_application_without_token(client, seed):
    response = client.post(
        "/api/teacher-applications",
        json={"name": "赵老师", "phone": "13700000003", "school_name": "示范中学", "subject": "化学"},
    )
    assert response.status_code == 201
    assert response.json()["status"] == "pending"


def test_submit_application_missing_fields_422(client):
    assert client.post("/api/teacher-applications", json={"name": "赵老师"}).status_code == 422


def _approved_admin_token(client, seed):
    seed.admin()
    return login(client, "/api/auth/login", "13000000000", "000000").json()["access_token"]


def _submit_application(client):
    return client.post(
        "/api/teacher-applications",
        json={"name": "赵老师", "phone": "13700000003", "school_name": "示范中学", "subject": "化学"},
    ).json()["id"]


def test_admin_approval_creates_teacher_and_account(client, seed, db_session):
    application_id = _submit_application(client)
    token = _approved_admin_token(client, seed)

    response = client.post(
        f"/api/teacher-applications/{application_id}/approve",
        json={"school_id": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200

    from app.models import Teacher

    teacher = db_session.query(Teacher).filter_by(phone="13700000003").one()
    assert teacher.account_id is not None
    assert teacher.account_status == "approved"

    # 新教师立即可登录
    assert login(client, "/api/auth/login", "13700000003", "000003").status_code == 200


def test_repeat_approval_returns_409(client, seed):
    application_id = _submit_application(client)
    token = _approved_admin_token(client, seed)
    headers = {"Authorization": f"Bearer {token}"}

    assert client.post(
        f"/api/teacher-applications/{application_id}/approve",
        json={"school_id": 1},
        headers=headers,
    ).status_code == 200

    response = client.post(
        f"/api/teacher-applications/{application_id}/approve",
        json={"school_id": 1},
        headers=headers,
    )
    assert response.status_code == 409


def test_academic_admin_cannot_approve(client, seed):
    # 双重权限检查的第二道:内联 admin 校验(22 号 §5.3)
    seed.admin(role_value="academic_admin", phone="13100000001")
    token = login(client, "/api/auth/login", "13100000001", "000001").json()["access_token"]
    application_id = _submit_application(client)

    response = client.post(
        f"/api/teacher-applications/{application_id}/approve",
        json={"school_id": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403


def test_teacher_cannot_approve(client, seed):
    seed.school_grade_class()
    seed.teacher()
    token = login(client, "/api/auth/login", "13800000001", "000001").json()["access_token"]
    application_id = _submit_application(client)

    response = client.post(
        f"/api/teacher-applications/{application_id}/approve",
        json={"school_id": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403


def test_admin_reject_records_approver_and_reason(client, seed, db_session):
    application_id = _submit_application(client)
    token = _approved_admin_token(client, seed)

    response = client.post(
        f"/api/teacher-applications/{application_id}/reject",
        json={"reason": "材料不全"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200

    from app.models import TeacherApplication

    application = db_session.get(TeacherApplication, application_id)
    assert application.status == "rejected"
    assert application.reject_reason == "材料不全"
    assert application.approver_account_id is not None


def test_repeat_reject_returns_409(client, seed):
    application_id = _submit_application(client)
    token = _approved_admin_token(client, seed)
    headers = {"Authorization": f"Bearer {token}"}

    assert client.post(
        f"/api/teacher-applications/{application_id}/reject",
        json={"reason": "材料不全"},
        headers=headers,
    ).status_code == 200

    assert client.post(
        f"/api/teacher-applications/{application_id}/reject",
        json={"reason": "材料不全"},
        headers=headers,
    ).status_code == 409


def test_teacher_cannot_reject(client, seed):
    seed.school_grade_class()
    seed.teacher()
    token = login(client, "/api/auth/login", "13800000001", "000001").json()["access_token"]
    application_id = _submit_application(client)

    assert client.post(
        f"/api/teacher-applications/{application_id}/reject",
        json={"reason": "x"},
        headers={"Authorization": f"Bearer {token}"},
    ).status_code == 403
