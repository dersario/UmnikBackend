from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class RecoveryTrain(Base):
    __tablename__ = "recovery_trains"
    __table_args__ = (
        CheckConstraint("crane_capacity_t > 0", name="ck_recovery_trains_crane_pos"),
        CheckConstraint("design_speed_kmh > 0", name="ck_recovery_trains_speed_pos"),
        CheckConstraint("ready_time_min >= 0", name="ck_recovery_trains_ready_nonneg"),
        CheckConstraint(
            "status IN ('ready','busy','maintenance')",
            name="ck_recovery_trains_status",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    base_station_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("stations.id"),
        nullable=False,
    )
    train_class: Mapped[str] = mapped_column(String(32), nullable=False)
    crane_capacity_t: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    train_weight_t: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
        server_default="400",
    )
    clearance_class: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default="1-Т",
    )
    equipment: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, server_default="[]")
    design_speed_kmh: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    ready_time_min: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="40",
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default="ready")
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

    base_station = relationship("Station", foreign_keys=[base_station_id])


class WorkNorm(Base):
    __tablename__ = "work_norms"
    __table_args__ = (
        CheckConstraint("base_duration_min > 0", name="ck_work_norms_duration_pos"),
        CheckConstraint(
            "two_trains_factor > 0 AND two_trains_factor <= 1",
            name="ck_work_norms_two_trains_range",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    incident_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, server_default="medium")
    required_crane_capacity_t: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
        server_default="0",
    )
    required_equipment: Mapped[list[Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default="[]",
    )
    base_duration_min: Mapped[int] = mapped_column(Integer, nullable=False)
    two_trains_factor: Mapped[Decimal] = mapped_column(
        Numeric(4, 2),
        nullable=False,
        server_default="0.65",
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    created_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
