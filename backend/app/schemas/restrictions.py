from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

RestrictionType = Literal[
    "speed_limit",
    "window",
    "planned_repair",
    "unplanned_closure",
    "emergency_event",
]
TrainCategory = Literal["passenger", "freight", "suburban", "special"]


class RestrictionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: str | None = None
    restriction_type: RestrictionType
    segment_id: int | None = None
    station_id: int | None = None
    start_km: Decimal | None = None
    end_km: Decimal | None = None
    valid_from: datetime
    valid_to: datetime | None = None
    speed_limit_kmh: int | None = None
    available_tracks: int | None = None
    is_full_block: bool
    blocked_train_id: int | None = None
    risk_weight: Decimal
    source: str
    params: dict[str, Any] = Field(default_factory=dict)
    dataset_version_id: int


class RestrictionListResponse(BaseModel):
    items: list[RestrictionRead] = Field(default_factory=list)
    total: int = Field(..., ge=0)


class TrainScheduleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    segment_id: int
    train_number: str
    train_category: TrainCategory | str
    direction: Literal[1, -1]
    track_number: int
    enter_at: datetime
    exit_at: datetime
    priority_weight: Decimal
    dataset_version_id: int
