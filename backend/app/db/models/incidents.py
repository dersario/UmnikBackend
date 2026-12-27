from datetime import datetime
from decimal import Decimal
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint(
            "status IN ('new','calculating','calculated','approved','closed')",
            name="ck_incidents_status",
        ),
        Index("ix_incidents_geom", "geom", postgresql_using="gist"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    incident_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, server_default="medium")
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
    km: Mapped[Decimal | None] = mapped_column(Numeric(8, 3), nullable=True)
    geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
        nullable=False,
    )
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    params: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default="new")
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    calculations: Mapped[list["Calculation"]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan",
    )


class Calculation(Base):
    __tablename__ = "calculations"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','running','completed','failed','cancelled','timeout')",
            name="ck_calculations_status",
        ),
        Index("ix_calculations_incident", "incident_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    incident_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("incidents.id", ondelete="CASCADE"),
        nullable=False,
    )
    dataset_version_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=False,
    )
    weight_profile_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("weight_profiles.id"),
        nullable=False,
    )
    norm_version: Mapped[int] = mapped_column(Integer, nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(32), nullable=False)
    params: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    celery_task_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default="pending")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rejected_summary: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, server_default="[]")
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    incident: Mapped["Incident"] = relationship(back_populates="calculations")
    scenarios: Mapped[list["Scenario"]] = relationship(
        back_populates="calculation",
        cascade="all, delete-orphan",
    )


class Scenario(Base):
    __tablename__ = "scenarios"
    __table_args__ = (
        CheckConstraint("scheme IN ('single','double')", name="ck_scenarios_scheme"),
        Index("ix_scenarios_calc_rank", "calculation_id", "rank"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    calculation_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("calculations.id", ondelete="CASCADE"),
        nullable=False,
    )
    rank: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    total_score: Mapped[Decimal] = mapped_column(Numeric(8, 6), nullable=False)
    scheme: Mapped[str] = mapped_column(String(16), nullable=False)
    train_ids: Mapped[list[int]] = mapped_column(ARRAY(BigInteger), nullable=False)
    departure_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    arrival_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recovery_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    k1_arrival_min: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    k2_recovery_min: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    k3_delay_train_hours: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    k4_risk_score: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    k5_reserve_weakening: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False)
    criteria_contributions: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    route_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    applied_restrictions: Mapped[list[Any]] = mapped_column(JSONB, nullable=False)
    justification_text: Mapped[str] = mapped_column(Text, nullable=False)

    calculation: Mapped["Calculation"] = relationship(back_populates="scenarios")


class Decision(Base):
    __tablename__ = "decisions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    incident_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("incidents.id"),
        nullable=False,
    )
    calculation_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("calculations.id"),
        nullable=False,
    )
    scenario_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("scenarios.id"),
        nullable=False,
    )
    approved_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    approved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
