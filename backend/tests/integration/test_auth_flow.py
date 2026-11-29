"""Group 5 集成:统一登录 / refresh / 家长登录 / 限速 / 家长管理(spec R1-R3)。"""

from __future__ import annotations

from conftest import login


def test_teacher_login_success_roundtrip(client, seed):
    class_id = seed.school_grade_class()
    seed.teacher(class_id=class_id)
    response = login(client, "/api/auth/login", "13800000001", "000001")
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"] and body["refresh_token"]


def test_teacher_login_carries_school_id(client, seed):
    seed.school_grade_class()
    seed.teacher()
    response = login(client, "/api/auth/login", "13800000001", "000001")
    import base64, json

    payload = body = json.loads(
        base64.urlsafe_b64decode(response.json()["access_token"].split(".")[1] + "==")
    )
    assert payload["school_id"] == 1
    assert payload["role"] == "teacher"


def test_login_wrong_password_401(client, seed):
    seed.school_grade_class()
    seed.teacher()
    assert login(client, "/api/auth/login", "13800000001", "wrong").status_code == 401


def test_login_unknown_username_401(client, seed):
    seed.school_grade_class()
    assert login(client, "/api/auth/login", "nobody", "x").status_code == 401


def test_pending_teacher_login_rejected(client, seed):
    seed.school_grade_class()
    seed.teacher(phone="13800000002", status="pending")
    assert login(client, "/api/auth/login", "13800000002", "000002").status_code == 401


def test_rejected_teacher_token_rejected_immediately(client, seed, db_session):
    seed.school_grade_class()
    info = seed.teacher()
    token = login(client, "/api/auth/login", info["username"], info["password"]).json()["access_token"]

    from app.models import Teacher

    db_session.get(Teacher, info["id"]).account_status = "rejected"
    db_session.commit()

    response = client.get("/api/classes/1/students", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_student_login_and_school_id_derivation(client, seed):
    class_id = seed.school_grade_class()
    seed.student(class_id=class_id)
    response = login(client, "/api/auth/login", "stu1001", "pass1234")
    assert response.status_code == 200

    import base64, json

    payload = json.loads(
        base64.urlsafe_b64decode(response.json()["access_token"].split(".")[1] + "==")
    )
    assert payload["role"] == "student"
    assert payload["school_id"] == 1  # class→grade→school 三跳派生


def test_parent_rejected_on_teacher_channel(client, seed):
    seed.parent()
    # 家长必须走独立通道,统一登录端点拒绝 PARENT 账户
    assert login(client, "/api/auth/login", "13900000002", "000002").status_code == 401


def test_parent_login_no_school_id_claim(client, seed):
    seed.parent()
    response = login(client, "/api/parent/login", "13900000002", "000002")
    assert response.status_code == 200

    import base64, json

    payload = json.loads(
        base64.urlsafe_b64decode(response.json()["access_token"].split(".")[1] + "==")
    )
    assert payload["role"] == "parent"
    assert "school_id" not in payload


def test_refresh_exchange(client, seed):
    seed.school_grade_class()
    seed.teacher()
    tokens = login(client, "/api/auth/login", "13800000001", "000001").json()
    response = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_refresh_token_carries_school_id_for_teacher(client, seed):
    """R1 字面合规:refresh payload 同样含 school_id(家长除外,R2)。"""
    seed.school_grade_class()
    seed.teacher()
    tokens = login(client, "/api/auth/login", "13800000001", "000001").json()

    import base64, json

    payload = json.loads(
        base64.urlsafe_b64decode(tokens["refresh_token"].split(".")[1] + "==")
    )
    assert payload["school_id"] == 1
    assert payload["type"] == "refresh"


def test_refresh_rejects_access_token(client, seed):
    seed.school_grade_class()
    seed.teacher()
    tokens = login(client, "/api/auth/login", "13800000001", "000001").json()
    response = client.post("/api/auth/refresh", json={"refresh_token": tokens["access_token"]})
    assert response.status_code == 401


def test_rate_limit_locks_after_repeated_failures(client, seed):
    seed.school_grade_class()
    seed.teacher()
    for _ in range(5):
        login(client, "/api/auth/login", "13800000001", "wrong")
    locked = login(client, "/api/auth/login", "13800000001", "000001")  # 正确密码也锁
    assert locked.status_code == 429


def test_rate_limit_is_per_account(client, seed):
    seed.school_grade_class()
    seed.teacher()
    seed.teacher(name="刘老师", phone="13800000009")
    for _ in range(5):
        login(client, "/api/auth/login", "13800000001", "wrong")
    other = login(client, "/api/auth/login", "13800000009", "000009")
    assert other.status_code == 200  # 其他账号不受影响


def test_admin_creates_parent_and_parent_can_login(client, seed):
    seed.admin()
    admin = login(client, "/api/auth/login", "13000000000", "000000").json()
    headers = {"Authorization": f"Bearer {admin['access_token']}"}
    response = client.post(
        "/api/parents",
        json={"name": "陈家长", "phone": "13700000005"},
        headers=headers,
    )
    assert response.status_code == 201
    assert login(client, "/api/parent/login", "13700000005", "000005").status_code == 200


def test_teacher_cannot_create_parent(client, seed):
    seed.school_grade_class()
    seed.teacher()
    teacher = login(client, "/api/auth/login", "13800000001", "000001").json()
    response = client.post(
        "/api/parents",
        json={"name": "陈家长", "phone": "13700000006"},
        headers={"Authorization": f"Bearer {teacher['access_token']}"},
    )
    assert response.status_code == 403
