from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.incidents import Calculation, Decision, Scenario


class CalculationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(
        self,
        calculation_id: int,
        with_scenarios: bool = False,
    ) -> Calculation | None:
        stmt = select(Calculation).where(Calculation.id == calculation_id)
        if with_scenarios:
            stmt = stmt.options(selectinload(Calculation.scenarios))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_incident(self, incident_id: int) -> list[Calculation]:
        stmt = (
            select(Calculation)
            .where(Calculation.incident_id == incident_id)
            .order_by(Calculation.created_at.desc(), Calculation.id.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    def add_calculation(self, calculation: Calculation) -> Calculation:
        self._session.add(calculation)
        return calculation

    async def list_scenarios(self, calculation_id: int) -> list[Scenario]:
        stmt = (
            select(Scenario)
            .where(Scenario.calculation_id == calculation_id)
            .order_by(Scenario.rank.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_scenarios_by_ids(self, scenario_ids: list[int]) -> list[Scenario]:
        stmt = (
            select(Scenario)
            .where(Scenario.id.in_(scenario_ids))
            .order_by(Scenario.rank.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    def add_scenarios(self, scenarios: list[Scenario]) -> None:
        self._session.add_all(scenarios)

    def add_decision(self, decision: Decision) -> Decision:
        self._session.add(decision)
        return decision

    async def list_decisions_by_incident(self, incident_id: int) -> list[Decision]:
        stmt = (
            select(Decision)
            .where(Decision.incident_id == incident_id)
            .order_by(Decision.approved_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
