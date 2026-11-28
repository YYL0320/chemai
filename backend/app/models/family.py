"""家校互通：亲子绑定与家长通知。

依据 33 号 §四。家长只能看到已绑定子女的数据，看不到班级其他学生（§十）。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, PKMixin, TimestampMixin
from .enums import BindingStatus, BindRelation, NotificationType


class StudentParentBinding(Base, PKMixin, TimestampMixin):
    """亲子绑定 —— 通过 6 位绑定码建立，一个家长可绑多个子女（§四）。"""

    __tablename__ = "student_parent_binding"

    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student.id"), nullable=False, index=True, comment="学生"
    )
    parent_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("parent.id"), nullable=False, index=True, comment="家长"
    )
    relation: Mapped[BindRelation] = mapped_column(
        default=BindRelation.GUARDIAN, nullable=False, comment="双方关系"
    )
    status: Mapped[BindingStatus] = mapped_column(
        default=BindingStatus.ACTIVE, nullable=False, comment="绑定状态"
    )
    bound_at: Mapped[datetime | None] = mapped_column(DateTime, comment="绑定时间")

    parent: Mapped[Parent] = relationship(back_populates="bindings")


class ParentNotification(Base, PKMixin, TimestampMixin):
    """通知记录 —— 推送给家长的消息（§四）。"""

    __tablename__ = "parent_notification"

    parent_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("parent.id"), nullable=False, index=True, comment="接收家长"
    )
    notification_type: Mapped[NotificationType] = mapped_column(
        nullable=False, comment="通知类型"
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="标题")
    body: Mapped[str | None] = mapped_column(Text, comment="正文")
    is_read: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, index=True, comment="已读状态"
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, comment="发送时间")

    parent: Mapped[Parent] = relationship(back_populates="notifications")
