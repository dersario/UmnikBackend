from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_current_user
from app.db.models.user import User
from app.schemas.restrictions import RestrictionListResponse, RestrictionRead, RestrictionType

router = APIRouter(prefix="/restrictions", tags=["restrictions"])


@router.get(
    "",
    response_model=RestrictionListResponse,
    summary="Список ограничений с фильтром по времени, видам и bbox (ИН-3)",
)
async def list_restrictions(
    at: datetime | None = Query(default=None, description="Момент времени (ISO-8601 UTC)"),
    from_dt: datetime | None = Query(default=None, description="Начало интервала"),
    to_dt: datetime | None = Query(default=None, description="Конец интервала"),
    types: list[RestrictionType] | None = Query(default=None, description="Виды ограничений"),
    bbox: str | None = Query(default=None, description="min_lon,min_lat,max_lon,max_lat"),
    segment_id: int | None = Query(default=None),
    version_id: int | None = Query(default=None),
    _current_user: User = Depends(get_current_user),
) -> RestrictionListResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )


@router.get(
    "/{restriction_id}",
    response_model=RestrictionRead,
    summary="Карточка ограничения",
)
async def get_restriction(
    restriction_id: int,
    _current_user: User = Depends(get_current_user),
) -> RestrictionRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )
