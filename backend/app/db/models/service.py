from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft','active','rolled_back','failed')",
            name="ck_dataset_versions_status",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    entity_scope: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default="draft")
    parent_version_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=True,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    row_counts: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default="{}",
    )
    checksums: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default="{}",
    )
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
    rolled_back_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ImportJob(Base):
    __tablename__ = "import_jobs"
    __table_args__ = (
        CheckConstraint(
            "file_format IN ('csv','xlsx','geojson')",
            name="ck_import_jobs_file_format",
        ),
        CheckConstraint(
            "import_mode IN ('append','replace_period','upsert','dry_run')",
            name="ck_import_jobs_import_mode",
        ),
        CheckConstraint(
            "status IN ('pending','running','completed','failed')",
            name="ck_import_jobs_status",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    dataset_version_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=True,
    )
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_format: Mapped[str] = mapped_column(String(16), nullable=False)
    import_mode: Mapped[str] = mapped_column(String(24), nullable=False)
    error_threshold: Mapped[int] = mapped_column(Integer, nullable=False, server_default="100")
    period_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    period_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default="pending")
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    loaded_rows: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    error_rows: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    error_report_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    celery_task_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class WeightProfile(Base):
    __tablename__ = "weight_profiles"
    __table_args__ = (
        CheckConstraint("w1_arrival >= 0", name="ck_weight_profiles_w1_nonneg"),
        CheckConstraint("w2_recovery >= 0", name="ck_weight_profiles_w2_nonneg"),
        CheckConstraint("w3_delay >= 0", name="ck_weight_profiles_w3_nonneg"),
        CheckConstraint("w4_risk >= 0", name="ck_weight_profiles_w4_nonneg"),
        CheckConstraint("w5_reserve >= 0", name="ck_weight_profiles_w5_nonneg"),
        CheckConstraint(
            "ABS((w1_arrival + w2_recovery + w3_delay + w4_risk + w5_reserve) - 1.0) < 0.0001",
            name="ck_weight_profiles_sum_one",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    w1_arrival: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    w2_recovery: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    w3_delay: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    w4_risk: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    w5_reserve: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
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


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_time_user", "created_at", "user_id", "action"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id"),
        nullable=True,
    )
    username: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    ip_address: Mapped[str | None] = mapped_column(INET, nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
