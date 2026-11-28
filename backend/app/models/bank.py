"""题库：真题集、真题集题目关联、历年真题库。

依据 33 号 §6.1–§6.3、§9.5。HistoricalExam 是 RAG 的知识底座。
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, BigInteger, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, PKMixin, TimestampMixin
from .enums import Difficulty


class QuestionSet(Base, PKMixin, TimestampMixin):
    """真题集 —— 对历年真题与模拟题的组织归类（§6.1）。"""

    __tablename__ = "question_set"

    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="真题集名称")
    region: Mapped[str | None] = mapped_column(
        String(64), index=True, comment="来源地区，如「全国卷」「湖南卷」"
    )
    year: Mapped[int | None] = mapped_column(Integer, index=True, comment="年份")
    description: Mapped[str | None] = mapped_column(Text, comment="来源说明")
    is_preset: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="是否系统预设（教师不可删除）"
    )

    items: Mapped[list[QuestionSetItem]] = relationship(back_populates="question_set")


class QuestionSetItem(Base, PKMixin, TimestampMixin):
    """真题集与题目的关联 —— 多对多，sort_order 控制展示顺序（§6.2）。"""

    __tablename__ = "question_set_item"

    question_set_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("question_set.id"), nullable=False, index=True, comment="真题集"
    )
    question_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("question.id"), nullable=False, index=True, comment="题目"
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="题目在真题集中的展示顺序"
    )

    question_set: Mapped[QuestionSet] = relationship(back_populates="items")
    question: Mapped[Question] = relationship(back_populates="set_items")


class HistoricalExam(Base, PKMixin, TimestampMixin):
    """历年真题库 —— 预置的高考真题与模拟题，RAG 知识底座（§6.3）。"""

    __tablename__ = "historical_exam"

    paper_source: Mapped[str | None] = mapped_column(
        String(128), index=True, comment="试卷来源"
    )
    year: Mapped[int | None] = mapped_column(Integer, index=True, comment="年份")
    question_no: Mapped[str | None] = mapped_column(String(32), comment="题号")
    knowledge_point: Mapped[str | None] = mapped_column(
        String(128), index=True, comment="知识点标签"
    )
    difficulty: Mapped[Difficulty] = mapped_column(
        default=Difficulty.MEDIUM, nullable=False, comment="难度"
    )
    discrimination: Mapped[float | None] = mapped_column(
        Float, comment="区分度：衡量区分优生与差生的能力"
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="题目正文")
    answer: Mapped[str | None] = mapped_column(Text, comment="答案")
    explanation: Mapped[str | None] = mapped_column(Text, comment="解析")
    extra: Mapped[dict[str, Any] | None] = mapped_column(JSON, comment="扩展元数据")
