from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import GeoJSONFeature, GeoJSONFeatureCollection, GeoJSONGeometry

StationType = Literal["junction", "intermediate", "freight", "passenger", "depot"]
CrossingObjectType = Literal["bridge", "tunnel", "overpass", "power_line", "pipeline"]


class StationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    station_type: StationType | str
    km: Decimal | None = None
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    dataset_version_id: int


class SegmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str | None = None
    name: str | None = None
    from_station_id: int
    to_station_id: int
    length_km: Decimal
    tracks_count: int
    is_electrified: bool
    max_speed_kmh: int
    start_km: Decimal
    end_km: Decimal
    dataset_version_id: int


class SegmentGeoJSONProperties(SegmentRead):
    pass


SegmentGeoJSONFeature = GeoJSONFeature[SegmentGeoJSONProperties]
SegmentGeoJSONCollection = GeoJSONFeatureCollection[SegmentGeoJSONProperties]


class CrossingObjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str | None = None
    name: str | None = None
    segment_id: int
    object_type: CrossingObjectType | str
    km: Decimal
    max_weight_t: Decimal | None = None
    clearance_class: str | None = None
    hazard_radius_m: int | None = None
    risk_weight: Decimal
    geometry: GeoJSONGeometry | None = None
    dataset_version_id: int


class NetworkSearchResponse(BaseModel):
    stations: list[StationRead] = Field(default_factory=list)
    segments: list[SegmentRead] = Field(default_factory=list)
