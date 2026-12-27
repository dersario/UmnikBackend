from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ImportEntityType = Literal[
    "stations",
    "segments",
    "crossing_objects",
    "recovery_trains",
    "restrictions",
    "train_schedules",
]
ImportFileFormat = Literal["csv", "xlsx", "geojson"]
ImportMode = Literal["append", "replace_period", "upsert", "dry_run"]
ImportJobStatus = Literal["pending", "running", "completed", "failed"]
DatasetVersionStatus = Literal["draft", "active", "rolled_back", "failed"]


class ImportUploadParams(BaseModel):
    entity_type: ImportEntityType
    import_mode: ImportMode = "append"
    error_threshold: int = Field(default=100, ge=0, le=100000)
    period_from: datetime | None = None
    period_to: datetime | None = None
    description: str | None = Field(default=None, max_length=1000)


class ImportJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_version_id: int | None = None
    entity_type: str
    file_name: str
    file_format: ImportFileFormat
    import_mode: ImportMode
    error_threshold: int
    period_from: datetime | None = None
    period_to: datetime | None = None
    status: ImportJobStatus
    total_rows: int
    loaded_rows: int
    error_rows: int
    error_report_url: str | None = None
    celery_task_id: str | None = None
    created_by: int
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime


class DatasetVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entity_scope: str
    status: DatasetVersionStatus
    parent_version_id: int | None = None
    description: str | None = None
    row_counts: dict[str, int] = Field(default_factory=dict)
    checksums: dict[str, Any] = Field(default_factory=dict)
    created_by: int | None = None
    created_at: datetime
    rolled_back_at: datetime | None = None


class RollbackResponse(BaseModel):
    rolled_back_version_id: int
    active_version_id: int | None = None
    checksum_verified: bool
    message: str
