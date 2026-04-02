"""Postgres connectivity (Phase 1a). Requires Docker Compose + DATABASE_URL."""

import os

import pytest

from radar.db import check_connection

pytestmark = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason=(
        "DATABASE_URL not set — start Postgres (docker compose), export DATABASE_URL; "
        "see apps/radar/CLAUDE.md"
    ),
)


def test_database_connects() -> None:
    check_connection(os.environ["DATABASE_URL"])
