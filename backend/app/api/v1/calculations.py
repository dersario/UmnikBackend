from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.db.models.user import User
from app.schemas.calculations import (
    CalculationAcceptedResponse,
    CalculationCreate,
    CalculationRead,
)
from app.schemas.scenarios import ScenarioRead

router = APIRouter(tags=["calculations"])


@router.post(
    "/incidents/{incident_id}/calculations",
    response_model=CalculationAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Запуск расчёта сценариев ВП для инцидента (АН-8)",
)
async def start_calculation(
    incident_id: int,
    payload: CalculationCreate | None = None,
    _current_user: User = Depends(get_current_user),
) -> CalculationAcceptedResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.5 / 2.1",
    )


@router.get(
    "/calculations/{calculation_id}",
    response_model=CalculationRead,
    summary="Статус и параметры расчёта",
)
async def get_calculation(
    calculation_id: int,
    _current_user: User = Depends(get_current_user),
) -> CalculationRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.5 / 2.1",
    )


@router.post(
    "/calculations/{calculation_id}/cancel",
    response_model=CalculationRead,
    summary="Отмена выполняющегося расчёта (АН-8)",
)
async def cancel_calculation(
    calculation_id: int,
    _current_user: User = Depends(get_current_user),
) -> CalculationRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.1",
    )


@router.post(
    "/calculations/{calculation_id}/replay",
    response_model=CalculationAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Воспроизводимый повтор расчёта с зафиксированными версиями (АН-10)",
)
async def replay_calculation(
    calculation_id: int,
    _current_user: User = Depends(get_current_user),
) -> CalculationAcceptedResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.2",
    )


@router.get(
    "/calculations/{calculation_id}/scenarios",
    response_model=list[ScenarioRead],
    summary="Список сформированных сценариев расчёта (топ 10–15, АН-6)",
)
async def list_calculation_scenarios(
    calculation_id: int,
    _current_user: User = Depends(get_current_user),
) -> list[ScenarioRead]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.5",
    )
