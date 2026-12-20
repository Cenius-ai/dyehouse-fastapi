"""Database engine, session factory and schema creation.

The app ships SQLite only: the file lives inside the project tree, foreign keys
are enabled on every connection, and the schema is created on the normal boot
path so a fresh clone reaches a working, seeded app with no manual migrate step.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app import config

logger = logging.getLogger("dyehouse.db")


class Base(DeclarativeBase):
    """Declarative base shared by every ORM model."""


def _database_url() -> str:
    """Honour DATABASE_URL when it is a SQLite URL, otherwise use the local file.

    Dyehouse deliberately ships no external-driver dependency, so a non-SQLite
    DATABASE_URL (a provisioned Postgres, say) is refused with a warning rather
    than allowed to crash the boot.
    """
    configured = config.DATABASE_URL
    if configured:
        if configured.startswith("sqlite"):
            return configured
        scheme = configured.split("://", 1)[0]
        logger.warning(
            "DATABASE_URL uses scheme %r but Dyehouse ships only the SQLite driver; "
            "falling back to the embedded file at %s",
            scheme,
            config.DB_PATH,
        )
    ensure_data_dir()
    return f"sqlite:///{config.DB_PATH}"


def ensure_data_dir() -> Path:
    """Create the directory holding the SQLite file (sqlite will not do it)."""
    parent = config.DB_PATH.parent
    parent.mkdir(parents=True, exist_ok=True)
    return parent


DATABASE_URL = _database_url()
_is_sqlite = DATABASE_URL.startswith("sqlite")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
    future=True,
)


@event.listens_for(engine, "connect")
def _enable_foreign_keys(dbapi_connection, _connection_record) -> None:
    if not _is_sqlite:
        return
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


def init_db() -> None:
    """Create tables for any model that does not have one yet (idempotent)."""
    from app import models  # noqa: F401  (import registers the mappers)

    ensure_data_dir()
    Base.metadata.create_all(engine)
    logger.info("database ready at %s", DATABASE_URL)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Transactional session for scripts (seed) and startup work."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
