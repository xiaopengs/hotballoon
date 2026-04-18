from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from database.db import get_db
from services.route_service import RouteService
from schemas.route import (
    NearbyRoutesResponse,
    NearbyRoutesData,
    RouteSearchResponse,
    RouteSearchData,
    RouteInfoResponse,
    HealthResponse,
)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)):
    """Health check endpoint."""
    service = RouteService(db)
    count = await service.get_route_count()
    return {"code": 0, "data": {"status": "ok", "routes_count": count}}


@router.get("/routes/nearby", response_model=NearbyRoutesResponse)
async def search_nearby_routes(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    radius: int = Query(3000, description="Search radius in meters"),
    type: Optional[str] = Query(None, description="Route type: cycling/hiking"),
    limit: int = Query(20, description="Max results"),
    db: AsyncSession = Depends(get_db),
):
    """Search routes near a given GPS coordinate."""
    service = RouteService(db)
    routes = await service.search_nearby(lat, lng, radius, type, limit)
    return NearbyRoutesResponse(
        code=0,
        data=NearbyRoutesData(total=len(routes), routes=routes),
    )


@router.get("/routes/search", response_model=RouteSearchResponse)
async def search_routes_by_keyword(
    keyword: str = Query(..., description="Search keyword", min_length=1),
    type: Optional[str] = Query(None, description="Route type filter"),
    limit: int = Query(20, description="Max results"),
    offset: int = Query(0, description="Offset for pagination"),
    db: AsyncSession = Depends(get_db),
):
    """Search routes by keyword (name, tags, location)."""
    service = RouteService(db)
    routes, total = await service.search_by_keyword(keyword, type, limit, offset)
    return RouteSearchResponse(
        code=0,
        data=RouteSearchData(total=total, routes=routes),
    )


@router.get("/routes/types")
async def get_route_types(
    db: AsyncSession = Depends(get_db),
):
    """Get route type statistics."""
    service = RouteService(db)
    stats = await service.get_type_stats()
    return {"code": 0, "data": stats}


@router.get("/routes/{route_id}/info", response_model=RouteInfoResponse)
async def get_route_info(
    route_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get full route information including coordinates (no GPX data)."""
    service = RouteService(db)
    route = await service.get_route_info(route_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    return RouteInfoResponse(code=0, data=route)
