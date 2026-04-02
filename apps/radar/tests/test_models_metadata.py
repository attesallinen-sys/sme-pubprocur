"""ORM metadata sanity (no database required)."""

from __future__ import annotations

from radar.models import (
    Base,
    DigestSend,
    Event,
    IngestRun,
    Notice,
    Profile,
    Source,
    Subscription,
)


def test_base_metadata_lists_phase1c_tables() -> None:
    names = sorted(Base.metadata.tables.keys())
    assert names == [
        "digest_sends",
        "events",
        "ingest_runs",
        "notices",
        "profiles",
        "sources",
        "subscriptions",
    ]


def test_models_import_round_trip() -> None:
    """Ensure mapped classes are wired (relationships resolve)."""
    assert Source.__tablename__ == "sources"
    assert Notice.__table__.c.source_id is not None
    assert IngestRun.__table__.c.source_id is not None
    assert Profile.__table__.c.profile_json is not None
    assert Subscription.__table__.c.max_n is not None
    assert DigestSend.__table__.c.notice_ids is not None
    assert "metadata" in Event.__table__.c
