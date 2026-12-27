from typing import Any

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.service import DatasetVersion


def version_filter(model: Any, version_id: int | None) -> list[ColumnElement[bool]]:
    """Build SQLAlchemy WHERE predicates for dataset snapshot consistency (ЗД-6, АН-10).

    If version_id is None, selects currently active (non-superseded) rows.
    If version_id is provided, selects the exact state at that dataset_version_id.
    """
    if version_id is None:
        return [model.superseded_by_version_id.is_(None)]
    return [
        model.dataset_version_id <= version_id,
        or_(
            model.superseded_by_version_id.is_(None),
            model.superseded_by_version_id > version_id,
        ),
    ]


async def get_latest_active_version_id(session: AsyncSession) -> int | None:
    stmt = (
        select(DatasetVersion.id)
        .where(DatasetVersion.status == "active")
        .order_by(DatasetVersion.id.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
