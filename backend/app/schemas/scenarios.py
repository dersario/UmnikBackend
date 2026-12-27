from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ScenarioScheme = Literal["single", "double"]


class CriteriaScores(BaseModel):
    k1_arrival_min: Decimal = Field(..., description="К1: время прибытия первого ВП, мин")
    k2_recovery_min: Decimal = Field(..., description="К2: время восстановления движения, мин")
    k3_delay_train_hours: Decimal = Field(..., description="К3: влияние на график, поездо-часы")
    k4_risk_score: Decimal = Field(..., description="К4: балл риска")
    k5_reserve_weakening: Decimal = Field(
        ...,
        ge=0,
        le=1,
        description="К5: доля полигона с ослабленным резервом (0..1)",
    )


class CriteriaContribution(BaseModel):
    normalized: float = Field(..., ge=0.0, le=1.0)
    weight: float = Field(..., ge=0.0, le=1.0)
    contribution: float = Field(..., ge=0.0, le=1.0)


class AppliedRestrictionItem(BaseModel):
    id: int | None = None
    external_id: str | None = None
    restriction_type: str
    segment_id: int | None = None
    wait_min: float = 0.0
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    description: str | None = None


class RouteStep(BaseModel):
    segment_id: int
    from_station_id: int
    to_station_id: int
    enter_at: datetime
    exit_at: datetime
    wait_min: float = 0.0
    effective_speed_kmh: float


class RouteData(BaseModel):
    steps: list[RouteStep] = Field(default_factory=list)
    geojson: dict[str, Any] = Field(default_factory=dict)


class ScenarioRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    calculation_id: int
    rank: int = Field(..., ge=1)
    total_score: Decimal
    scheme: ScenarioScheme
    train_ids: list[int]
    departure_at: datetime
    arrival_at: datetime
    recovery_at: datetime
    k1_arrival_min: Decimal
    k2_recovery_min: Decimal
    k3_delay_train_hours: Decimal
    k4_risk_score: Decimal
    k5_reserve_weakening: Decimal
    criteria_contributions: dict[str, CriteriaContribution | Any] = Field(default_factory=dict)
    route_data: RouteData | dict[str, Any] = Field(default_factory=dict)
    applied_restrictions: list[AppliedRestrictionItem | dict[str, Any]] = Field(
        default_factory=list
    )
    justification_text: str


class ScenarioDelta(BaseModel):
    scenario_id: int
    delta_total_score: Decimal
    delta_k1_arrival_min: Decimal
    delta_k2_recovery_min: Decimal
    delta_k3_delay_train_hours: Decimal
    delta_k4_risk_score: Decimal
    delta_k5_reserve_weakening: Decimal


class ScenarioCompareResponse(BaseModel):
    base_scenario_id: int
    scenarios: list[ScenarioRead] = Field(..., min_length=2, max_length=3)
    deltas: list[ScenarioDelta] = Field(default_factory=list)


class DecisionCreate(BaseModel):
    comment: str | None = Field(default=None, max_length=2000)


class DecisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    calculation_id: int
    scenario_id: int
    approved_by: int
    approved_at: datetime
    comment: str | None = None
