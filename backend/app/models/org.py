"""组织层级：学校 → 年级 → 班级。

依据 33 号 §2.1、§十。班级是数据隔离的核心边界，查询须能从记录回溯
class → grade → school（R18）。

与 §2.1 的一处取舍：§2.1 说"班级记录包含班主任"，但 §2.2 说班主任由
任课关系表的 is_head_teacher 标注。此处按 §2.2 的规范化设计，班级表不存
head_teacher_id，避免同一事实两处存放而漂移。
"""

from __future__ import annotations

from sqlalchemy import BigInteger, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, PKMixin, TimestampMixin
from .enums import Stage


class School(Base, PKMixin, TimestampMixin):
    """学校 —— 顶层容器，多租户隔离的根。"""

    __tablename__ = "school"

    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="学校名称")
    region: Mapped[str | None] = mapped_column(String(100), comment="所在地区")
    address: Mapped[str | None] = mapped_column(String(200), comment="地址")
    phone: Mapped[str | None] = mapped_column(String(32), comment="联系电话")
    current_term: Mapped[str | None] = mapped_column(String(32), comment="当前学期")

    grades: Mapped[list[Grade]] = relationship(back_populates="school")


class Grade(Base, PKMixin, TimestampMixin):
    """年级 —— 如"高一"、"高二"、"高三"。"""

    __tablename__ = "grade"

    name: Mapped[str] = mapped_column(String(32), nullable=False, comment="年级名称")
    academic_year: Mapped[str | None] = mapped_column(String(16), comment="所属学年")
    school_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("school.id"), nullable=False, index=True, comment="所属学校"
    )

    school: Mapped[School] = relationship(back_populates="grades")
    classes: Mapped[list[Class]] = relationship(back_populates="grade")


class Class(Base, PKMixin, TimestampMixin):
    """班级 —— 数据隔离边界（R18）。"""

    __tablename__ = "class"

    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="班级名称")
    grade_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("grade.id"), nullable=False, index=True, comment="所属年级"
    )
    student_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="当前学生人数"
    )
    stage: Mapped[Stage] = mapped_column(
        default=Stage.SENIOR, nullable=False, comment="所属学段"
    )
    subject: Mapped[str] = mapped_column(
        String(32), default="chemistry", nullable=False, comment="学科"
    )

    grade: Mapped[Grade] = relationship(back_populates="classes")
    students: Mapped[list[Student]] = relationship(back_populates="clazz")
