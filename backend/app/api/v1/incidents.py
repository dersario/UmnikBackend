from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_current_user
from app.db.models.user import User
from app.schemas.calculations import CalculationListResponse
from app.schemas.incidents import (
    IncidentCreate,
    IncidentListResponse,
    IncidentRead,
    IncidentSeverity,
    IncidentStatus,
    IncidentUpdate,
)
from app.schemas.scenarios import DecisionRead

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=IncidentListResponse, summary="Список инцидентов (ИН-5)")
async def list_incidents(
    incident_status: IncidentStatus | None = Query(default=None, alias="status"),
    severity: IncidentSeverity | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _current_user: User = Depends(get_current_user),
) -> IncidentListResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )


@router.post(
    "",
    response_model=IncidentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создание инцидента по координатам или перегону+км (ИН-4)",
)
async def create_incident(
    payload: IncidentCreate,
    _current_user: User = Depends(get_current_user),
) -> IncidentRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )


@router.get("/{incident_id}", response_model=IncidentRead, summary="Карточка инцидента")
async def get_incident(
    incident_id: int,
    _current_user: User = Depends(get_current_user),
) -> IncidentRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )


@router.patch("/{incident_id}", response_model=IncidentRead, summary="Обновление инцидента")
async def update_incident(
    incident_id: int,
    payload: IncidentUpdate,
    _current_user: User = Depends(get_current_user),
) -> IncidentRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )


@router.get(
    "/{incident_id}/calculations",
    response_model=CalculationListResponse,
    summary="История расчётов по инциденту",
)
async def list_incident_calculations(
    incident_id: int,
    _current_user: User = Depends(get_current_user),
) -> CalculationListResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.5",
    )


@router.get(
    "/{incident_id}/decisions",
    response_model=list[DecisionRead],
    summary="История утверждённых решений по инциденту",
)
async def list_incident_decisions(
    incident_id: int,
    _current_user: User = Depends(get_current_user),
) -> list[DecisionRead]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.2",
    )
