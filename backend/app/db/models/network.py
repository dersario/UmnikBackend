from decimal import Decimal
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Station(Base):
    __tablename__ = "stations"
    __table_args__ = (
        Index("ix_stations_geom", "geom", postgresql_using="gist"),
        Index("ix_stations_code", "code"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    station_type: Mapped[str] = mapped_column(String(50), nullable=False)
    km: Mapped[Decimal | None] = mapped_column(Numeric(8, 3), nullable=True)
    geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
        nullable=False,
    )
    dataset_version_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=False,
    )
    superseded_by_version_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=True,
    )


class Segment(Base):
    __tablename__ = "segments"
    __table_args__ = (
        CheckConstraint("length_km > 0", name="ck_segments_length_pos"),
        CheckConstraint("tracks_count >= 1", name="ck_segments_tracks_min"),
        CheckConstraint("max_speed_kmh > 0", name="ck_segments_max_speed_pos"),
        CheckConstraint("end_km >= start_km", name="ck_segments_km_order"),
        Index("ix_segments_geom", "geom", postgresql_using="gist"),
        Index("ix_segments_stations", "from_station_id", "to_station_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    from_station_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("stations.id"),
        nullable=False,
    )
    to_station_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("stations.id"),
        nullable=False,
    )
    length_km: Mapped[Decimal] = mapped_column(Numeric(8, 3), nullable=False)
    tracks_count: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    is_electrified: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    max_speed_kmh: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    start_km: Mapped[Decimal] = mapped_column(Numeric(8, 3), nullable=False)
    end_km: Mapped[Decimal] = mapped_column(Numeric(8, 3), nullable=False)
    geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="LINESTRING", srid=4326, spatial_index=False),
        nullable=False,
    )
    dataset_version_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=False,
    )
    superseded_by_version_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=True,
    )

    from_station: Mapped["Station"] = relationship(foreign_keys=[from_station_id])
    to_station: Mapped["Station"] = relationship(foreign_keys=[to_station_id])


class CrossingObject(Base):
    __tablename__ = "crossing_objects"
    __table_args__ = (
        Index("ix_crossings_geom", "geom", postgresql_using="gist"),
        Index("ix_crossings_segment", "segment_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    segment_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("segments.id"),
        nullable=False,
    )
    object_type: Mapped[str] = mapped_column(String(32), nullable=False)
    km: Mapped[Decimal] = mapped_column(Numeric(8, 3), nullable=False)
    max_weight_t: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    clearance_class: Mapped[str | None] = mapped_column(String(32), nullable=True)
    hazard_radius_m: Mapped[int | None] = mapped_column(Integer, nullable=True)
    risk_weight: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, server_default="0")
    geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="GEOMETRY", srid=4326, spatial_index=False),
        nullable=False,
    )
    dataset_version_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=False,
    )
    superseded_by_version_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("dataset_versions.id"),
        nullable=True,
    )
