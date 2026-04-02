"""Seed placeholder sources until scope freeze (see §7).

Revision ID: 003_seed_sources
Revises: 002_phase1c
Create Date: 2026-04-02

"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "003_seed_sources"
down_revision = "002_phase1c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    tbl = sa.table(
        "sources",
        sa.column("name", sa.String),
        sa.column("base_url", sa.Text),
        sa.column("ingest_kind", sa.String),
        sa.column("active", sa.Boolean),
    )
    op.bulk_insert(
        tbl,
        [
            {
                "name": "TED (placeholder)",
                "base_url": "https://ted.europa.eu/",
                "ingest_kind": "api",
                "active": True,
            },
            {
                "name": "National portal A (placeholder)",
                "base_url": "https://example.invalid/national-portal-a",
                "ingest_kind": "scrape",
                "active": True,
            },
            {
                "name": "National portal B (placeholder)",
                "base_url": "https://example.invalid/national-portal-b",
                "ingest_kind": "api",
                "active": False,
            },
        ],
    )


def downgrade() -> None:
    # Skip rows still referenced by notices (FK); dev DBs may have test inserts.
    op.execute(
        sa.text(
            "DELETE FROM sources WHERE name IN ("
            "'TED (placeholder)', "
            "'National portal A (placeholder)', "
            "'National portal B (placeholder)')"
            " AND id NOT IN (SELECT source_id FROM notices)"
        )
    )
