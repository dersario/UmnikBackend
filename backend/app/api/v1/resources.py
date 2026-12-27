from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_current_user
from app.db.models.user import User
from app.schemas.resources import (
    RecoveryTrainRead,
    RecoveryTrainStatus,
    RecoveryTrainStatusUpdate,
)

router = APIRouter(prefix="/resources", tags=["resources"])


@router.get(
    "/trains",
    response_model=list[RecoveryTrainRead],
    summary="Список восстановительных поездов и их статусов готовности",
)
async def list_recovery_trains(
    train_status: RecoveryTrainStatus | None = Query(default=None, alias="status"),
    version_id: int | None = Query(default=None),
    _current_user: User = Depends(get_current_user),
) -> list[RecoveryTrainRead]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )


@router.patch(
    "/trains/{train_id}/status",
    response_model=RecoveryTrainRead,
    summary="Обновление статуса готовности восстановительного поезда",
)
async def update_recovery_train_status(
    train_id: int,
    payload: RecoveryTrainStatusUpdate,
    _current_user: User = Depends(get_current_user),
) -> RecoveryTrainRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 1.4",
    )
