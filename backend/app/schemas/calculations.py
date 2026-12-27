from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

CalculationStatus = Literal[
    "pending",
    "running",
    "completed",
    "failed",
    "cancelled",
    "timeout",
]


class CalculationCreate(BaseModel):
    weight_profile_id: int | None = Field(
        default=None,
        description="Если не указан, используется активный профиль весов",
    )
    horizon_hours: int = Field(default=48, ge=1, le=168)
    k_paths: int = Field(default=3, ge=1, le=10)
    max_scenarios: int = Field(default=15, ge=1, le=30)
    params: dict[str, Any] = Field(default_factory=dict)


class CalculationAcceptedResponse(BaseModel):
    calculation_id: int
    status: CalculationStatus = "pending"
    celery_task_id: str | None = None


class RejectedVariantSummary(BaseModel):
    reason_code: str
    reason_text: str
    count: int = Field(..., ge=1)
    sample_train_ids: list[int] = Field(default_factory=list)


class CalculationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    dataset_version_id: int
    weight_profile_id: int
    norm_version: int
    algorithm_version: str
    params: dict[str, Any] = Field(default_factory=dict)
    celery_task_id: str | None = None
    status: CalculationStatus
    error_message: str | None = None
    execution_time_ms: int | None = None
    rejected_summary: list[RejectedVariantSummary | dict[str, Any]] = Field(default_factory=list)
    created_by: int
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime


class CalculationListResponse(BaseModel):
    items: list[CalculationRead] = Field(default_factory=list)
    total: int = Field(..., ge=0)
