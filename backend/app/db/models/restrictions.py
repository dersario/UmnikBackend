from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    SmallInteger,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Restriction(Base):
    __tablename__ = "restrictions"
    __table_args__ = (
        CheckConstraint(
            "restriction_type IN ('speed_limit','window','planned_repair',"
            "'unplanned_closure','emergency_event')",
            name="ck_restrictions_type",
        ),
        CheckConstraint(
            "segment_id IS NOT NULL OR station_id IS NOT NULL",
            name="ck_restrictions_location",
        ),
        CheckConstraint(
            "end_km IS NULL OR start_km IS NULL OR end_km >= start_km",
            name="ck_restrictions_km_order",
        ),
        CheckConstraint(
            "valid_to IS NULL OR valid_to > valid_from",
            name="ck_restrictions_time_order",
        ),
        CheckConstraint(
            "speed_limit_kmh IS NULL OR speed_limit_kmh > 0",
            name="ck_restrictions_speed_pos",
        ),
        CheckConstraint(
            "available_tracks IS NULL OR available_tracks >= 0",
            name="ck_restrictions_tracks_nonneg",
        ),
        Index(
            "ix_restrictions_seg_time",
            "segment_id",
            "valid_from",
            "valid_to",
            postgresql_where=text("superseded_by_version_id IS NULL"),
        ),
        Index(
            "ix_restrictions_open_ended",
            "segment_id",
            "valid_from",
            postgresql_where=text("valid_to IS NULL AND superseded_by_version_id IS NULL"),
        ),
        Index("ix_restrictions_km", "segment_id", "start_km", "end_km"),
        Index("ix_restrictions_ver", "dataset_version_id"),
        {"postgresql_partition_by": "RANGE (valid_from)"},
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    external_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    restriction_type: Mapped[str] = mapped_column(String(32), nullable=False)
    segment_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("segments.id"),
        nullable=True,
    )
    station_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("stations.id"),
        nullable=True,
    )
    start_km: Mapped[Decimal | None] = mapped_column(Numeric(8, 3), nullable=True)
    end_km: Mapped[Decimal | None] = mapped_column(Numeric(8, 3), nullable=True)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    valid_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    speed_limit_kmh: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    available_tracks: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    is_full_block: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    blocked_train_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("recovery_trains.id"),
        nullable=True,
    )
    risk_weight: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, server_default="0")
    source: Mapped[str] = mapped_column(String(100), nullable=False, server_default="import")
    params: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    dataset_version_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=False,
    )
    superseded_by_version_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=True,
    )


class TrainSchedule(Base):
    __tablename__ = "train_schedules"
    __table_args__ = (
        CheckConstraint("direction IN (1, -1)", name="ck_train_schedules_direction"),
        CheckConstraint("exit_at > enter_at", name="ck_train_schedules_time_order"),
        Index(
            "ix_train_schedules_seg_time",
            "segment_id",
            "enter_at",
            "exit_at",
            postgresql_where=text("superseded_by_version_id IS NULL"),
        ),
        Index("ix_train_schedules_ver", "dataset_version_id"),
        {"postgresql_partition_by": "RANGE (enter_at)"},
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    segment_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("segments.id"),
        nullable=False,
    )
    train_number: Mapped[str] = mapped_column(String(24), nullable=False)
    train_category: Mapped[str] = mapped_column(String(24), nullable=False)
    direction: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    track_number: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="1")
    enter_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    exit_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    priority_weight: Mapped[Decimal] = mapped_column(
        Numeric(4, 2),
        nullable=False,
        server_default="1.0",
    )
    dataset_version_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=False,
    )
    superseded_by_version_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=True,
    )
