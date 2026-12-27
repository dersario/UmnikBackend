from datetime import datetime

from pydantic import BaseModel, Field


class RestrictionsByTypeItem(BaseModel):
    restriction_type: str
    count: int = Field(..., ge=0)


class TrainReadinessSummary(BaseModel):
    total: int = Field(..., ge=0)
    ready: int = Field(..., ge=0)
    busy: int = Field(..., ge=0)
    maintenance: int = Field(..., ge=0)


class RecentDecisionItem(BaseModel):
    decision_id: int
    incident_id: int
    incident_title: str
    scenario_id: int
    approved_by: int
    approved_by_name: str
    approved_at: datetime
    comment: str | None = None


class DashboardSummaryRead(BaseModel):
    active_incidents_count: int = Field(..., ge=0)
    restrictions_by_type: list[RestrictionsByTypeItem] = Field(default_factory=list)
    train_readiness: TrainReadinessSummary
    avg_calculation_time_ms: float | None = None
    active_dataset_version_id: int | None = None
    recent_decisions: list[RecentDecisionItem] = Field(default_factory=list)
