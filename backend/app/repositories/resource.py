from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.resources import RecoveryTrain, WorkNorm
from app.repositories.versioning import version_filter


class ResourceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_recovery_trains(
        self,
        version_id: int | None = None,
        status: str | None = None,
    ) -> list[RecoveryTrain]:
        stmt = select(RecoveryTrain).where(*version_filter(RecoveryTrain, version_id))
        if status is not None:
            stmt = stmt.where(RecoveryTrain.status == status)
        stmt = stmt.order_by(RecoveryTrain.code)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_recovery_train(self, train_id: int) -> RecoveryTrain | None:
        stmt = select(RecoveryTrain).where(RecoveryTrain.id == train_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_train_status(
        self,
        train_id: int,
        status: str,
    ) -> RecoveryTrain | None:
        train = await self.get_recovery_train(train_id)
        if train is None:
            return None
        train.status = status
        await self._session.flush()
        return train

    async def list_work_norms(
        self,
        version: int | None = None,
        only_active: bool = True,
    ) -> list[WorkNorm]:
        stmt = select(WorkNorm)
        if version is not None:
            stmt = stmt.where(WorkNorm.version == version)
        elif only_active:
            stmt = stmt.where(WorkNorm.is_active.is_(True))
        stmt = stmt.order_by(WorkNorm.version.desc(), WorkNorm.incident_type, WorkNorm.severity)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    def add_work_norm(self, norm: WorkNorm) -> WorkNorm:
        self._session.add(norm)
        return norm
