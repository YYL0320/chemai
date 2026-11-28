"""班级学生列表 —— 数据范围隔离(22 号 §3.3,spec R6)。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, require_permission
from app.db import get_db
from app.models import Class, Grade, Student, Teacher, TeacherClassSubject

router = APIRouter(prefix="/api/classes", tags=["classes"])


@router.get("/{class_id}/students")
def list_students(
    class_id: int,
    db: Session = Depends(get_db),
    user: AuthContext = Depends(require_permission("student", "read")),
):
    clazz = db.get(Class, class_id)
    if clazz is None:
        raise HTTPException(status_code=404, detail="班级不存在")
    grade = db.get(Grade, clazz.grade_id)

    if user.role == "sys_admin":
        pass  # 全部学校
    elif user.role in ("academic_admin", "subject_lead"):
        teacher = db.get(Teacher, user.account.role_id)
        if teacher is None or grade is None or teacher.school_id != grade.school_id:
            raise HTTPException(status_code=403, detail="非本校班级")
    elif user.role == "teacher":
        teaching = (
            db.query(TeacherClassSubject)
            .filter_by(teacher_id=user.account.role_id, class_id=class_id)
            .first()
        )
        if teaching is None:
            raise HTTPException(status_code=403, detail="未任教该班级")
    else:
        raise HTTPException(status_code=403, detail="无权查看班级学生")

    students = db.query(Student).filter_by(class_id=class_id).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "practice_count": s.practice_count,
        }
        for s in students
    ]
