from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

RecoveryTrainStatus = Literal["ready", "busy", "maintenance"]


class RecoveryTrainRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str | None = None
    base_station_id: int
    train_class: str
    crane_capacity_t: Decimal
    train_weight_t: Decimal
    clearance_class: str
    equipment: list[Any] = Field(default_factory=list)
    design_speed_kmh: int
    ready_time_min: int
    status: RecoveryTrainStatus
    dataset_version_id: int


class RecoveryTrainStatusUpdate(BaseModel):
    status: RecoveryTrainStatus
    comment: str | None = Field(default=None, max_length=500)
