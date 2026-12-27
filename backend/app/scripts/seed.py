import asyncio
import logging

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models.user import User
from app.db.session import async_engine, async_session_factory
from app.repositories.user import UserRepository

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

DEFAULT_ROLES: list[tuple[str, str, str]] = [
    (
        "dispatcher",
        "Диспетчер",
        "Просмотр карты, ограничений и ресурсов, создание инцидентов и запуск расчётов.",
    ),
    (
        "analyst",
        "Аналитик",
        "Загрузка и откат данных, настройка весов критериев и нормативов, запуск расчётов.",
    ),
    (
        "manager",
        "Руководитель",
        "Сравнение и утверждение сценариев, просмотр дашборда и журнала аудита.",
    ),
    (
        "admin",
        "Администратор",
        "Управление пользователями и ролями, администрирование системы и просмотр аудита.",
    ),
]


async def seed() -> None:
    settings = get_settings()

    async with async_session_factory() as session, session.begin():
        repo = UserRepository(session)

        for code, name, description in DEFAULT_ROLES:
            await repo.upsert_role(code=code, name=name, description=description)

        await session.flush()

        existing_admin = await repo.get_by_username(settings.seed_admin_username)
        if existing_admin is None:
            admin = User(
                username=settings.seed_admin_username,
                full_name=settings.seed_admin_full_name,
                email=settings.seed_admin_email,
                password_hash=hash_password(settings.seed_admin_password),
                role_code="admin",
                auth_provider="local",
                is_active=True,
            )
            repo.add_user(admin)
            logger.info(
                "Created initial administrator account: username=%s",
                settings.seed_admin_username,
            )
        else:
            logger.info(
                "Administrator account already exists: username=%s",
                settings.seed_admin_username,
            )

    await async_engine.dispose()
    logger.info("Seed completed successfully (4 roles + initial admin).")


if __name__ == "__main__":
    asyncio.run(seed())
