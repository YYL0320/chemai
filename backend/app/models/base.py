"""SQLAlchemy 声明式基类与通用 Mixin。

依据 33 号 §十：三库分离（主库 / Agent 检查点库 / Agent 长期记忆库），跨库不做外键。
本模块只提供主库基类；Agent 两库的表由 AsyncSqliteSaver / AsyncSqliteStore 自行管理，
不在此手写 ORM 模型（R19）。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """主库声明式基类，对应 chemai.db。"""


class TimestampMixin:
    """创建/更新时间戳。所有业务表共用的审计字段。"""

    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间",
    )


class PKMixin:
    """自增主键。"""

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="主键"
    )
