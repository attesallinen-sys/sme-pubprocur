"""SQLAlchemy domain models (Phase 1c — see docs/RADAR_IMPLEMENTATION_PLAN.md §4)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Declarative base for Radar tables."""


class Source(Base):
    """Official notice source (TED, national portal, …)."""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    base_url: Mapped[str] = mapped_column(Text, nullable=False)
    # api | scrape — freeze may refine; stored as short string for simple migrations
    ingest_kind: Mapped[str] = mapped_column(String(16), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    notices: Mapped[list[Notice]] = relationship(back_populates="source")
    ingest_runs: Mapped[list[IngestRun]] = relationship(back_populates="source")


class Notice(Base):
    """Normalized procurement notice; dedupe key (source_id, external_id)."""

    __tablename__ = "notices"
    __table_args__ = (
        UniqueConstraint("source_id", "external_id", name="uq_notices_source_external"),
        Index("ix_notices_source_id", "source_id"),
        Index("ix_notices_deadline_at", "deadline_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("sources.id", ondelete="RESTRICT"), nullable=False
    )
    external_id: Mapped[str] = mapped_column(String(512), nullable=False)
    parser_version: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_ref: Mapped[str | None] = mapped_column(Text, nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    buyer: Mapped[str | None] = mapped_column(Text, nullable=True)
    deadline_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    url: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_fields: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    source: Mapped[Source] = relationship(back_populates="notices")
    events: Mapped[list[Event]] = relationship(back_populates="notice")


class IngestRun(Base):
    """One ingest execution for a source."""

    __tablename__ = "ingest_runs"
    __table_args__ = (
        Index("ix_ingest_runs_source_started", "source_id", "started_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("sources.id", ondelete="CASCADE"), nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    fetched_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    parsed_ok_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )

    source: Mapped[Source] = relationship(back_populates="ingest_runs")


class Profile(Base):
    """Structured match profile (v0 JSON schema TBD — store as JSONB)."""

    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    profile_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class Subscription(Base):
    """Digest preferences per user (email-first product)."""

    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    digest_hour: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="8"
    )  # 0–23 local wall clock; policy TBD
    timezone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    max_n: Mapped[int] = mapped_column(Integer, nullable=False, server_default="5")
    last_minute_opt_in: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False)


class DigestSend(Base):
    """Record of a digest email send (notice_ids for audit / metrics)."""

    __tablename__ = "digest_sends"
    __table_args__ = (Index("ix_digest_sends_user_sent", "user_id", "sent_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    notice_ids: Mapped[list[int]] = mapped_column(
        ARRAY(BigInteger), nullable=False, server_default=text("'{}'::bigint[]")
    )
    provider_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)


class Event(Base):
    """Pilot metrics: opens, clicks, thumbs, etc. (design doc instrumentation)."""

    __tablename__ = "events"
    __table_args__ = (Index("ix_events_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    notice_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("notices.id", ondelete="SET NULL"), nullable=True
    )
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    notice: Mapped[Notice | None] = relationship(back_populates="events")
