from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class RouteBase(BaseModel):
    name: str
    type: Optional[str] = None
    difficulty: Optional[str] = None
    distance_km: Optional[float] = None
    elevation_gain_m: Optional[int] = None
    duration_min: Optional[int] = None
    tags: Optional[str] = None
    source: Optional[str] = None


class RouteCreate(RouteBase):
    pass


class RouteResponse(RouteBase):
    id: int
    dist_km: Optional[float] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class NearbyRouteResponse(BaseModel):
    id: int
    name: str
    type: Optional[str] = None
    difficulty: Optional[str] = None
    distance_km: Optional[float] = None
    elevation_gain_m: Optional[int] = None
    duration_min: Optional[int] = None
    dist_km: float
    tags: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None

    class Config:
        from_attributes = True


class NearbyRoutesData(BaseModel):
    total: int
    routes: List[NearbyRouteResponse]


class NearbyRoutesResponse(BaseModel):
    code: int = 0
    data: NearbyRoutesData


class RouteSearchItem(BaseModel):
    id: int
    name: str
    type: Optional[str] = None
    difficulty: Optional[str] = None
    distance_km: Optional[float] = None
    elevation_gain_m: Optional[int] = None
    duration_min: Optional[int] = None
    dist_km: Optional[float] = None
    tags: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None

    class Config:
        from_attributes = True


class RouteSearchData(BaseModel):
    total: int
    routes: List[RouteSearchItem]


class RouteSearchResponse(BaseModel):
    code: int = 0
    data: RouteSearchData


class RouteInfoData(BaseModel):
    id: int
    name: str
    type: Optional[str] = None
    difficulty: Optional[str] = None
    distance_km: Optional[float] = None
    elevation_gain_m: Optional[int] = None
    duration_min: Optional[int] = None
    tags: Optional[str] = None
    source: Optional[str] = None
    created_at: Optional[datetime] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    bounds: Optional[str] = None  # WKT polygon string


class RouteInfoResponse(BaseModel):
    code: int = 0
    data: RouteInfoData


class HealthResponse(BaseModel):
    code: int = 0
    data: dict


class ErrorResponse(BaseModel):
    code: int = 1
    message: str
