"""ROLE_PERMISSIONS 矩阵 —— 资源级授权的唯一权威(22 号 §2.1,R8 决策)。

键为 6 值联合 role(ADR-0003)与资源名;值为允许的 action 集合。
查不到 = 拒绝(默认全拒,ADR-0005)。parent 资源行对应默认值 #1
(管理员后台建家长);student 的 self_data/assignment 行补齐 §2.2 摘要。
"""

from __future__ import annotations

_READ = frozenset({"read"})
_CRUD = frozenset({"create", "read", "update", "delete"})
_CREATE_READ = frozenset({"create", "read"})
_READ_UPDATE = frozenset({"read", "update"})

_CORE_RESOURCES = (
    "school", "grade", "class", "teacher", "student",
    "analysis", "exam", "question", "ocr", "grading",
)

ROLE_PERMISSIONS: dict[str, dict[str, frozenset[str]]] = {
    # admin:对所有资源拥有全部操作权限(22 号 §2.2)
    "sys_admin": {resource: _CRUD for resource in (*_CORE_RESOURCES, "parent")},
    # 教务管理员:school 仅 read;student 完整 CRUD;parent 后台建户(默认值 #1)
    "academic_admin": {
        "school": _READ,
        "grade": frozenset({"create", "read", "update"}),
        "class": _CRUD,
        "teacher": _READ_UPDATE,
        "student": _CRUD,
        "parent": frozenset({"create", "read", "update"}),
        "analysis": _READ,
        "exam": _READ,
        "question": _READ,
        "ocr": _READ,
        "grading": _READ,
    },
    # 学科组长:所有资源仅 read,无任何写操作(22 号 §2.2)
    "subject_lead": {resource: _READ for resource in (*_CORE_RESOURCES, "parent")},
    # 教师:组织资源只读;核心教学资源可 create/read(22 号 §2.2)
    "teacher": {
        "school": _READ,
        "grade": _READ,
        "class": _READ,
        "teacher": _READ,
        "student": _READ,
        "parent": _READ,
        "analysis": _READ,
        "exam": _CREATE_READ,
        "question": _CREATE_READ,
        "ocr": _CREATE_READ,
        "grading": _CREATE_READ,
    },
    # 学生:自身数据/作业/年级读取(R8 补行);绑定码生成(spec R9 学生端生成)
    "student": {
        "grade": _READ,
        "self_data": _READ,
        "assignment": _READ,
        "bind_code": frozenset({"create"}),
    },
    # 家长:矩阵无直接授权 —— 家长端数据走绑定校验(22 号 §四,ADR-0001)
}


def can(role: str, resource: str, action: str) -> bool:
    """唯一授权判定入口:矩阵查不到即拒绝(默认全拒)。"""
    return action in ROLE_PERMISSIONS.get(role, {}).get(resource, frozenset())
