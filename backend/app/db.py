"""数据库引擎与会话:URL 从 DATABASE_URL 环境变量读取,默认 SQLite 开发库。"""

from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

_engine = None
_session_factory = None


def get_engine():
    global _engine, _session_factory
    if _engine is None:
        url = os.environ.get("DATABASE_URL", "sqlite:///./chemai_dev.db")
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engine = create_engine(url, connect_args=connect_args)
        _session_factory = sessionmaker(bind=_engine, autoflush=False)
    return _engine


def reset_engine() -> None:
    """测试换库时清空缓存引擎。"""
    global _engine, _session_factory
    _engine = None
    _session_factory = None


def get_db():
    get_engine()
    with _session_factory() as session:
        yield session
