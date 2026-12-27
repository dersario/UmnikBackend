from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_current_user
from app.db.models.user import User
from app.schemas.settings import (
    WeightProfileCreate,
    WeightProfileRead,
    WorkNormCreate,
    WorkNormRead,
)

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get(
    "/weight-profiles",
    response_model=list[WeightProfileRead],
    summary="Список версий профилей весов критериев К1–К5 (АН-5, ИН-9)",
)
async def list_weight_profiles(
    _current_user: User = Depends(get_current_user),
) -> list[WeightProfileRead]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.2",
    )


@router.post(
    "/weight-profiles",
    response_model=WeightProfileRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создание новой версии профиля весов (Σ wᵢ = 1)",
)
async def create_weight_profile(
    payload: WeightProfileCreate,
    _current_user: User = Depends(get_current_user),
) -> WeightProfileRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.2",
    )


@router.get(
    "/work-norms",
    response_model=list[WorkNormRead],
    summary="Список нормативов времени восстановительных работ (АН-5, ИН-9)",
)
async def list_work_norms(
    version: int | None = Query(default=None),
    only_active: bool = Query(default=True),
    _current_user: User = Depends(get_current_user),
) -> list[WorkNormRead]:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.2",
    )


@router.post(
    "/work-norms",
    response_model=WorkNormRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создание новой версии норматива времени работ",
)
async def create_work_norm(
    payload: WorkNormCreate,
    _current_user: User = Depends(get_current_user),
) -> WorkNormRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.2",
    )
