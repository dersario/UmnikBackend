from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

IncidentSeverity = Literal["low", "medium", "high"]
IncidentStatus = Literal["new", "calculating", "calculated", "approved", "closed"]


class IncidentBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    incident_type: str = Field(..., min_length=1, max_length=64)
    severity: IncidentSeverity = "medium"
    segment_id: int | None = None
    station_id: int | None = None
    km: Decimal | None = Field(default=None, ge=0)
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    occurred_at: datetime
    params: dict[str, Any] = Field(default_factory=dict)


class IncidentCreate(IncidentBase):
    @model_validator(mode="after")
    def validate_location_binding(self) -> "IncidentCreate":
        if self.segment_id is None and self.station_id is None:
            raise ValueError("Необходимо указать либо segment_id, либо station_id")
        return self


class IncidentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    incident_type: str | None = Field(default=None, min_length=1, max_length=64)
    severity: IncidentSeverity | None = None
    km: Decimal | None = Field(default=None, ge=0)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    occurred_at: datetime | None = None
    params: dict[str, Any] | None = None
    status: IncidentStatus | None = None


class IncidentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    incident_type: str
    severity: IncidentSeverity | str
    segment_id: int | None = None
    station_id: int | None = None
    km: Decimal | None = None
    lat: float
    lon: float
    occurred_at: datetime
    params: dict[str, Any] = Field(default_factory=dict)
    status: IncidentStatus
    created_by: int
    created_at: datetime
    updated_at: datetime


class IncidentListResponse(BaseModel):
    items: list[IncidentRead] = Field(default_factory=list)
    total: int = Field(..., ge=0)
    limit: int = Field(..., ge=1)
    offset: int = Field(..., ge=0)
