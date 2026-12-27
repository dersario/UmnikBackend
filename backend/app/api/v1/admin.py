from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_current_user
from app.db.models.user import User
from app.schemas.admin import (
    AdminResetPasswordRequest,
    AdminUserCreate,
    AdminUserListResponse,
    AdminUserRead,
    AdminUserUpdate,
    RoleCode,
)
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/users",
    response_model=AdminUserListResponse,
    summary="Список пользователей системы (ИН-10)",
)
async def list_users(
    role_code: RoleCode | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _current_user: User = Depends(get_current_user),
) -> AdminUserListResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.4",
    )


@router.post(
    "/users",
    response_model=AdminUserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создание пользователя администратором (закрытая регистрация, ДС-6)",
)
async def create_user(
    payload: AdminUserCreate,
    _current_user: User = Depends(get_current_user),
) -> AdminUserRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.4",
    )


@router.patch(
    "/users/{user_id}",
    response_model=AdminUserRead,
    summary="Обновление данных и роли пользователя",
)
async def update_user(
    user_id: int,
    payload: AdminUserUpdate,
    _current_user: User = Depends(get_current_user),
) -> AdminUserRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.4",
    )


@router.post(
    "/users/{user_id}/block",
    response_model=AdminUserRead,
    summary="Блокировка пользователя и отзыв его сессий (ДС-4, ДС-6)",
)
async def block_user(
    user_id: int,
    _current_user: User = Depends(get_current_user),
) -> AdminUserRead:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.4",
    )


@router.post(
    "/users/{user_id}/reset-password",
    response_model=MessageResponse,
    summary="Сброс пароля пользователя администратором",
)
async def reset_user_password(
    user_id: int,
    payload: AdminResetPasswordRequest,
    _current_user: User = Depends(get_current_user),
) -> MessageResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Эндпоинт будет реализован на Шаге 2.4",
    )
