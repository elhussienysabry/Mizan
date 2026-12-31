"""Engine and session factory for MIZAN.

The engine is created once per process and sessions are short-lived. Import this
module only from infrastructure or from composition code, never from the domain.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.settings import DatabaseSettings


def create_engine_from_settings(settings: DatabaseSettings) -> Engine:
    """Build an engine for the given settings. Creating an engine opens no connection."""
    return create_engine(
        settings.url(),
        pool_pre_ping=True,
        future=True,
        connect_args={"connect_timeout": settings.connect_timeout},
    )


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Return a session factory bound to the given engine."""
    return sessionmaker(bind=engine, autoflush=True, expire_on_commit=False)


@contextmanager
def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    """Open one session, commit on success, roll back on error, always close."""
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Return the process-wide engine built from the environment settings."""
    return create_engine_from_settings(DatabaseSettings.from_env())


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Return the process-wide session factory."""
    return build_session_factory(get_engine())


def dispose_engine() -> None:
    """Dispose the process-wide engine and clear cached factories."""
    if get_engine.cache_info().currsize:
        try:
            get_engine().dispose()
        finally:
            get_session_factory.cache_clear()
            get_engine.cache_clear()
        return
    get_session_factory.cache_clear()
    get_engine.cache_clear()
