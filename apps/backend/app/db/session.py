"""Database engine and session factory."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.db.models import Base

_engine = None
_SessionLocal = None


def get_engine():
    global _engine, _SessionLocal
    if _engine is None:
        settings = get_settings()
        connect_args = {}
        if settings.database_url.startswith("sqlite"):
            connect_args["check_same_thread"] = False
        _engine = create_engine(
            settings.database_url,
            connect_args=connect_args,
            pool_pre_ping=True,
        )

        @event.listens_for(_engine, "connect")
        def _sqlite_pragma(dbapi_conn, _connection_record):
            if settings.database_url.startswith("sqlite"):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
    return _engine


def init_db() -> None:
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    _migrate_sqlite_columns(engine)


def _migrate_sqlite_columns(engine) -> None:
    """Add columns introduced after first ship (SQLite has no ALTER IF NOT EXISTS)."""
    if not str(engine.url).startswith("sqlite"):
        return
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    if "approvals" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("approvals")}
        if "risk_level" not in cols:
            with engine.begin() as conn:
                conn.execute(
                    text("ALTER TABLE approvals ADD COLUMN risk_level VARCHAR(16) DEFAULT 'MEDIUM'")
                )
    if "audit_log" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("audit_log")}
        with engine.begin() as conn:
            if "profile_id" not in cols:
                conn.execute(text("ALTER TABLE audit_log ADD COLUMN profile_id VARCHAR(64)"))
            if "approval_id" not in cols:
                conn.execute(text("ALTER TABLE audit_log ADD COLUMN approval_id VARCHAR(64)"))


def get_session_factory() -> sessionmaker:
    get_engine()
    return _SessionLocal


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    factory = get_session_factory()
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency."""
    factory = get_session_factory()
    db = factory()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
