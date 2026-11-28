"""Group 6 集成:绑定码生成 / 亲子绑定 / 绑定边界(spec R9,22 号 §四)。"""

from __future__ import annotations

from conftest import login


def _parent_headers(client, seed):
    seed.parent()
    token = login(client, "/api/parent/login", "13900000002", "000002").json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_student_generates_bind_code(client, seed):
    class_id = seed.school_grade_class()
    info = seed.student(class_id=class_id)
    token = login(client, "/api/auth/login", info["username"], info["password"]).json()["access_token"]

    response = client.post("/api/bindings/code", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    code = response.json()["bind_code"]
    assert len(code) == 6 and code.isdigit()


def test_student_role_required_for_bind_code(client, seed):
    seed.school_grade_class()
    seed.teacher()
    token = login(client, "/api/auth/login", "13800000001", "000001").json()["access_token"]
    assert client.post("/api/bindings/code", headers={"Authorization": f"Bearer {token}"}).status_code == 403


def test_binding_with_correct_code(client, seed):
    class_id = seed.school_grade_class()
    seed.student(class_id=class_id, bind_code="123456")
    headers = _parent_headers(client, seed)

    response = client.post(
        "/api/bindings",
        json={"student_id": 1, "bind_code": "123456", "relation": "mother"},
        headers=headers,
    )
    assert response.status_code == 201


def test_binding_with_wrong_code_rejected(client, seed):
    class_id = seed.school_grade_class()
    seed.student(class_id=class_id, bind_code="123456")
    headers = _parent_headers(client, seed)

    response = client.post(
        "/api/bindings",
        json={"student_id": 1, "bind_code": "999999", "relation": "mother"},
        headers=headers,
    )
    assert response.status_code in (400, 422)


def test_parent_reads_bound_child(client, seed):
    class_id = seed.school_grade_class()
    seed.student(class_id=class_id, bind_code="123456")
    headers = _parent_headers(client, seed)
    client.post(
        "/api/bindings",
        json={"student_id": 1, "bind_code": "123456", "relation": "mother"},
        headers=headers,
    )

    response = client.get("/api/parent/children/1", headers=headers)
    assert response.status_code == 200


def test_parent_cannot_read_unbound_child(client, seed):
    class_id = seed.school_grade_class()
    seed.student(class_id=class_id, bind_code="123456")
    seed.student(name="李四", username="stu1002", class_id=class_id)
    headers = _parent_headers(client, seed)
    client.post(
        "/api/bindings",
        json={"student_id": 1, "bind_code": "123456", "relation": "mother"},
        headers=headers,
    )

    assert client.get("/api/parent/children/2", headers=headers).status_code == 403


def test_parent_cannot_read_after_unbind(client, seed, db_session):
    class_id = seed.school_grade_class()
    seed.student(class_id=class_id, bind_code="123456")
    headers = _parent_headers(client, seed)
    client.post(
        "/api/bindings",
        json={"student_id": 1, "bind_code": "123456", "relation": "mother"},
        headers=headers,
    )

    from app.models import StudentParentBinding

    binding = db_session.query(StudentParentBinding).one()
    binding.status = "revoked"
    db_session.commit()

    assert client.get("/api/parent/children/1", headers=headers).status_code == 403


def test_binding_rate_limited(client, seed):
    class_id = seed.school_grade_class()
    seed.student(class_id=class_id, bind_code="123456")
    headers = _parent_headers(client, seed)
    for _ in range(5):
        client.post(
            "/api/bindings",
            json={"student_id": 1, "bind_code": "000000", "relation": "mother"},
            headers=headers,
        )
    response = client.post(
        "/api/bindings",
        json={"student_id": 1, "bind_code": "123456", "relation": "mother"},
        headers=headers,
    )
    assert response.status_code == 429
