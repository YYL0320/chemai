"""教学链：任课关系 → 考试 → 题目 → 学生作答。

依据 33 号 §2.2、§2.5、§9.2。这是错题诊断、学情分析与自适应练习的数据底座。
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, PKMixin, TimestampMixin
from .enums import AuditStatus, BarrierType, Difficulty, ExamType, QuestionSource


class TeacherClassSubject(Base, PKMixin, TimestampMixin):
    """任课关系 —— 教师 × 班级，班主任由此表标注（§2.2）。

    教师可见范围由本表决定：只能看到自己任教班级的数据（§十）。
    """

    __tablename__ = "teacher_class_subject"

    teacher_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("teacher.id"), nullable=False, index=True, comment="教师"
    )
    class_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("class.id"), nullable=False, index=True, comment="班级"
    )
    subject: Mapped[str] = mapped_column(
        String(32), default="chemistry", nullable=False, comment="任教学科"
    )
    is_head_teacher: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="是否班主任"
    )

    teacher: Mapped[Teacher] = relationship(back_populates="class_subjects")


class ExamRecord(Base, PKMixin, TimestampMixin):
    """考试 / 练习 / 作业 —— 归属于班级（§2.5）。"""

    __tablename__ = "exam_record"

    class_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("class.id"), nullable=False, index=True, comment="所属班级"
    )
    exam_type: Mapped[ExamType] = mapped_column(nullable=False, comment="考试类型")
    exam_date: Mapped[date | None] = mapped_column(Date, comment="考试日期")
    student_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="参考人数"
    )
    average_score: Mapped[float | None] = mapped_column(Float, comment="平均分")
    wrong_stats: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, comment="错题统计：逐题错题数据 + 高错误率知识点排行（§9.2）"
    )

    questions: Mapped[list[Question]] = relationship(back_populates="exam")
    submissions: Mapped[list[StudentSubmission]] = relationship(back_populates="exam")


class Question(Base, PKMixin, TimestampMixin):
    """题目 —— 完整化学试题，含四维安全审核结果（§2.5、§9.4）。"""

    __tablename__ = "question"

    exam_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("exam_record.id"), index=True, comment="所属考试（题库题可为空）"
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="题目正文")
    options: Mapped[list[str] | None] = mapped_column(
        JSON, comment="选项列表，选择题为 A/B/C/D"
    )
    correct_answer: Mapped[str | None] = mapped_column(Text, comment="正确答案")
    explanation: Mapped[str | None] = mapped_column(Text, comment="题目解析")
    knowledge_point: Mapped[str | None] = mapped_column(
        String(128), index=True, comment="知识点标签"
    )
    difficulty: Mapped[Difficulty] = mapped_column(
        default=Difficulty.MEDIUM, nullable=False, comment="难度"
    )
    source: Mapped[QuestionSource] = mapped_column(
        default=QuestionSource.AI, nullable=False, comment="题目来源"
    )
    audit_status: Mapped[AuditStatus] = mapped_column(
        default=AuditStatus.WARNING, nullable=False, index=True, comment="四维安全审核状态"
    )
    audit_report: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, comment="审核报告：系数配平/反应条件/产物/分子结构四维（§9.4）"
    )

    exam: Mapped[ExamRecord | None] = relationship(back_populates="questions")
    answers: Mapped[list[StudentAnswer]] = relationship(back_populates="question")
    review_tasks: Mapped[list[ReviewTask]] = relationship(back_populates="question")
    set_items: Mapped[list[QuestionSetItem]] = relationship(back_populates="question")


class StudentAnswer(Base, PKMixin, TimestampMixin):
    """学生作答 —— 关联学生、题目、考试；带连续对错计数器（§2.5）。"""

    __tablename__ = "student_answer"

    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student.id"), nullable=False, index=True, comment="学生"
    )
    question_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("question.id"), nullable=False, index=True, comment="题目"
    )
    exam_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("exam_record.id"), index=True, comment="所属考试"
    )
    answer_content: Mapped[str | None] = mapped_column(Text, comment="作答内容")
    is_correct: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="是否正确"
    )
    barrier_type: Mapped[BarrierType | None] = mapped_column(
        comment="系统判定的障碍类型"
    )
    consecutive_wrong: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="连续错误次数（诊断阈值用）"
    )
    consecutive_correct: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="连续正确次数（掌握判定用）"
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, comment="作答时间")

    student: Mapped[Student] = relationship(back_populates="answers")
    question: Mapped[Question] = relationship(back_populates="answers")
