from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_current_user
from app.db.models.user import User
from app.schemas.scenarios import DecisionCreate, DecisionRead, ScenarioCompareResponse

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.get(
    "/compare",
    response_model=ScenarioCompareResponse,
    summary="Сравнение 2–3 сценариев с подсчётом дельт по К1–К5 (АН-7)",
)
async def compare_scenarios(
    ids: list[int] = Query(..., min_length=2, max_length=3, description="ID 2–3 сценариев"),
    _current_user: User = Depends(get_current_user),
) -> ScenarioCompareResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.2",
    )


@router.post(
    "/{scenario_id}/approve",
    response_model=DecisionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Утверждение сценария руководителем (АН-9)",
)
async def approve_scenario(
    scenario_id: int,
    payload: DecisionCreate | None = None,
    _current_user: User = Depends(get_current_user),
) -> DecisionRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.2",
    )
