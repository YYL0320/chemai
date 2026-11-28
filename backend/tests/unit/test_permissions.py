"""core/permissions seam:权限矩阵唯一权威(ADR-0005,22 号 §2.1 逐格)。

这些测试捕获:矩阵与 22 号 §2.1 漂移、默认放行(查不到就该拒绝)、
学生端资源行缺失(self_data/assignment,parent 资源行缺失)。

漏掉:装饰器与 FastAPI 集成(归集成测试)。
"""

from __future__ import annotations

import pytest

from app.core.permissions import ROLE_PERMISSIONS, can


def test_admin_full_access_on_all_resources():
    for resource, actions in ROLE_PERMISSIONS["sys_admin"].items():
        for action in ("create", "read", "update", "delete"):
            assert can("sys_admin", resource, action), (resource, action)


@pytest.mark.parametrize(
    ("role", "resource", "action", "allowed"),
    [
        # 教务管理员:school 仅 read;student 完整 CRUD;teacher 无 create
        ("academic_admin", "school", "create", False),
        ("academic_admin", "school", "read", True),
        ("academic_admin", "student", "delete", True),
        ("academic_admin", "teacher", "create", False),
        ("academic_admin", "class", "delete", True),
        # 学科组长:全资源只读
        ("subject_lead", "exam", "read", True),
        ("subject_lead", "exam", "create", False),
        ("subject_lead", "analysis", "read", True),
        # 教师:核心教学资源可写,组织资源只读
        ("teacher", "exam", "create", True),
        ("teacher", "question", "create", True),
        ("teacher", "ocr", "create", True),
        ("teacher", "grading", "create", True),
        ("teacher", "student", "delete", False),
        ("teacher", "school", "update", False),
        # 学生:仅自身数据/作业/年级读取
        ("student", "grade", "read", True),
        ("student", "self_data", "read", True),
        ("student", "assignment", "read", True),
        ("student", "analysis", "read", False),
        ("student", "exam", "create", False),
        # 家长:认证走绑定校验,矩阵内无任何直接授权
        ("parent", "self_data", "read", False),
        # 家长资源(默认值 #1:管理员后台建)
        ("academic_admin", "parent", "create", True),
        ("sys_admin", "parent", "create", True),
        ("teacher", "parent", "create", False),
        # 绑定码生成:仅学生(spec R9 学生在自己端生成)
        ("student", "bind_code", "create", True),
        ("teacher", "bind_code", "create", False),
    ],
)
def test_matrix_cells(role, resource, action, allowed):
    assert can(role, resource, action) is allowed, (role, resource, action)


def test_unknown_role_is_denied():
    assert can("ghost", "exam", "read") is False


def test_ten_core_resources_present():
    expected = {
        "school", "grade", "class", "teacher", "student",
        "analysis", "exam", "question", "ocr", "grading",
    }
    assert expected <= set(ROLE_PERMISSIONS["sys_admin"].keys())
    assert "parent" in ROLE_PERMISSIONS["sys_admin"].keys()
