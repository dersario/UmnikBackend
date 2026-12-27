from typing import Any, Literal

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    detail: str


class MessageResponse(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: Literal["ok"]


class ReadinessResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    checks: dict[str, Literal["ok", "error"]]


class PaginatedResponse[T](BaseModel):
    items: list[T]
    total: int = Field(..., ge=0)
    limit: int = Field(..., ge=1)
    offset: int = Field(..., ge=0)


class GeoJSONPoint(BaseModel):
    type: Literal["Point"] = "Point"
    coordinates: tuple[float, float] = Field(..., description="[lon, lat] WGS-84")


class GeoJSONLineString(BaseModel):
    type: Literal["LineString"] = "LineString"
    coordinates: list[tuple[float, float]] = Field(..., min_length=2)


class GeoJSONPolygon(BaseModel):
    type: Literal["Polygon"] = "Polygon"
    coordinates: list[list[tuple[float, float]]]


GeoJSONGeometry = GeoJSONPoint | GeoJSONLineString | GeoJSONPolygon


class GeoJSONFeature[T](BaseModel):
    type: Literal["Feature"] = "Feature"
    id: int | str | None = None
    geometry: GeoJSONGeometry
    properties: T


class GeoJSONFeatureCollection[T](BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[GeoJSONFeature[T]] = Field(default_factory=list)


class GeoJSONRawFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: int | str | None = None
    geometry: dict[str, Any]
    properties: dict[str, Any] = Field(default_factory=dict)
