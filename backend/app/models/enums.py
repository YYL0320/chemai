"""枚举类型定义。

33 号 §八 固定 5 个业务枚举（R17：不得扩展为自由文本）：
障碍类型、考试类型、题目来源、题目审核状态、题目难度。

身份域的 2 个枚举（TeacherAccountStatus / TeacherRole）来自 §2.2，
不属 §八 的 5 个，但同样必须是枚举而非自由文本。
"""

from __future__ import annotations

from enum import Enum


class BarrierType(str, Enum):
    """障碍类型 —— 诊断引擎对错误作答的根因分类（§八）。"""

    CONCEPT = "concept"        # 概念理解型
    READING = "reading"        # 审题障碍型
    EXPRESSION = "expression"  # 表述障碍型


class ExamType(str, Enum):
    """考试类型 —— 决定统计口径：月考影响学情报告，练习影响 ZPD 计算（§八）。"""

    MONTHLY = "monthly"    # 月考
    PRACTICE = "practice"  # 练习
    HOMEWORK = "homework"  # 作业


class QuestionSource(str, Enum):
    """题目来源 —— 用于溯源与审核策略差异化（§八）。"""

    AI = "ai"            # AI 生成
    MANUAL = "manual"    # 手动录入
    DAILY = "daily"      # 日常练习
    OCR = "ocr"          # OCR 导入


class AuditStatus(str, Enum):
    """题目审核状态 —— 阻断的题目不可下发给学生（§八）。"""

    PASSED = "passed"    # 通过
    WARNING = "warning"  # 警告可用
    BLOCKED = "blocked"  # 阻断不可用


class Difficulty(str, Enum):
    """题目难度 —— 竞赛级不自动分配，仅支持手动录入（§八）。"""

    EASY = "easy"                # 简单
    MEDIUM = "medium"            # 中等
    HARD = "hard"                # 困难
    COMPETITION = "competition"  # 竞赛


class TeacherAccountStatus(str, Enum):
    """教师账号状态 —— 控制能否登录（§2.2）。"""

    PENDING = "pending"    # 待审核
    APPROVED = "approved"  # 已通过
    REJECTED = "rejected"  # 已拒绝


class AccountRole(str, Enum):
    """统一账户的角色 —— 决定登录后进入哪个端（§2.4）。"""

    TEACHER = "teacher"
    STUDENT = "student"
    PARENT = "parent"


class TeacherRole(str, Enum):
    """教师角色 —— 控制功能权限范围（§2.2）。"""

    SYS_ADMIN = "sys_admin"            # 系统管理员
    ACADEMIC_ADMIN = "academic_admin"  # 教务管理员
    SUBJECT_LEAD = "subject_lead"      # 学科组长
    TEACHER = "teacher"                # 普通教师


class ReviewStatus(str, Enum):
    """间隔复习任务状态（§3.3）。"""

    PENDING = "pending"  # 待复习
    OVERDUE = "overdue"  # 已过期（到期未完成）
    DONE = "done"        # 已完成


class WarningLevel(str, Enum):
    """学情预警级别（§3.4）。"""

    INFO = "info"        # 提示
    WARNING = "warning"  # 警告
    SEVERE = "severe"    # 严重


class UploadStatus(str, Enum):
    """答题卡上传会话状态（§5.1）。

    降级路径单独成态：OCR 效果不佳时从 DEGRADING 流转到 COMPLETED。
    """

    UPLOADED = "uploaded"    # 已上传
    PROCESSING = "processing"  # 处理中
    DEGRADING = "degrading"  # 降级处理中（OCR → 视觉模型）
    COMPLETED = "completed"  # 处理完成
    FAILED = "failed"        # 处理失败


class GradingTaskStatus(str, Enum):
    """批改任务状态（§5.3）。"""

    PENDING = "pending"        # 待处理
    PROCESSING = "processing"  # 处理中
    COMPLETED = "completed"    # 完成
    FAILED = "failed"          # 失败


class Stage(str, Enum):
    """学段（§2.1）。"""

    SENIOR = "senior"  # 高中
    JUNIOR = "junior"  # 初中


class BindRelation(str, Enum):
    """亲子关系（§四）。"""

    FATHER = "father"      # 父亲
    MOTHER = "mother"      # 母亲
    GUARDIAN = "guardian"  # 其他监护人


class BindingStatus(str, Enum):
    """亲子绑定状态（§四）。"""

    ACTIVE = "active"    # 生效中
    REVOKED = "revoked"  # 已解绑


class NotificationType(str, Enum):
    """家长通知类型（§四）。"""

    REPORT = "report"                  # 学习报告
    WARNING = "warning"                # 预警提醒
    TEACHER_MESSAGE = "teacher_message"  # 教师消息


class WarningType(str, Enum):
    """学情预警类型 —— §3.4 的四类。"""

    INACTIVE = "inactive"                # 连续未登录
    SCORE_DROP = "score_drop"            # 成绩下滑
    HIGH_ERROR_RATE = "high_error_rate"  # 高错误率
    NEW_BARRIER = "new_barrier"          # 新障碍出现
