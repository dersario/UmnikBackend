from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import Role, User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_username(self, username: str) -> User | None:
        stmt = select(User).where(User.username == username)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: int) -> User | None:
        stmt = select(User).where(User.id == user_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_role(self, code: str) -> Role | None:
        stmt = select(Role).where(Role.code == code)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def upsert_role(self, code: str, name: str, description: str | None = None) -> Role:
        role = await self.get_role(code)
        if role is None:
            role = Role(code=code, name=name, description=description)
            self._session.add(role)
        else:
            role.name = name
            role.description = description
        return role

    def add_user(self, user: User) -> User:
        self._session.add(user)
        return user
