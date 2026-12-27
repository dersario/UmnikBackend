from decimal import Decimal

from geoalchemy2.functions import ST_Intersects, ST_MakeEnvelope
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.network import CrossingObject, Segment, Station
from app.repositories.versioning import version_filter


class NetworkRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_stations(
        self,
        version_id: int | None = None,
        station_type: str | None = None,
        bbox: tuple[float, float, float, float] | None = None,
    ) -> list[Station]:
        stmt = select(Station).where(*version_filter(Station, version_id))
        if station_type is not None:
            stmt = stmt.where(Station.station_type == station_type)
        if bbox is not None:
            min_lon, min_lat, max_lon, max_lat = bbox
            envelope = ST_MakeEnvelope(min_lon, min_lat, max_lon, max_lat, 4326)
            stmt = stmt.where(ST_Intersects(Station.geom, envelope))
        stmt = stmt.order_by(Station.code)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_station(self, station_id: int) -> Station | None:
        stmt = select(Station).where(Station.id == station_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_segments(
        self,
        version_id: int | None = None,
        bbox: tuple[float, float, float, float] | None = None,
    ) -> list[Segment]:
        stmt = select(Segment).where(*version_filter(Segment, version_id))
        if bbox is not None:
            min_lon, min_lat, max_lon, max_lat = bbox
            envelope = ST_MakeEnvelope(min_lon, min_lat, max_lon, max_lat, 4326)
            stmt = stmt.where(ST_Intersects(Segment.geom, envelope))
        stmt = stmt.order_by(Segment.id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_segment(self, segment_id: int) -> Segment | None:
        stmt = select(Segment).where(Segment.id == segment_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_crossing_objects(
        self,
        version_id: int | None = None,
        segment_ids: list[int] | None = None,
        object_type: str | None = None,
    ) -> list[CrossingObject]:
        stmt = select(CrossingObject).where(*version_filter(CrossingObject, version_id))
        if segment_ids:
            stmt = stmt.where(CrossingObject.segment_id.in_(segment_ids))
        if object_type is not None:
            stmt = stmt.where(CrossingObject.object_type == object_type)
        stmt = stmt.order_by(CrossingObject.segment_id, CrossingObject.km)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def search_stations_and_segments(
        self,
        query: str | None = None,
        km: Decimal | None = None,
        version_id: int | None = None,
        limit: int = 20,
    ) -> tuple[list[Station], list[Segment]]:
        station_stmt = select(Station).where(*version_filter(Station, version_id))
        segment_stmt = select(Segment).where(*version_filter(Segment, version_id))

        if query:
            pattern = f"%{query}%"
            station_stmt = station_stmt.where(
                or_(Station.name.ilike(pattern), Station.code.ilike(pattern))
            )
            segment_stmt = segment_stmt.where(
                or_(Segment.name.ilike(pattern), Segment.code.ilike(pattern))
            )

        if km is not None:
            segment_stmt = segment_stmt.where(Segment.start_km <= km, Segment.end_km >= km)

        stations_res = await self._session.execute(station_stmt.limit(limit))
        segments_res = await self._session.execute(segment_stmt.limit(limit))
        return list(stations_res.scalars().all()), list(segments_res.scalars().all())
