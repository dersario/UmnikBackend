"""Initial schema: PostGIS, 18 tables, monthly partitions, GIST and BTREE indexes.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-27
"""

from collections.abc import Sequence
from datetime import date

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.db.partitions import build_partition_ddl, iter_months

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PARTITION_START = date(2025, 1, 1)
PARTITION_END = date(2027, 12, 1)


def upgrade() -> None:
    # 1. PostGIS extension
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    # 2. Group 5: Service entities (roles, users, refresh_tokens, dataset_versions, ...)
    op.create_table(
        "roles",
        sa.Column("code", sa.String(length=32), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(length=64), nullable=False, unique=True),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True, unique=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role_code", sa.String(length=32), sa.ForeignKey("roles.code"), nullable=False),
        sa.Column("auth_provider", sa.String(length=32), nullable=False, server_default="local"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("failed_login_attempts", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            sa.BigInteger(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])

    op.create_table(
        "dataset_versions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("entity_scope", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="draft"),
        sa.Column(
            "parent_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=True,
        ),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "row_counts",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "checksums",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("created_by", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column("rolled_back_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('draft','active','rolled_back','failed')",
            name="ck_dataset_versions_status",
        ),
    )

    op.create_table(
        "import_jobs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "dataset_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=True,
        ),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_format", sa.String(length=16), nullable=False),
        sa.Column("import_mode", sa.String(length=24), nullable=False),
        sa.Column("error_threshold", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("period_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("period_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("total_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("loaded_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_report_path", sa.String(length=512), nullable=True),
        sa.Column("celery_task_id", sa.String(length=64), nullable=True),
        sa.Column("created_by", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint(
            "file_format IN ('csv','xlsx','geojson')",
            name="ck_import_jobs_file_format",
        ),
        sa.CheckConstraint(
            "import_mode IN ('append','replace_period','upsert','dry_run')",
            name="ck_import_jobs_import_mode",
        ),
        sa.CheckConstraint(
            "status IN ('pending','running','completed','failed')",
            name="ck_import_jobs_status",
        ),
    )

    op.create_table(
        "weight_profiles",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("w1_arrival", sa.Numeric(5, 4), nullable=False),
        sa.Column("w2_recovery", sa.Numeric(5, 4), nullable=False),
        sa.Column("w3_delay", sa.Numeric(5, 4), nullable=False),
        sa.Column("w4_risk", sa.Numeric(5, 4), nullable=False),
        sa.Column("w5_reserve", sa.Numeric(5, 4), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_by", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint("w1_arrival >= 0", name="ck_weight_profiles_w1_nonneg"),
        sa.CheckConstraint("w2_recovery >= 0", name="ck_weight_profiles_w2_nonneg"),
        sa.CheckConstraint("w3_delay >= 0", name="ck_weight_profiles_w3_nonneg"),
        sa.CheckConstraint("w4_risk >= 0", name="ck_weight_profiles_w4_nonneg"),
        sa.CheckConstraint("w5_reserve >= 0", name="ck_weight_profiles_w5_nonneg"),
        sa.CheckConstraint(
            "ABS((w1_arrival + w2_recovery + w3_delay + w4_risk + w5_reserve) - 1.0) < 0.0001",
            name="ck_weight_profiles_sum_one",
        ),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=True),
        sa.Column("resource_id", sa.String(length=64), nullable=True),
        sa.Column(
            "details",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("ip_address", postgresql.INET(), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
    )
    op.execute(
        "CREATE INDEX ix_audit_logs_time_user ON audit_logs (created_at DESC, user_id, action)"
    )

    # 3. Group 1: Network (stations, segments, crossing_objects)
    op.create_table(
        "stations",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("station_type", sa.String(length=50), nullable=False),
        sa.Column("km", sa.Numeric(8, 3), nullable=True),
        sa.Column(
            "geom",
            geoalchemy2.Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column(
            "dataset_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=False,
        ),
        sa.Column(
            "superseded_by_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=True,
        ),
    )
    op.create_index("ix_stations_geom", "stations", ["geom"], postgresql_using="gist")
    op.create_index("ix_stations_code", "stations", ["code"])

    op.create_table(
        "segments",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(length=64), nullable=True),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("from_station_id", sa.BigInteger(), sa.ForeignKey("stations.id"), nullable=False),
        sa.Column("to_station_id", sa.BigInteger(), sa.ForeignKey("stations.id"), nullable=False),
        sa.Column("length_km", sa.Numeric(8, 3), nullable=False),
        sa.Column("tracks_count", sa.SmallInteger(), nullable=False),
        sa.Column("is_electrified", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("max_speed_kmh", sa.SmallInteger(), nullable=False),
        sa.Column("start_km", sa.Numeric(8, 3), nullable=False),
        sa.Column("end_km", sa.Numeric(8, 3), nullable=False),
        sa.Column(
            "geom",
            geoalchemy2.Geometry(geometry_type="LINESTRING", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column(
            "dataset_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=False,
        ),
        sa.Column(
            "superseded_by_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=True,
        ),
        sa.CheckConstraint("length_km > 0", name="ck_segments_length_pos"),
        sa.CheckConstraint("tracks_count >= 1", name="ck_segments_tracks_min"),
        sa.CheckConstraint("max_speed_kmh > 0", name="ck_segments_max_speed_pos"),
        sa.CheckConstraint("end_km >= start_km", name="ck_segments_km_order"),
    )
    op.create_index("ix_segments_geom", "segments", ["geom"], postgresql_using="gist")
    op.create_index("ix_segments_stations", "segments", ["from_station_id", "to_station_id"])

    op.create_table(
        "crossing_objects",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(length=64), nullable=True),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("segment_id", sa.BigInteger(), sa.ForeignKey("segments.id"), nullable=False),
        sa.Column("object_type", sa.String(length=32), nullable=False),
        sa.Column("km", sa.Numeric(8, 3), nullable=False),
        sa.Column("max_weight_t", sa.Numeric(8, 2), nullable=True),
        sa.Column("clearance_class", sa.String(length=32), nullable=True),
        sa.Column("hazard_radius_m", sa.Integer(), nullable=True),
        sa.Column("risk_weight", sa.Numeric(5, 2), nullable=False, server_default="0"),
        sa.Column(
            "geom",
            geoalchemy2.Geometry(geometry_type="GEOMETRY", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column(
            "dataset_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=False,
        ),
        sa.Column(
            "superseded_by_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=True,
        ),
    )
    op.create_index("ix_crossings_geom", "crossing_objects", ["geom"], postgresql_using="gist")
    op.create_index("ix_crossings_segment", "crossing_objects", ["segment_id"])

    # 4. Group 3: Resources & work norms
    op.create_table(
        "recovery_trains",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("base_station_id", sa.BigInteger(), sa.ForeignKey("stations.id"), nullable=False),
        sa.Column("train_class", sa.String(length=32), nullable=False),
        sa.Column("crane_capacity_t", sa.Numeric(8, 2), nullable=False),
        sa.Column("train_weight_t", sa.Numeric(8, 2), nullable=False, server_default="400"),
        sa.Column("clearance_class", sa.String(length=32), nullable=False, server_default="1-Т"),
        sa.Column(
            "equipment",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("design_speed_kmh", sa.SmallInteger(), nullable=False),
        sa.Column("ready_time_min", sa.SmallInteger(), nullable=False, server_default="40"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="ready"),
        sa.Column(
            "dataset_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=False,
        ),
        sa.Column(
            "superseded_by_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=True,
        ),
        sa.CheckConstraint("crane_capacity_t > 0", name="ck_recovery_trains_crane_pos"),
        sa.CheckConstraint("design_speed_kmh > 0", name="ck_recovery_trains_speed_pos"),
        sa.CheckConstraint("ready_time_min >= 0", name="ck_recovery_trains_ready_nonneg"),
        sa.CheckConstraint(
            "status IN ('ready','busy','maintenance')",
            name="ck_recovery_trains_status",
        ),
    )

    op.create_table(
        "work_norms",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("incident_type", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False, server_default="medium"),
        sa.Column(
            "required_crane_capacity_t",
            sa.Numeric(8, 2),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "required_equipment",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("base_duration_min", sa.Integer(), nullable=False),
        sa.Column("two_trains_factor", sa.Numeric(4, 2), nullable=False, server_default="0.65"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_by", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint("base_duration_min > 0", name="ck_work_norms_duration_pos"),
        sa.CheckConstraint(
            "two_trains_factor > 0 AND two_trains_factor <= 1",
            name="ck_work_norms_two_trains_range",
        ),
    )

    # 5. Group 2: Partitioned restrictions & train_schedules
    op.create_table(
        "restrictions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("external_id", sa.String(length=64), nullable=True),
        sa.Column("restriction_type", sa.String(length=32), nullable=False),
        sa.Column("segment_id", sa.BigInteger(), sa.ForeignKey("segments.id"), nullable=True),
        sa.Column("station_id", sa.BigInteger(), sa.ForeignKey("stations.id"), nullable=True),
        sa.Column("start_km", sa.Numeric(8, 3), nullable=True),
        sa.Column("end_km", sa.Numeric(8, 3), nullable=True),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("speed_limit_kmh", sa.SmallInteger(), nullable=True),
        sa.Column("available_tracks", sa.SmallInteger(), nullable=True),
        sa.Column("is_full_block", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "blocked_train_id",
            sa.BigInteger(),
            sa.ForeignKey("recovery_trains.id"),
            nullable=True,
        ),
        sa.Column("risk_weight", sa.Numeric(5, 2), nullable=False, server_default="0"),
        sa.Column("source", sa.String(length=100), nullable=False, server_default="import"),
        sa.Column(
            "params",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "dataset_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=False,
        ),
        sa.Column(
            "superseded_by_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("id", "valid_from", name="pk_restrictions"),
        sa.CheckConstraint(
            "restriction_type IN ('speed_limit','window','planned_repair',"
            "'unplanned_closure','emergency_event')",
            name="ck_restrictions_type",
        ),
        sa.CheckConstraint(
            "segment_id IS NOT NULL OR station_id IS NOT NULL",
            name="ck_restrictions_location",
        ),
        sa.CheckConstraint(
            "end_km IS NULL OR start_km IS NULL OR end_km >= start_km",
            name="ck_restrictions_km_order",
        ),
        sa.CheckConstraint(
            "valid_to IS NULL OR valid_to > valid_from",
            name="ck_restrictions_time_order",
        ),
        sa.CheckConstraint(
            "speed_limit_kmh IS NULL OR speed_limit_kmh > 0",
            name="ck_restrictions_speed_pos",
        ),
        sa.CheckConstraint(
            "available_tracks IS NULL OR available_tracks >= 0",
            name="ck_restrictions_tracks_nonneg",
        ),
        postgresql_partition_by="RANGE (valid_from)",
    )
    op.create_index(
        "ix_restrictions_seg_time",
        "restrictions",
        ["segment_id", "valid_from", "valid_to"],
        postgresql_where=sa.text("superseded_by_version_id IS NULL"),
    )
    op.create_index(
        "ix_restrictions_open_ended",
        "restrictions",
        ["segment_id", "valid_from"],
        postgresql_where=sa.text("valid_to IS NULL AND superseded_by_version_id IS NULL"),
    )
    op.create_index("ix_restrictions_km", "restrictions", ["segment_id", "start_km", "end_km"])
    op.create_index("ix_restrictions_ver", "restrictions", ["dataset_version_id"])

    op.create_table(
        "train_schedules",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("segment_id", sa.BigInteger(), sa.ForeignKey("segments.id"), nullable=False),
        sa.Column("train_number", sa.String(length=24), nullable=False),
        sa.Column("train_category", sa.String(length=24), nullable=False),
        sa.Column("direction", sa.SmallInteger(), nullable=False),
        sa.Column("track_number", sa.SmallInteger(), nullable=False, server_default="1"),
        sa.Column("enter_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("exit_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("priority_weight", sa.Numeric(4, 2), nullable=False, server_default="1.0"),
        sa.Column(
            "dataset_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=False,
        ),
        sa.Column(
            "superseded_by_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("id", "enter_at", name="pk_train_schedules"),
        sa.CheckConstraint("direction IN (1, -1)", name="ck_train_schedules_direction"),
        sa.CheckConstraint("exit_at > enter_at", name="ck_train_schedules_time_order"),
        postgresql_partition_by="RANGE (enter_at)",
    )
    op.create_index(
        "ix_train_schedules_seg_time",
        "train_schedules",
        ["segment_id", "enter_at", "exit_at"],
        postgresql_where=sa.text("superseded_by_version_id IS NULL"),
    )
    op.create_index("ix_train_schedules_ver", "train_schedules", ["dataset_version_id"])

    # Create monthly partitions for 2025-01 .. 2027-12
    for year, month in iter_months(PARTITION_START, PARTITION_END):
        op.execute(build_partition_ddl("restrictions", year, month))
        op.execute(build_partition_ddl("train_schedules", year, month))

    # 6. Group 4: Incidents, calculations, scenarios, decisions
    op.create_table(
        "incidents",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("incident_type", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False, server_default="medium"),
        sa.Column("segment_id", sa.BigInteger(), sa.ForeignKey("segments.id"), nullable=True),
        sa.Column("station_id", sa.BigInteger(), sa.ForeignKey("stations.id"), nullable=True),
        sa.Column("km", sa.Numeric(8, 3), nullable=True),
        sa.Column(
            "geom",
            geoalchemy2.Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "params",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="new"),
        sa.Column("created_by", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint(
            "status IN ('new','calculating','calculated','approved','closed')",
            name="ck_incidents_status",
        ),
    )
    op.create_index("ix_incidents_geom", "incidents", ["geom"], postgresql_using="gist")

    op.create_table(
        "calculations",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "incident_id",
            sa.BigInteger(),
            sa.ForeignKey("incidents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "dataset_version_id",
            sa.BigInteger(),
            sa.ForeignKey("dataset_versions.id"),
            nullable=False,
        ),
        sa.Column(
            "weight_profile_id",
            sa.BigInteger(),
            sa.ForeignKey("weight_profiles.id"),
            nullable=False,
        ),
        sa.Column("norm_version", sa.Integer(), nullable=False),
        sa.Column("algorithm_version", sa.String(length=32), nullable=False),
        sa.Column(
            "params",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("celery_task_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("execution_time_ms", sa.Integer(), nullable=True),
        sa.Column(
            "rejected_summary",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("created_by", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint(
            "status IN ('pending','running','completed','failed','cancelled','timeout')",
            name="ck_calculations_status",
        ),
    )
    op.execute(
        "CREATE INDEX ix_calculations_incident ON calculations (incident_id, created_at DESC)"
    )

    op.create_table(
        "scenarios",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "calculation_id",
            sa.BigInteger(),
            sa.ForeignKey("calculations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("rank", sa.SmallInteger(), nullable=False),
        sa.Column("total_score", sa.Numeric(8, 6), nullable=False),
        sa.Column("scheme", sa.String(length=16), nullable=False),
        sa.Column("train_ids", postgresql.ARRAY(sa.BigInteger()), nullable=False),
        sa.Column("departure_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("arrival_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recovery_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("k1_arrival_min", sa.Numeric(10, 2), nullable=False),
        sa.Column("k2_recovery_min", sa.Numeric(10, 2), nullable=False),
        sa.Column("k3_delay_train_hours", sa.Numeric(10, 2), nullable=False),
        sa.Column("k4_risk_score", sa.Numeric(10, 4), nullable=False),
        sa.Column("k5_reserve_weakening", sa.Numeric(6, 4), nullable=False),
        sa.Column("criteria_contributions", postgresql.JSONB(), nullable=False),
        sa.Column("route_data", postgresql.JSONB(), nullable=False),
        sa.Column("applied_restrictions", postgresql.JSONB(), nullable=False),
        sa.Column("justification_text", sa.Text(), nullable=False),
        sa.CheckConstraint("scheme IN ('single','double')", name="ck_scenarios_scheme"),
    )
    op.create_index("ix_scenarios_calc_rank", "scenarios", ["calculation_id", "rank"])

    op.create_table(
        "decisions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("incident_id", sa.BigInteger(), sa.ForeignKey("incidents.id"), nullable=False),
        sa.Column(
            "calculation_id",
            sa.BigInteger(),
            sa.ForeignKey("calculations.id"),
            nullable=False,
        ),
        sa.Column("scenario_id", sa.BigInteger(), sa.ForeignKey("scenarios.id"), nullable=False),
        sa.Column("approved_by", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column(
            "approved_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column("comment", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("decisions")
    op.drop_table("scenarios")
    op.drop_table("calculations")
    op.drop_table("incidents")
    op.execute("DROP TABLE IF EXISTS train_schedules CASCADE")
    op.execute("DROP TABLE IF EXISTS restrictions CASCADE")
    op.drop_table("work_norms")
    op.drop_table("recovery_trains")
    op.drop_table("crossing_objects")
    op.drop_table("segments")
    op.drop_table("stations")
    op.drop_table("audit_logs")
    op.drop_table("weight_profiles")
    op.drop_table("import_jobs")
    op.drop_table("dataset_versions")
    op.drop_table("refresh_tokens")
    op.drop_table("users")
    op.drop_table("roles")
