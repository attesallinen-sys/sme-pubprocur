"""Alembic migrations (Phase 1b).

DB integration tests need Docker Compose + DATABASE_URL.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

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
def test_alembic_upgrade_head_idempotent() -> None:
    """``alembic upgrade head`` succeeds on an empty DB and is safe to repeat."""
    root = _radar_root()
    env = {**os.environ, "DATABASE_URL": os.environ["DATABASE_URL"]}
    for _ in range(2):
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=root,
            check=True,
            env=env,
            capture_output=True,
            text=True,
        )


def test_alembic_upgrade_requires_database_url() -> None:
    """Migrations refuse to run without ``DATABASE_URL`` (clear operator error)."""
    root = _radar_root()
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "DATABASE_URL" in (result.stderr + result.stdout)
