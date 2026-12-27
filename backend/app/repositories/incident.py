from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.incidents import Incident


class IncidentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_incidents(
        self,
        status: str | None = None,
        severity: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Incident], int]:
        base = select(Incident)
        count_stmt = select(func.count(Incident.id))
        if status is not None:
            base = base.where(Incident.status == status)
            count_stmt = count_stmt.where(Incident.status == status)
        if severity is not None:
            base = base.where(Incident.severity == severity)
            count_stmt = count_stmt.where(Incident.severity == severity)

        total = (await self._session.execute(count_stmt)).scalar_one()
        items_stmt = base.order_by(Incident.occurred_at.desc(), Incident.id.desc())
        items_res = await self._session.execute(items_stmt.limit(limit).offset(offset))
        return list(items_res.scalars().all()), int(total)

    async def get_by_id(self, incident_id: int) -> Incident | None:
        stmt = select(Incident).where(Incident.id == incident_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    def add(self, incident: Incident) -> Incident:
        self._session.add(incident)
        return incident
