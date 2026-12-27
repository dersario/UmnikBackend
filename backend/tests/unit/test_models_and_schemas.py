from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from pydantic import BaseModel, ValidationError

import app.schemas as schemas_pkg
from app.db.base import Base
from app.db.models import *  # noqa: F403
from app.db.partitions import build_partition_ddl, iter_months
from app.main import app
from app.schemas.incidents import IncidentCreate
from app.schemas.settings import WeightProfileCreate

EXPECTED_TABLES = {
    "stations",
    "segments",
    "crossing_objects",
    "restrictions",
    "train_schedules",
    "recovery_trains",
    "work_norms",
    "incidents",
    "calculations",
    "scenarios",
    "decisions",
    "roles",
    "users",
    "refresh_tokens",
    "dataset_versions",
    "import_jobs",
    "weight_profiles",
    "audit_logs",
}


def test_all_18_tables_registered_in_metadata() -> None:
    actual = set(Base.metadata.tables.keys())
    assert EXPECTED_TABLES.issubset(actual)
    assert len(EXPECTED_TABLES) == 18


def test_partition_helper() -> None:
    months = iter_months(date(2025, 11, 1), date(2026, 2, 1))
    assert months == [(2025, 11), (2025, 12), (2026, 1), (2026, 2)]

    ddl = build_partition_ddl("train_schedules", 2026, 12)
    assert "train_schedules_2026_12" in ddl
    assert "PARTITION OF train_schedules" in ddl
    assert "2026-12-01 00:00:00+00" in ddl
    assert "2027-01-01 00:00:00+00" in ddl

    with pytest.raises(ValueError):
        build_partition_ddl("unknown_table", 2026, 1)


def test_incident_create_requires_segment_or_station() -> None:
    with pytest.raises(ValidationError):
        IncidentCreate(
            title="Сход вагонов",
            incident_type="derailment",
            lat=55.75,
            lon=37.61,
            occurred_at=datetime.now(UTC),
        )

    valid = IncidentCreate(
        title="Сход вагонов",
        incident_type="derailment",
        segment_id=10,
        km=Decimal("12.500"),
        lat=55.75,
        lon=37.61,
        occurred_at=datetime.now(UTC),
    )
    assert valid.segment_id == 10


def test_weight_profile_sum_must_equal_one() -> None:
    valid = WeightProfileCreate(
        name="Базовый",
        w1_arrival=Decimal("0.30"),
        w2_recovery=Decimal("0.30"),
        w3_delay=Decimal("0.15"),
        w4_risk=Decimal("0.15"),
        w5_reserve=Decimal("0.10"),
    )
    assert valid.name == "Базовый"

    with pytest.raises(ValidationError):
        WeightProfileCreate(
            name="Невалидный",
            w1_arrival=Decimal("0.50"),
            w2_recovery=Decimal("0.50"),
            w3_delay=Decimal("0.10"),
            w4_risk=Decimal("0.00"),
            w5_reserve=Decimal("0.00"),
        )


def test_all_exported_schemas_produce_valid_json_schema() -> None:
    model_count = 0
    for name in schemas_pkg.__all__:
        obj = getattr(schemas_pkg, name)
        if isinstance(obj, type) and issubclass(obj, BaseModel):
            schema = obj.model_json_schema()
            assert "properties" in schema or "$defs" in schema or "type" in schema
            model_count += 1
    assert model_count >= 40


def test_openapi_schema_exposes_all_domain_endpoints() -> None:
    schema = app.openapi()
    paths = set(schema["paths"].keys())
    required_paths = {
        "/health",
        "/ready",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
        "/api/v1/network/stations",
        "/api/v1/network/segments",
        "/api/v1/network/crossings",
        "/api/v1/network/search",
        "/api/v1/restrictions",
        "/api/v1/restrictions/{restriction_id}",
        "/api/v1/resources/trains",
        "/api/v1/resources/trains/{train_id}/status",
        "/api/v1/incidents",
        "/api/v1/incidents/{incident_id}",
        "/api/v1/incidents/{incident_id}/calculations",
        "/api/v1/incidents/{incident_id}/decisions",
        "/api/v1/calculations/{calculation_id}",
        "/api/v1/calculations/{calculation_id}/cancel",
        "/api/v1/calculations/{calculation_id}/replay",
        "/api/v1/calculations/{calculation_id}/scenarios",
        "/api/v1/scenarios/compare",
        "/api/v1/scenarios/{scenario_id}/approve",
        "/api/v1/imports/upload",
        "/api/v1/imports/jobs/{job_id}",
        "/api/v1/imports/jobs/{job_id}/errors.csv",
        "/api/v1/imports/versions",
        "/api/v1/imports/versions/{version_id}/rollback",
        "/api/v1/imports/templates/{entity_type}",
        "/api/v1/settings/weight-profiles",
        "/api/v1/settings/work-norms",
        "/api/v1/dashboard/summary",
        "/api/v1/admin/users",
        "/api/v1/admin/users/{user_id}",
        "/api/v1/admin/users/{user_id}/block",
        "/api/v1/admin/users/{user_id}/reset-password",
        "/api/v1/audit/logs",
    }
    missing = required_paths - paths
    assert not missing, f"Missing OpenAPI paths: {missing}"
