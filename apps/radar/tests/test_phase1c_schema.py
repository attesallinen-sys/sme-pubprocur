"""Phase 1c schema + seed integration (PostgreSQL when DATABASE_URL is set)."""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from radar.db import get_engine

_SKIP_NO_DB = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason=(
        "DATABASE_URL not set — start Postgres (docker compose), export DATABASE_URL; "
        "see apps/radar/CLAUDE.md"
    ),
)


def _radar_root() -> Path:
    return Path(__file__).resolve().parents[1]


@_SKIP_NO_DB
def test_migrations_apply_and_placeholder_sources_seeded() -> None:
    """``alembic upgrade head`` creates schema and seed migration adds ≥3 sources."""
    root = _radar_root()
    env = {**os.environ, "DATABASE_URL": os.environ["DATABASE_URL"]}
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=root,
        check=True,
        env=env,
        capture_output=True,
        text=True,
    )

    engine = get_engine(os.environ["DATABASE_URL"])
    with engine.connect() as conn:
        n = conn.execute(text("SELECT COUNT(*) FROM sources")).scalar()
        assert n is not None and n >= 3
        ted = conn.execute(
            text("SELECT id FROM sources WHERE name = :n"),
            {"n": "TED (placeholder)"},
        ).scalar()
        assert ted is not None


@_SKIP_NO_DB
def test_notice_dedupe_unique_constraint() -> None:
    """Second insert with same (source_id, external_id) fails (DB-level dedupe)."""
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=_radar_root(),
        check=True,
        env={**os.environ, "DATABASE_URL": os.environ["DATABASE_URL"]},
        capture_output=True,
        text=True,
    )

    engine = get_engine(os.environ["DATABASE_URL"])
    ext = f"dedupe-{uuid.uuid4()}"
    with engine.begin() as conn:
        sid = conn.execute(
            text("SELECT id FROM sources WHERE name = :n"),
            {"n": "TED (placeholder)"},
        ).scalar()
        assert sid is not None
        conn.execute(
            text(
                """
                INSERT INTO notices (
                    source_id, external_id, parser_version, title, url
                ) VALUES (
                    :sid, :e, 'v0-test', 't', 'https://example.invalid/n'
                )
                """
            ),
            {"sid": sid, "e": ext},
        )

    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            sid = conn.execute(
                text("SELECT id FROM sources WHERE name = :n"),
                {"n": "TED (placeholder)"},
            ).scalar()
            conn.execute(
                text(
                    """
                    INSERT INTO notices (
                        source_id, external_id, parser_version, title, url
                    ) VALUES (
                        :sid, :e, 'v0-dup', 't2', 'https://example.invalid/n2'
                    )
                    """
                ),
                {"sid": sid, "e": ext},
            )
