"""OCR 批改：上传会话 → 学生提交 → 批改任务。

依据 33 号 §5.1–§5.3。上传会话含降级态：OCR 效果不佳时切视觉模型（§5.1），
对应 R21 的降级链要求。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, PKMixin, TimestampMixin
from .enums import GradingTaskStatus, UploadStatus


class UploadSession(Base, PKMixin, TimestampMixin):
    """上传会话 —— 追踪一批答题卡从上传到完成的流程（§5.1）。"""

    __tablename__ = "upload_session"

    teacher_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("teacher.id"), nullable=False, index=True, comment="上传教师"
    )
    class_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("class.id"), index=True, comment="目标班级"
    )
    status: Mapped[UploadStatus] = mapped_column(
        default=UploadStatus.UPLOADED, nullable=False, index=True, comment="会话状态"
    )
    image_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="本次上传图片数"
    )
    degraded: Mapped[bool] = mapped_column(
        default=False, nullable=False, comment="是否走了降级路径（OCR → 视觉模型）"
    )
    error_message: Mapped[str | None] = mapped_column(Text, comment="失败原因")

    submissions: Mapped[list[StudentSubmission]] = relationship(back_populates="session")


class StudentSubmission(Base, PKMixin, TimestampMixin):
    """学生提交 —— 一次考试中单个学生的答题卡（§5.2）。"""

    __tablename__ = "student_submission"

    exam_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("exam_record.id"), nullable=False, index=True, comment="所属考试"
    )
    class_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("class.id"), index=True, comment="所属班级"
    )
    student_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("student.id"), index=True, comment="学生"
    )
    session_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("upload_session.id"), index=True, comment="所属上传会话"
    )
    original_image: Mapped[str | None] = mapped_column(String(500), comment="原始答题卡图片")
    graded_image: Mapped[str | None] = mapped_column(
        String(500), comment="批改后图片（含批改痕迹）"
    )
    answers: Mapped[list[dict[str, Any]] | None] = mapped_column(
        JSON, comment="学生答案列表"
    )
    total_score: Mapped[float | None] = mapped_column(Float, comment="总分")
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, comment="提交时间")
    graded_at: Mapped[datetime | None] = mapped_column(DateTime, comment="批改完成时间")

    exam: Mapped[ExamRecord] = relationship(back_populates="submissions")
    session: Mapped[UploadSession | None] = relationship(back_populates="submissions")
    tasks: Mapped[list[GradingTask]] = relationship(back_populates="submission")


class GradingTask(Base, PKMixin, TimestampMixin):
    """批改任务 —— 每张答题卡一个任务，存 OCR 原始结果与批改结果（§5.3）。"""

    __tablename__ = "grading_task"

    submission_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student_submission.id"), nullable=False, index=True,
        comment="对应提交",
    )
    status: Mapped[GradingTaskStatus] = mapped_column(
        default=GradingTaskStatus.PENDING, nullable=False, index=True, comment="任务状态"
    )
    ocr_raw: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, comment="OCR 原始识别结果"
    )
    grading_result: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, comment="批改结果：逐题判定"
    )

    submission: Mapped[StudentSubmission] = relationship(back_populates="tasks")
