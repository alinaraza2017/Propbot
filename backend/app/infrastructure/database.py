"""Database engine and sessions (SI-2)."""

from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

# Registers every mapped entity so foreign keys resolve whichever module a process imports first.
from app.domain import entities  # noqa: F401


class Database:
    """Owns the SQLAlchemy engine of the application role and hands out sessions.

    Implements SI-2 and the PostgreSQL part of OPS-2.
    """

    def __init__(self, url: str) -> None:
        """Create the pooled engine for `url`."""
        self._engine: Engine = create_engine(url, pool_pre_ping=True, pool_size=10, max_overflow=20)
        self._session_factory = sessionmaker(bind=self._engine, expire_on_commit=False)

    @property
    def engine(self) -> Engine:
        """The underlying engine."""
        return self._engine

    def session(self) -> Session:
        """Open a new session; the caller closes it."""
        return self._session_factory()

    def sessions(self) -> Iterator[Session]:
        """Yield one session per request and close it afterwards (FastAPI dependency)."""
        session = self.session()
        try:
            yield session
        finally:
            session.close()

    def is_reachable(self) -> bool:
        """True when `SELECT 1` succeeds (OPS-2)."""
        try:
            with self._engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except Exception:  # noqa: BLE001 - any failure means 'down' for the health check
            return False
        return True
