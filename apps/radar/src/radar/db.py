"""Database helpers: connectivity check and SQLAlchemy engine (Phase 1b+)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine


def normalize_database_url(url: str) -> str:
    """
    Use the **psycopg3** driver for bare ``postgresql://`` / ``postgres://`` URLs.

    SQLAlchemy maps ``postgresql://`` to the **psycopg2** dialect by default; this
    project depends on ``psycopg`` (v3) only, so we rewrite to ``postgresql+psycopg://``.
    """
    if url.startswith("postgresql+psycopg"):
        return url
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    return url


def get_engine(dsn: str) -> Engine:
    """Return a SQLAlchemy engine for *dsn* (``pool_pre_ping`` for reconnects)."""
    from sqlalchemy import create_engine

    return create_engine(
        normalize_database_url(dsn),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 10},
    )


def check_connection(dsn: str) -> None:
    """
    Verify that *dsn* can be used to run a trivial query.

    Raises if the connection fails. Used by integration tests and manual checks.
    """
    from sqlalchemy import text

    with get_engine(dsn).connect() as conn:
        conn.execute(text("SELECT 1"))
