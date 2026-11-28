"""教师入驻申请表(22 号 §5.2)。

33 号实体清单未收录此表,由 22 号审批状态机引入:
pending --(admin 审批通过)--> approved   自动创建 Teacher + Account
pending --(admin 审批拒绝)--> rejected   记录审批人与原因
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, PKMixin, TimestampMixin
from .enums import TeacherAccountStatus


class TeacherApplication(Base, PKMixin, TimestampMixin):
    """教师入驻申请 —— 审批状态机:pending → approved / rejected(§5.2)。"""

    __tablename__ = "teacher_application"

    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="申请人姓名")
    phone: Mapped[str] = mapped_column(String(32), nullable=False, index=True, comment="手机号码")
    school_name: Mapped[str] = mapped_column(String(128), nullable=False, comment="学校名称")
    subject: Mapped[str] = mapped_column(String(32), nullable=False, comment="教授学科")
    status: Mapped[TeacherAccountStatus] = mapped_column(
        default=TeacherAccountStatus.PENDING,
        nullable=False,
        index=True,
        comment="审批状态:pending/approved/rejected",
    )
    approver_account_id: Mapped[int | None] = mapped_column(
        BigInteger, comment="审批人的统一账户 ID"
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, comment="审批完成时间")
    reject_reason: Mapped[str | None] = mapped_column(String(255), comment="驳回原因")
