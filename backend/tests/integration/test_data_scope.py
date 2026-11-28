"""Group 6 集成:班级学生列表的数据范围隔离(22 号 §3.3,spec R6)。"""

from __future__ import annotations

from conftest import login


def _setup(seed):
    seed.school_grade_class()
    own_class = seed.teacher(class_id=1)  # 教师 138...0001 任教班级 1
    seed.student(class_id=1, username="stu1001")
    return own_class


def test_teacher_reads_own_class(client, seed):
    info = _setup(seed)
    token = login(client, "/api/auth/login", info["username"], info["password"]).json()["access_token"]
    response = client.get("/api/classes/1/students", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_teacher_blocked_from_other_class(client, seed):
    seed.school_grade_class()
    seed.student(class_id=1, username="stu1001")
    other = seed.teacher(name="刘老师", phone="13800000009")  # 不任教班级 1
    token = login(client, "/api/auth/login", other["username"], other["password"]).json()["access_token"]
    response = client.get("/api/classes/1/students", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403


def test_academic_admin_reads_same_school(client, seed):
    _setup(seed)
    seed.admin(role_value="academic_admin", phone="13100000001")
    token = login(client, "/api/auth/login", "13100000001", "000001").json()["access_token"]
    assert client.get("/api/classes/1/students", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_subject_lead_reads_same_school(client, seed):
    _setup(seed)
    seed.admin(role_value="subject_lead", phone="13100000002")
    token = login(client, "/api/auth/login", "13100000002", "000002").json()["access_token"]
    assert client.get("/api/classes/1/students", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_sys_admin_reads_any(client, seed):
    _setup(seed)
    seed.admin(role_value="sys_admin", phone="13000000000")
    token = login(client, "/api/auth/login", "13000000000", "000000").json()["access_token"]
    assert client.get("/api/classes/1/students", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_student_cannot_list_classmates(client, seed):
    _setup(seed)
    token = login(client, "/api/auth/login", "stu1001", "pass1234").json()["access_token"]
    assert client.get("/api/classes/1/students", headers={"Authorization": f"Bearer {token}"}).status_code == 403
