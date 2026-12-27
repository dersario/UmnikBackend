from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    decode_access_token,
    verify_dummy_password,
    verify_password,
)
from app.db.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import TokenResponse


class LocalAuthProvider:
    """Local Argon2-backed authentication provider (ДС-1, ДС-5)."""

    def __init__(self, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    async def authenticate(self, username: str, password: str) -> User | None:
        user = await self._user_repo.get_by_username(username)
        if user is None:
            verify_dummy_password(password)
            return None

        if not verify_password(password, user.password_hash):
            return None

        if not user.is_active:
            return None

        if user.locked_until is not None and user.locked_until > datetime.now(UTC):
            return None

        return user


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self._user_repo = UserRepository(session)
        self._provider = LocalAuthProvider(self._user_repo)

    async def login(self, username: str, password: str) -> TokenResponse:
        user = await self._provider.authenticate(username=username, password=password)
        if user is None:
            raise UnauthorizedError()

        access_token, expires_in = create_access_token(
            subject=user.id,
            role=user.role_code,
        )
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=expires_in,
        )

    async def get_user_from_token(self, token: str) -> User:
        payload = decode_access_token(token)
        sub = payload.get("sub")
        try:
            user_id = int(sub)
        except (TypeError, ValueError) as exc:
            raise UnauthorizedError() from exc

        user = await self._user_repo.get_by_id(user_id)
        if user is None or not user.is_active:
            raise UnauthorizedError()

        if user.locked_until is not None and user.locked_until > datetime.now(UTC):
            raise UnauthorizedError()

        return user
