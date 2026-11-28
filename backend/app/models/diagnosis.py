"""诊断与学习干预：障碍配置、知识图谱节点、间隔复习、学情预警。

依据 33 号 §3.1–§3.4、§9.3。
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, Boolean, Date, DateTime, Integer, String, Text
from sqlalchemy import Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, PKMixin, TimestampMixin
from .enums import ReviewStatus, WarningLevel, WarningType


class BarrierConfig(Base, PKMixin, TimestampMixin):
    """障碍诊断配置 —— 每位教师一份，阈值可按班级调（§3.1）。"""

    __tablename__ = "barrier_config"

    teacher_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("teacher.id"), nullable=False, unique=True, comment="教师"
    )
    concept_threshold: Mapped[int] = mapped_column(
        Integer, default=3, nullable=False, comment="概念理解型触发阈值（默认 3）"
    )
    reading_threshold: Mapped[int] = mapped_column(
        Integer, default=2, nullable=False, comment="审题障碍型触发阈值（默认 2）"
    )
    expression_threshold: Mapped[int] = mapped_column(
        Integer, default=3, nullable=False, comment="表述障碍型触发阈值（默认 3）"
    )
    mastery_threshold: Mapped[int] = mapped_column(
        Integer, default=3, nullable=False, comment="掌握标准：连续答对次数（默认 3）"
    )
    auto_sync: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="诊断结论是否自动推送学生端"
    )

    teacher: Mapped[Teacher] = relationship(back_populates="barrier_config")


class KnowledgePoint(Base, PKMixin, TimestampMixin):
    """知识图谱节点 —— 一个化学知识点一行（§3.2）。"""

    __tablename__ = "knowledge_point"

    name: Mapped[str] = mapped_column(
        String(128), unique=True, nullable=False, comment="知识点名称，如「盐类水解」"
    )
    category: Mapped[str | None] = mapped_column(
        String(64), index=True, comment="所属分类，如「电解质溶液」"
    )
    pubchem_cid: Mapped[str | None] = mapped_column(
        String(32), comment="关联 PubChem 化合物编号"
    )
    question_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="关联题目数"
    )
    error_rate: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False, comment="动态错误率：答错次数 ÷ 作答次数"
    )


class ReviewTask(Base, PKMixin, TimestampMixin):
    """间隔复习任务 —— 错题自动创建，按艾宾浩斯曲线排期（§3.3）。"""

    __tablename__ = "review_task"

    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student.id"), nullable=False, index=True, comment="学生"
    )
    question_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("question.id"), nullable=False, index=True, comment="题目"
    )
    level: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False, comment="复习级别 1-6（1/3/7/14/30 天，6 为已掌握）"
    )
    next_review_at: Mapped[date | None] = mapped_column(Date, index=True, comment="下次复习日期")
    status: Mapped[ReviewStatus] = mapped_column(
        default=ReviewStatus.PENDING, nullable=False, index=True, comment="任务状态"
    )
    history: Mapped[list[dict[str, Any]] | None] = mapped_column(
        JSON, comment="复习历史：级别 / 日期 / 结果（§9.3）"
    )

    student: Mapped[Student] = relationship(back_populates="review_tasks")
    question: Mapped[Question] = relationship(back_populates="review_tasks")


class WarningLog(Base, PKMixin, TimestampMixin):
    """学情预警 —— 四类触发，三个通知状态防重复打扰（§3.4）。"""

    __tablename__ = "warning_log"

    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student.id"), nullable=False, index=True, comment="学生"
    )
    warning_type: Mapped[WarningType] = mapped_column(nullable=False, comment="预警类型")
    level: Mapped[WarningLevel] = mapped_column(nullable=False, comment="预警级别")
    detail: Mapped[str | None] = mapped_column(Text, comment="预警详情")
    triggered_at: Mapped[datetime | None] = mapped_column(DateTime, comment="触发时间")

    notified_teacher: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="是否已通知教师"
    )
    notified_parent: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="是否已通知家长"
    )
    notified_student: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="是否已通知学生"
    )

    student: Mapped[Student] = relationship(back_populates="warnings")
