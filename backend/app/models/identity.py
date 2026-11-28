"""身份：统一账户 + 教师 / 学生 / 家长。

依据 33 号 §2.2–§2.4、§9.1。

与 §四的一处取舍：§四说家长表存"登录密码"，但 §2.4 规定统一账户体系，
密码只存于 account.password_hash。此处按 §2.4，家长表不存密码。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, PKMixin, TimestampMixin
from .enums import AccountRole, TeacherAccountStatus, TeacherRole


class Account(Base, PKMixin, TimestampMixin):
    """统一账户 —— 三种身份共用一套登录凭据（§2.4）。"""

    __tablename__ = "account"

    username: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True, comment="用户名（全局唯一）"
    )
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="加密密码"
    )
    role: Mapped[AccountRole] = mapped_column(nullable=False, comment="所属角色")
    role_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="对应角色 ID"
    )


class Teacher(Base, PKMixin, TimestampMixin):
    """教师 —— 归属学校，权限由角色与任课关系共同决定（§2.2）。"""

    __tablename__ = "teacher"

    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="姓名")
    phone: Mapped[str | None] = mapped_column(String(32), index=True, comment="手机号")
    account_status: Mapped[TeacherAccountStatus] = mapped_column(
        default=TeacherAccountStatus.PENDING, nullable=False, comment="账号状态"
    )
    role: Mapped[TeacherRole] = mapped_column(
        default=TeacherRole.TEACHER, nullable=False, comment="角色"
    )
    school_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("school.id"), nullable=False, index=True, comment="所属学校"
    )
    account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id"), index=True, comment="反向指针:对应统一账户(ADR-0002)"
    )

    barrier_config: Mapped[BarrierConfig | None] = relationship(back_populates="teacher")
    class_subjects: Mapped[list[TeacherClassSubject]] = relationship(back_populates="teacher")


class Student(Base, PKMixin, TimestampMixin):
    """学生 —— 核心实体，携带障碍画像、练习追踪与家长绑定码（§2.3）。"""

    __tablename__ = "student"

    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="姓名")
    class_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("class.id"), nullable=False, index=True, comment="所属班级"
    )
    account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id"), index=True, comment="反向指针:对应统一账户(ADR-0002)"
    )
    status: Mapped[TeacherAccountStatus] = mapped_column(
        default=TeacherAccountStatus.APPROVED,
        nullable=False,
        comment="学生账号状态(22 号 §6,默认 approved)",
    )

    # 障碍画像三个维度，三值之和为 1（§9.1）
    barrier_concept: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False, comment="概念理解型占比"
    )
    barrier_reading: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False, comment="审题障碍型占比"
    )
    barrier_expression: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False, comment="表述障碍型占比"
    )
    profile_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime, comment="画像最后更新时间"
    )

    # 练习追踪，用于活跃度判断与冷启动（§2.3）
    practice_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="累计完成练习数"
    )
    last_practice_at: Mapped[datetime | None] = mapped_column(
        DateTime, comment="最近练习时间"
    )

    bind_code: Mapped[str | None] = mapped_column(
        String(6), index=True, comment="6 位家长绑定码"
    )

    clazz: Mapped[Class] = relationship(back_populates="students")
    answers: Mapped[list[StudentAnswer]] = relationship(back_populates="student")
    review_tasks: Mapped[list[ReviewTask]] = relationship(back_populates="student")
    warnings: Mapped[list[WarningLog]] = relationship(back_populates="student")


class Parent(Base, PKMixin, TimestampMixin):
    """家长 —— 通过绑定码与子女关联，可绑定多个子女（§四）。"""

    __tablename__ = "parent"

    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="姓名")
    phone: Mapped[str | None] = mapped_column(String(32), index=True, comment="手机号")
    email: Mapped[str | None] = mapped_column(String(128), comment="邮箱")
    account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id"), index=True, comment="反向指针:对应统一账户(ADR-0002)"
    )

    bindings: Mapped[list[StudentParentBinding]] = relationship(back_populates="parent")
    notifications: Mapped[list[ParentNotification]] = relationship(back_populates="parent")
