"""Export all frontend-facing Pydantic v2 DTO schemas into a single JSON Schema bundle."""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

import app.schemas as schemas_pkg

ENDPOINT_MAP: list[dict[str, Any]] = [
    {"method": "GET", "path": "/health", "response": "HealthResponse"},
    {"method": "GET", "path": "/ready", "response": "ReadinessResponse"},
    {
        "method": "POST",
        "path": "/api/v1/auth/login",
        "request": "LoginRequest",
        "response": "TokenResponse",
    },
    {
        "method": "POST",
        "path": "/api/v1/auth/refresh",
        "request": "RefreshRequest",
        "response": "TokenPairResponse",
    },
    {
        "method": "POST",
        "path": "/api/v1/auth/logout",
        "request": "LogoutRequest",
        "response": "MessageResponse",
    },
    {"method": "GET", "path": "/api/v1/auth/me", "response": "UserRead"},
    {"method": "GET", "path": "/api/v1/network/stations", "response": "list[StationRead]"},
    {"method": "GET", "path": "/api/v1/network/segments", "response": "SegmentGeoJSONCollection"},
    {"method": "GET", "path": "/api/v1/network/crossings", "response": "list[CrossingObjectRead]"},
    {"method": "GET", "path": "/api/v1/network/search", "response": "NetworkSearchResponse"},
    {"method": "GET", "path": "/api/v1/restrictions", "response": "RestrictionListResponse"},
    {"method": "GET", "path": "/api/v1/restrictions/{id}", "response": "RestrictionRead"},
    {"method": "GET", "path": "/api/v1/resources/trains", "response": "list[RecoveryTrainRead]"},
    {
        "method": "PATCH",
        "path": "/api/v1/resources/trains/{id}/status",
        "request": "RecoveryTrainStatusUpdate",
        "response": "RecoveryTrainRead",
    },
    {"method": "GET", "path": "/api/v1/incidents", "response": "IncidentListResponse"},
    {
        "method": "POST",
        "path": "/api/v1/incidents",
        "request": "IncidentCreate",
        "response": "IncidentRead",
    },
    {"method": "GET", "path": "/api/v1/incidents/{id}", "response": "IncidentRead"},
    {
        "method": "PATCH",
        "path": "/api/v1/incidents/{id}",
        "request": "IncidentUpdate",
        "response": "IncidentRead",
    },
    {
        "method": "POST",
        "path": "/api/v1/incidents/{id}/calculations",
        "request": "CalculationCreate",
        "response": "CalculationAcceptedResponse",
    },
    {"method": "GET", "path": "/api/v1/calculations/{id}", "response": "CalculationRead"},
    {"method": "POST", "path": "/api/v1/calculations/{id}/cancel", "response": "CalculationRead"},
    {
        "method": "POST",
        "path": "/api/v1/calculations/{id}/replay",
        "response": "CalculationAcceptedResponse",
    },
    {
        "method": "GET",
        "path": "/api/v1/calculations/{id}/scenarios",
        "response": "list[ScenarioRead]",
    },
    {"method": "GET", "path": "/api/v1/scenarios/compare", "response": "ScenarioCompareResponse"},
    {
        "method": "POST",
        "path": "/api/v1/scenarios/{id}/approve",
        "request": "DecisionCreate",
        "response": "DecisionRead",
    },
    {
        "method": "POST",
        "path": "/api/v1/imports/upload",
        "request": "ImportUploadParams",
        "response": "ImportJobRead",
    },
    {"method": "GET", "path": "/api/v1/imports/jobs/{id}", "response": "ImportJobRead"},
    {"method": "GET", "path": "/api/v1/imports/versions", "response": "list[DatasetVersionRead]"},
    {
        "method": "POST",
        "path": "/api/v1/imports/versions/{id}/rollback",
        "response": "RollbackResponse",
    },
    {
        "method": "GET",
        "path": "/api/v1/settings/weight-profiles",
        "response": "list[WeightProfileRead]",
    },
    {
        "method": "POST",
        "path": "/api/v1/settings/weight-profiles",
        "request": "WeightProfileCreate",
        "response": "WeightProfileRead",
    },
    {"method": "GET", "path": "/api/v1/settings/work-norms", "response": "list[WorkNormRead]"},
    {
        "method": "POST",
        "path": "/api/v1/settings/work-norms",
        "request": "WorkNormCreate",
        "response": "WorkNormRead",
    },
    {"method": "GET", "path": "/api/v1/dashboard/summary", "response": "DashboardSummaryRead"},
    {"method": "GET", "path": "/api/v1/admin/users", "response": "AdminUserListResponse"},
    {
        "method": "POST",
        "path": "/api/v1/admin/users",
        "request": "AdminUserCreate",
        "response": "AdminUserRead",
    },
    {
        "method": "PATCH",
        "path": "/api/v1/admin/users/{id}",
        "request": "AdminUserUpdate",
        "response": "AdminUserRead",
    },
    {"method": "POST", "path": "/api/v1/admin/users/{id}/block", "response": "AdminUserRead"},
    {
        "method": "POST",
        "path": "/api/v1/admin/users/{id}/reset-password",
        "request": "AdminResetPasswordRequest",
        "response": "MessageResponse",
    },
    {"method": "GET", "path": "/api/v1/audit/logs", "response": "AuditLogListResponse"},
]


def export_schemas(output_path: Path) -> None:
    definitions: dict[str, Any] = {}
    for name in schemas_pkg.__all__:
        obj = getattr(schemas_pkg, name)
        if isinstance(obj, type) and issubclass(obj, BaseModel):
            definitions[name] = obj.model_json_schema()

    bundle = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "СППР ВП — Схемы API для фронтенда",
        "version": "0.1.0",
        "endpoints": ENDPOINT_MAP,
        "schemas": definitions,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[3]
    out = root / "docs" / "api_schemas.json"
    export_schemas(out)
    print(f"Exported frontend schemas to {out}")
