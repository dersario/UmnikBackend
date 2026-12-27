from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.incidents import IncidentSeverity


class WeightProfileCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    w1_arrival: Decimal = Field(..., ge=0, le=1)
    w2_recovery: Decimal = Field(..., ge=0, le=1)
    w3_delay: Decimal = Field(..., ge=0, le=1)
    w4_risk: Decimal = Field(..., ge=0, le=1)
    w5_reserve: Decimal = Field(..., ge=0, le=1)
    activate: bool = True

    @model_validator(mode="after")
    def validate_weights_sum(self) -> "WeightProfileCreate":
        total = (
            self.w1_arrival
            + self.w2_recovery
            + self.w3_delay
            + self.w4_risk
            + self.w5_reserve
        )
        if abs(total - Decimal("1.0")) >= Decimal("0.0001"):
            raise ValueError(f"Сумма весов критериев К1–К5 должна быть равна 1.0 (сейчас: {total})")
        return self


class WeightProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    version: int
    w1_arrival: Decimal
    w2_recovery: Decimal
    w3_delay: Decimal
    w4_risk: Decimal
    w5_reserve: Decimal
    is_active: bool
    created_by: int | None = None
    created_at: datetime


class WorkNormCreate(BaseModel):
    incident_type: str = Field(..., min_length=1, max_length=64)
    severity: IncidentSeverity = "medium"
    required_crane_capacity_t: Decimal = Field(default=Decimal("0"), ge=0)
    required_equipment: list[Any] = Field(default_factory=list)
    base_duration_min: int = Field(..., gt=0)
    two_trains_factor: Decimal = Field(default=Decimal("0.65"), gt=0, le=1)
    is_active: bool = True


class WorkNormRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    version: int
    incident_type: str
    severity: IncidentSeverity | str
    required_crane_capacity_t: Decimal
    required_equipment: list[Any] = Field(default_factory=list)
    base_duration_min: int
    two_trains_factor: Decimal
    is_active: bool
    created_by: int | None = None
    created_at: datetime
