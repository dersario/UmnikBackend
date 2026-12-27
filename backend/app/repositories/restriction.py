from datetime import datetime, timedelta

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.restrictions import Restriction, TrainSchedule
from app.repositories.versioning import version_filter


class RestrictionRepository:
    """Repository for partitioned restrictions and train_schedules (48h window queries <= 1s)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_restrictions_in_window(
        self,
        window_start: datetime,
        window_end: datetime,
        version_id: int | None = None,
        segment_ids: list[int] | None = None,
        restriction_types: list[str] | None = None,
    ) -> list[Restriction]:
        """Fetch restrictions active during [window_start, window_end].

        Includes open-ended restrictions (valid_to IS NULL) started at or before window_end.
        """
        stmt = select(Restriction).where(
            *version_filter(Restriction, version_id),
            Restriction.valid_from <= window_end,
            or_(Restriction.valid_to.is_(None), Restriction.valid_to >= window_start),
        )
        if segment_ids:
            stmt = stmt.where(Restriction.segment_id.in_(segment_ids))
        if restriction_types:
            stmt = stmt.where(Restriction.restriction_type.in_(restriction_types))

        stmt = stmt.order_by(Restriction.valid_from, Restriction.id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_restrictions_at(
        self,
        at: datetime,
        version_id: int | None = None,
        segment_ids: list[int] | None = None,
        restriction_types: list[str] | None = None,
    ) -> list[Restriction]:
        return await self.list_restrictions_in_window(
            window_start=at,
            window_end=at,
            version_id=version_id,
            segment_ids=segment_ids,
            restriction_types=restriction_types,
        )

    async def get_restriction_by_id(self, restriction_id: int) -> Restriction | None:
        stmt = select(Restriction).where(Restriction.id == restriction_id).limit(1)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_train_schedules_in_window(
        self,
        window_start: datetime,
        window_end: datetime,
        version_id: int | None = None,
        segment_ids: list[int] | None = None,
        lookback_hours: int = 6,
    ) -> list[TrainSchedule]:
        """Fetch train schedule threads intersecting [window_start, window_end].

        Uses an explicit lower bound on the partition key `enter_at` so PostgreSQL
        applies partition pruning and scans at most 1-2 monthly partitions.
        """
        partition_lower = window_start - timedelta(hours=lookback_hours)
        stmt = select(TrainSchedule).where(
            *version_filter(TrainSchedule, version_id),
            and_(
                TrainSchedule.enter_at >= partition_lower,
                TrainSchedule.enter_at <= window_end,
                TrainSchedule.exit_at >= window_start,
            ),
        )
        if segment_ids:
            stmt = stmt.where(TrainSchedule.segment_id.in_(segment_ids))

        stmt = stmt.order_by(TrainSchedule.segment_id, TrainSchedule.enter_at)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
