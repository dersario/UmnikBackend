from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import httpx
import pytest

from app.api.deps import get_db
from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.db.models.user import Role, User
from app.main import app


def _make_fake_user(
    user_id: int = 1,
    username: str = "admin",
    password: str = "admin123",
    role_code: str = "admin",
    is_active: bool = True,
) -> User:
    role = Role(code=role_code, name="Администратор", description="Admin role")
    return User(
        id=user_id,
        username=username,
        full_name="Системный администратор",
        email="admin@sppr-vp.local",
        password_hash=hash_password(password),
        role_code=role_code,
        role=role,
        auth_provider="local",
        is_active=is_active,
        failed_login_attempts=0,
        locked_until=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


def test_argon2_hash_and_verify() -> None:
    hashed = hash_password("secret-pass")
    assert hashed.startswith("$argon2")
    assert verify_password("secret-pass", hashed) is True
    assert verify_password("wrong-pass", hashed) is False


def test_jwt_create_and_decode() -> None:
    token, expires_in = create_access_token(subject=42, role="analyst")
    assert expires_in > 0
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "analyst"
    assert payload["type"] == "access"


def test_jwt_expired_and_malformed_raise_unauthorized() -> None:
    expired_token, _ = create_access_token(
        subject=1,
        role="admin",
        expires_delta=timedelta(seconds=-10),
    )
    with pytest.raises(UnauthorizedError):
        decode_access_token(expired_token)

    with pytest.raises(UnauthorizedError):
        decode_access_token("not.a.valid.jwt")


@pytest.mark.asyncio
async def test_health_endpoint() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_login_and_me_flow(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_user = _make_fake_user()

    async def fake_get_by_username(self, username: str) -> User | None:
        return fake_user if username == fake_user.username else None

    async def fake_get_by_id(self, user_id: int) -> User | None:
        return fake_user if user_id == fake_user.id else None

    monkeypatch.setattr(
        "app.repositories.user.UserRepository.get_by_username",
        fake_get_by_username,
    )
    monkeypatch.setattr("app.repositories.user.UserRepository.get_by_id", fake_get_by_id)

    async def override_get_db():
        yield AsyncMock()

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Valid login
            resp_ok = await client.post(
                "/api/v1/auth/login",
                json={"username": "admin", "password": "admin123"},
            )
            assert resp_ok.status_code == 200
            token_data = resp_ok.json()
            assert token_data["token_type"] == "bearer"
            assert token_data["access_token"]

            # 2. /me with valid token
            resp_me = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {token_data['access_token']}"},
            )
            assert resp_me.status_code == 200
            me_data = resp_me.json()
            assert me_data["username"] == "admin"
            assert me_data["role_code"] == "admin"

            # 3. Unified 401 on wrong password & unknown username (ДС-1)
            resp_bad_pass = await client.post(
                "/api/v1/auth/login",
                json={"username": "admin", "password": "wrong"},
            )
            resp_bad_user = await client.post(
                "/api/v1/auth/login",
                json={"username": "ghost", "password": "wrong"},
            )
            assert resp_bad_pass.status_code == 401
            assert resp_bad_user.status_code == 401
            assert resp_bad_pass.json() == resp_bad_user.json()

            # 4. Unified 401 on invalid token & missing token
            resp_bad_token = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": "Bearer invalid.token.value"},
            )
            resp_no_token = await client.get("/api/v1/auth/me")
            assert resp_bad_token.status_code == 401
            assert resp_no_token.status_code == 401
            assert resp_bad_token.json() == resp_no_token.json()
    finally:
        app.dependency_overrides.clear()
