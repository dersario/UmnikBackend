from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.db.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    TokenPairResponse,
    TokenResponse,
    UserRead,
)
from app.schemas.common import ErrorResponse, MessageResponse
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={401: {"model": ErrorResponse}},
    summary="Аутентификация по логину и паролю",
)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    service = AuthService(db)
    return await service.login(username=payload.username, password=payload.password)


@router.post(
    "/refresh",
    response_model=TokenPairResponse,
    responses={401: {"model": ErrorResponse}},
    summary="Обновление Access/Refresh токенов (Шаг 2.4)",
)
async def refresh_token(payload: RefreshRequest) -> TokenPairResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Обновление refresh-токена будет реализовано на Шаге 2.4",
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    responses={401: {"model": ErrorResponse}},
    summary="Выход из системы и отзыв сессии (Шаг 2.4)",
)
async def logout(
    payload: LogoutRequest | None = None,
    _current_user: User = Depends(get_current_user),
) -> MessageResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Отзыв refresh-токена при выходе будет реализован на Шаге 2.4",
    )


@router.get(
    "/me",
    response_model=UserRead,
    responses={401: {"model": ErrorResponse}},
    summary="Профиль текущего авторизованного пользователя",
)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> UserRead:
    return UserRead.model_validate(current_user)
