import gpxpy
import gpxpy.gpx
from typing import Dict, Any, List, Tuple, Optional
from geoalchemy2.functions import ST_Point, ST_GeomFromText, ST_AsText
from sqlalchemy import text


class GPXParser:
    """Parse GPX files and extract route metadata."""

    def __init__(self, gpx_content: str):
        self.gpx = gpxpy.parse(gpx_content)

    def get_track_points(self) -> List[Dict[str, Any]]:
        """Extract all track points."""
        points = []
        for track in self.gpx.tracks:
            for segment in track.segments:
                for point in segment.points:
                    points.append({
                        "lat": point.latitude,
                        "lng": point.longitude,
                        "ele": point.elevation,
                        "time": point.time.isoformat() if point.time else None,
                    })
        return points

    def get_metadata(self) -> Dict[str, Any]:
        """Extract route metadata from GPX."""
        # Get bounds
        bounds = self.gpx.get_bounds()

        # Get distance (2D)
        distance_km = round(self.gpx.length_2d() / 1000, 2)

        # Get moving data for duration
        moving_data = self.gpx.get_moving_data()
        moving_time = getattr(moving_data, 'moving_time', None) if moving_data else None
        duration_min = int(moving_time / 60) if moving_time else 0

        # Get elevation data
        uphill_downhill = self.gpx.get_uphill_downhill()
        elevation_gain = int(getattr(uphill_downhill, 'uphill', 0) or 0) if uphill_downhill else 0

        # Try to get name
        name = None
        if self.gpx.tracks:
            name = self.gpx.tracks[0].name
        if not name and self.gpx.routes:
            name = self.gpx.routes[0].name
        if not name and self.gpx.waypoints:
            name = self.gpx.waypoints[0].name

        return {
            "name": name or "未命名路线",
            "distance_km": distance_km,
            "elevation_gain_m": elevation_gain,
            "duration_min": duration_min,
            "bounds": bounds,
            "point_count": self.gpx.get_track_points_no(),
        }

    def get_start_point_wkt(self) -> Optional[str]:
        """Get the start point as WKT."""
        for track in self.gpx.tracks:
            for segment in track.segments:
                if segment.points:
                    pt = segment.points[0]
                    return f"POINT({pt.longitude} {pt.latitude})"
        return None

    def get_bounds_wkt(self) -> Optional[str]:
        """Get bounds as WKT POLYGON."""
        bounds = self.gpx.get_bounds()
        if bounds:
            return (
                f"POLYGON(({bounds.min_longitude} {bounds.min_latitude}, "
                f"{bounds.max_longitude} {bounds.min_latitude}, "
                f"{bounds.max_longitude} {bounds.max_latitude}, "
                f"{bounds.min_longitude} {bounds.max_latitude}, "
                f"{bounds.min_longitude} {bounds.min_latitude}))"
            )
        return None
