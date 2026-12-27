from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_current_user
from app.db.models.user import User
from app.schemas.network import (
    CrossingObjectRead,
    NetworkSearchResponse,
    SegmentGeoJSONCollection,
    StationRead,
)

router = APIRouter(prefix="/network", tags=["network"])


@router.get("/stations", response_model=list[StationRead], summary="Список станций полигона")
async def list_stations(
    station_type: str | None = Query(default=None, description="Фильтр по типу станции"),
    bbox: str | None = Query(
        default=None,
        description="Ограничивающий прямоугольник: min_lon,min_lat,max_lon,max_lat",
    ),
    version_id: int | None = Query(default=None, description="Версия набора данных"),
    _current_user: User = Depends(get_current_user),
) -> list[StationRead]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )


@router.get(
    "/segments",
    response_model=SegmentGeoJSONCollection,
    summary="Перегоны полигона в формате GeoJSON",
)
async def list_segments(
    bbox: str | None = Query(
        default=None,
        description="Ограничивающий прямоугольник: min_lon,min_lat,max_lon,max_lat",
    ),
    version_id: int | None = Query(default=None, description="Версия набора данных"),
    _current_user: User = Depends(get_current_user),
) -> SegmentGeoJSONCollection:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )


@router.get(
    "/crossings",
    response_model=list[CrossingObjectRead],
    summary="Искусственные сооружения и зоны опасности (мосты, тоннели, ЛЭП)",
)
async def list_crossings(
    segment_id: int | None = Query(default=None, description="ID перегона"),
    object_type: str | None = Query(default=None, description="Тип объекта"),
    version_id: int | None = Query(default=None, description="Версия набора данных"),
    _current_user: User = Depends(get_current_user),
) -> list[CrossingObjectRead]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )


@router.get(
    "/search",
    response_model=NetworkSearchResponse,
    summary="Поиск по названию/коду станции и километру пути (ИН-2)",
)
async def search_network(
    q: str | None = Query(default=None, description="Название или код станции/перегона"),
    km: Decimal | None = Query(default=None, ge=0, description="Километр пути"),
    limit: int = Query(default=20, ge=1, le=100),
    _current_user: User = Depends(get_current_user),
) -> NetworkSearchResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )
