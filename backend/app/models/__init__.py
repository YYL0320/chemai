"""ChemAI 主库 ORM 模型。

三库分离（R19）：本包只覆盖主库 chemai.db。Agent 检查点库与长期记忆库由
AsyncSqliteSaver / AsyncSqliteStore 自管理，跨库不做外键。

导入顺序按依赖方向排列：base/enums → org → identity → teaching →
diagnosis → family → ocr → bank。relationship 的字符串引用在 mapper 配置时
解析，因此必须让所有模块先导入完毕。
"""

from __future__ import annotations

from .base import Base, PKMixin, TimestampMixin

# 组织层级
from .org import Class, Grade, School

# 身份
from .identity import Account, Parent, Student, Teacher

# 教师入驻申请
from .application import TeacherApplication

# 教学链
from .teaching import ExamRecord, Question, StudentAnswer, TeacherClassSubject

# 诊断与学习干预
from .diagnosis import BarrierConfig, KnowledgePoint, ReviewTask, WarningLog

# 家校互通
from .family import ParentNotification, StudentParentBinding

# OCR 批改
from .ocr import GradingTask, StudentSubmission, UploadSession

# 题库
from .bank import HistoricalExam, QuestionSet, QuestionSetItem

__all__ = [
    "Base",
    "PKMixin",
    "TimestampMixin",
    "School",
    "Grade",
    "Class",
    "Account",
    "Teacher",
    "Student",
    "Parent",
    "TeacherClassSubject",
    "ExamRecord",
    "Question",
    "StudentAnswer",
    "BarrierConfig",
    "KnowledgePoint",
    "ReviewTask",
    "WarningLog",
    "StudentParentBinding",
    "ParentNotification",
    "UploadSession",
    "StudentSubmission",
    "GradingTask",
    "QuestionSet",
    "QuestionSetItem",
    "HistoricalExam",
    "TeacherApplication",
]
