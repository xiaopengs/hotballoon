from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import List, Optional, Tuple
from models.route import Route
from schemas.route import RouteCreate, NearbyRouteResponse, RouteSearchItem, RouteInfoData
from datetime import datetime


# Simple thread-safe LRU cache using dict + ordering
class LRUCache:
    """Minimal LRU cache for search results."""

    def __init__(self, maxsize: int = 128):
        self.maxsize = maxsize
        self._cache: dict = {}
        self._order: list = []

    def get(self, key: str) -> Optional[any]:
        if key in self._cache:
            # Move to end (most recently used)
            self._order.remove(key)
            self._order.append(key)
            return self._cache[key]
        return None

    def set(self, key: str, value: any):
        if key in self._cache:
            self._order.remove(key)
        elif len(self._cache) >= self.maxsize:
            oldest = self._order.pop(0)
            del self._cache[oldest]
        self._cache[key] = value
        self._order.append(key)

    def clear(self):
        self._cache.clear()
        self._order.clear()


# Module-level cache instance
_search_cache = LRUCache(maxsize=128)


class RouteService:
    """Business logic for route operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    def _cache_key(self, lat: float, lng: float, radius: int, route_type: Optional[str], limit: int) -> str:
        return f"nearby:{lat:.4f}:{lng:.4f}:{radius}:{route_type}:{limit}"

    async def search_nearby(
        self,
        lat: float,
        lng: float,
        radius: int = 3000,
        route_type: Optional[str] = None,
        limit: int = 20,
    ) -> List[NearbyRouteResponse]:
        """Search routes near a given point with LRU caching."""
        cache_key = self._cache_key(lat, lng, radius, route_type, limit)
        cached = _search_cache.get(cache_key)
        if cached is not None:
            return cached

        type_filter = ""
        params = {"lat": lat, "lng": lng, "radius": radius, "limit": limit}
        if route_type:
            type_filter = "AND type = :route_type"
            params["route_type"] = route_type

        query = text(f"""
            SELECT
                id, name, type, difficulty, distance_km,
                elevation_gain_m, duration_min, tags,
                ST_Distance(location, ST_SetSRID(ST_Point(:lng, :lat), 4326)::geography) / 1000 as dist_km,
                ST_X(location::geometry) as lng,
                ST_Y(location::geometry) as lat
            FROM routes
            WHERE ST_DWithin(
                location,
                ST_SetSRID(ST_Point(:lng, :lat), 4326)::geography,
                :radius
            )
            {type_filter}
            ORDER BY dist_km ASC
            LIMIT :limit
        """)

        result = await self.db.execute(query, params)
        rows = result.fetchall()

        routes = []
        for row in rows:
            routes.append(NearbyRouteResponse(
                id=row.id,
                name=row.name,
                type=row.type,
                difficulty=row.difficulty,
                distance_km=float(row.distance_km) if row.distance_km else None,
                elevation_gain_m=row.elevation_gain_m,
                duration_min=row.duration_min,
                dist_km=round(float(row.dist_km), 2),
                tags=row.tags,
                lat=float(row.lat) if row.lat else None,
                lng=float(row.lng) if row.lng else None,
            ))

        _search_cache.set(cache_key, routes)
        return routes

    async def search_by_keyword(
        self,
        keyword: str,
        route_type: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[RouteSearchItem], int]:
        """Search routes by keyword in name, tags, or location name."""
        type_filter = ""
        params = {"keyword": f"%{keyword}%", "limit": limit, "offset": offset}
        if route_type:
            type_filter = "AND type = :route_type"
            params["route_type"] = route_type

        # Count query
        count_query = text(f"""
            SELECT COUNT(*) FROM routes
            WHERE (name ILIKE :keyword OR tags ILIKE :keyword OR location::text ILIKE :keyword)
            {type_filter}
        """)
        count_result = await self.db.execute(count_query, params)
        total = count_result.scalar() or 0

        # Data query
        data_query = text(f"""
            SELECT
                id, name, type, difficulty, distance_km,
                elevation_gain_m, duration_min, tags,
                ST_X(location::geometry) as lng,
                ST_Y(location::geometry) as lat
            FROM routes
            WHERE (name ILIKE :keyword OR tags ILIKE :keyword OR location::text ILIKE :keyword)
            {type_filter}
            ORDER BY id DESC
            LIMIT :limit OFFSET :offset
        """)

        result = await self.db.execute(data_query, params)
        rows = result.fetchall()

        routes = []
        for row in rows:
            routes.append(RouteSearchItem(
                id=row.id,
                name=row.name,
                type=row.type,
                difficulty=row.difficulty,
                distance_km=float(row.distance_km) if row.distance_km else None,
                elevation_gain_m=row.elevation_gain_m,
                duration_min=row.duration_min,
                tags=row.tags,
                lat=float(row.lat) if row.lat else None,
                lng=float(row.lng) if row.lng else None,
            ))

        return routes, total

    async def get_route_info(self, route_id: int) -> Optional[RouteInfoData]:
        """Get full route info including coordinates, no GPX."""
        query = text("""
            SELECT
                id, name, type, difficulty, distance_km,
                elevation_gain_m, duration_min, tags, source,
                created_at,
                ST_X(location::geometry) as lng,
                ST_Y(location::geometry) as lat,
                ST_AsText(bounds::geometry) as bounds
            FROM routes
            WHERE id = :id
        """)
        result = await self.db.execute(query, {"id": route_id})
        row = result.fetchone()
        if not row:
            return None

        return RouteInfoData(
            id=row.id,
            name=row.name,
            type=row.type,
            difficulty=row.difficulty,
            distance_km=float(row.distance_km) if row.distance_km else None,
            elevation_gain_m=row.elevation_gain_m,
            duration_min=row.duration_min,
            tags=row.tags,
            source=row.source,
            created_at=row.created_at.isoformat() if row.created_at else None,
            lat=float(row.lat) if row.lat else None,
            lng=float(row.lng) if row.lng else None,
            bounds=row.bounds if row.bounds else None,
        )

    async def get_route_count(self) -> int:
        """Get total route count."""
        result = await self.db.execute(text("SELECT COUNT(*) FROM routes"))
        return result.scalar()

    async def get_route(self, route_id: int) -> Optional[Route]:
        """Get a single route by ID."""
        result = await self.db.execute(
            text("SELECT * FROM routes WHERE id = :id"),
            {"id": route_id}
        )
        row = result.fetchone()
        if not row:
            return None
        return Route(
            id=row.id,
            name=row.name,
            type=row.type,
            difficulty=row.difficulty,
            distance_km=row.distance_km,
            elevation_gain_m=row.elevation_gain_m,
            duration_min=row.duration_min,
            gpx_path=row.gpx_path,
            gpx_data=row.gpx_data,
            source=row.source,
            tags=row.tags,
            created_at=row.created_at,
        )

    async def get_gpx_data(self, route_id: int) -> Optional[str]:
        """Get GPX data for a route."""
        result = await self.db.execute(
            text("SELECT gpx_data FROM routes WHERE id = :id"),
            {"id": route_id}
        )
        row = result.fetchone()
        return row.gpx_data if row else None

    async def create_route(
        self,
        route_data: RouteCreate,
        gpx_path: Optional[str] = None,
        gpx_data: Optional[str] = None,
        location_wkt: Optional[str] = None,
        bounds_wkt: Optional[str] = None,
    ) -> int:
        """Create a new route."""
        query = text("""
            INSERT INTO routes (name, type, difficulty, distance_km, elevation_gain_m,
                duration_min, gpx_path, gpx_data, location, bounds, source, tags)
            VALUES (:name, :type, :difficulty, :distance_km, :elevation_gain_m,
                :duration_min, :gpx_path, :gpx_data,
                ST_GeogFromText(:location_wkt),
                ST_GeogFromText(:bounds_wkt),
                :source, :tags)
            RETURNING id
        """)
        result = await self.db.execute(query, {
            "name": route_data.name,
            "type": route_data.type,
            "difficulty": route_data.difficulty,
            "distance_km": route_data.distance_km,
            "elevation_gain_m": route_data.elevation_gain_m,
            "duration_min": route_data.duration_min,
            "gpx_path": gpx_path,
            "gpx_data": gpx_data,
            "location_wkt": location_wkt,
            "bounds_wkt": bounds_wkt,
            "source": route_data.source or "user",
            "tags": route_data.tags,
        })
        await self.db.commit()
        return result.scalar()

    async def get_type_stats(self) -> dict:
        """Get route type statistics."""
        result = await self.db.execute(text("""
            SELECT type, COUNT(*) as count FROM routes
            WHERE type IS NOT NULL
            GROUP BY type
        """))
        rows = result.fetchall()
        return {row.type: row.count for row in rows}
