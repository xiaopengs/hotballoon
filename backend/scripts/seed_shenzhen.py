#!/usr/bin/env python3
"""
Seed Shenzhen (Nanshan area) routes — 15 real cycling/hiking routes.
Usage: python scripts/seed_shenzhen.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from config import get_settings

settings = get_settings()
engine = create_engine(settings.database_url_sync)

# Shenzhen/Nanshan area routes
SHENZHEN_ROUTES = [
    # Cycling routes
    ("深圳湾海滨骑行", "cycling", "easy", 12.0, 15, 50, 22.4850, 113.9450, "深圳湾,海滨,骑行", "深圳湾大桥日出骑行"),
    ("大沙河生态长廊骑行", "cycling", "easy", 8.5, 20, 40, 22.5300, 113.9500, "大沙河,生态长廊,骑行", "沿河绿道休闲骑"),
    ("深圳湾体育中心绕圈", "cycling", "easy", 5.0, 10, 25, 22.5000, 113.9300, "深圳湾体育中心,骑行", "绕场馆休闲骑"),
    ("科技园-深圳湾穿越骑行", "cycling", "moderate", 15.0, 30, 65, 22.5400, 113.9500, "科技园,深圳湾,穿越", "通勤路线改造骑行"),
    ("塘朗山-龙井村骑行", "cycling", "moderate", 20.0, 380, 100, 22.5600, 113.9700, "塘朗山,龙井村,爬坡", "山地骑行路线"),
    ("羊台山骑行穿越", "cycling", "moderate", 18.0, 450, 110, 22.6200, 113.9500, "羊台山,骑行", "深圳西部最高峰"),
    ("大鹏半岛环岛骑行", "cycling", "hard", 55.0, 300, 240, 22.6000, 114.4500, "大鹏半岛,环岛,骑行", "深圳最美海岸线骑行"),
    ("梧桐山盘山公路骑行", "cycling", "hard", 25.0, 700, 150, 22.5800, 114.2000, "梧桐山,盘山,爬坡", "深圳最高峰骑行挑战"),
    # Hiking routes
    ("塘朗山登山徒步", "hiking", "moderate", 10.0, 450, 180, 22.5600, 113.9700, "塘朗山,登山,徒步", "城市近郊登山赏景"),
    ("深圳湾公园徒步", "hiking", "easy", 6.0, 10, 60, 22.4900, 113.9400, "深圳湾公园,海边,徒步", "海滨栈道休闲徒步"),
    ("七娘山主峰穿越", "hiking", "hard", 12.0, 800, 240, 22.5200, 114.5300, "七娘山,主峰,穿越", "深圳第二高峰穿越"),
    ("梧桐山登顶徒步", "hiking", "hard", 14.0, 900, 270, 22.5800, 114.2000, "梧桐山,登顶,徒步", "深圳最高峰徒步"),
    ("梅林后山徒步", "hiking", "moderate", 8.0, 350, 150, 22.5700, 114.0500, "梅林后山,徒步", "市区近郊登山路线"),
    ("阳台山登山徒步", "hiking", "moderate", 11.0, 520, 200, 22.6200, 113.9500, "阳台山,登山,徒步", "宝安第一峰"),
    ("大鹏半岛徒步穿越", "hiking", "moderate", 16.0, 400, 240, 22.5700, 114.4800, "大鹏半岛,穿越,徒步", "东西涌穿越经典路线"),
    ("排牙山登山徒步", "hiking", "hard", 10.0, 600, 200, 22.5500, 114.5000, "排牙山,登山,徒步", "深圳又一高峰"),
    ("马峦山瀑布徒步", "hiking", "easy", 7.0, 200, 120, 22.7000, 114.3000, "马峦山,瀑布,徒步", "夏季清凉避暑路线"),
]


def make_mini_gpx(name: str, lat: float, lng: float, distance_km: float) -> str:
    """Generate a minimal but valid GPX around a point."""
    import math
    points = []
    num_pts = max(4, int(distance_km * 3))
    for i in range(num_pts + 1):
        frac = i / num_pts
        bearing = frac * 2 * math.pi
        offset = distance_km / 111.0 * 0.3
        pt_lat = lat + offset * math.cos(bearing)
        pt_lng = lng + offset * math.sin(bearing) / math.cos(math.radians(lat))
        points.append(f"      <trkpt lat=\"{pt_lat:.6f}\" lon=\"{pt_lng:.6f}\">\n        <ele>0</ele>\n      </trkpt>")
    pts_xml = "\n".join(points)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="HotBalloon">
  <metadata><name>{name}</name></metadata>
  <trk><name>{name}</name><trkseg>{pts_xml}
  </trkseg></trk>
</gpx>"""


def seed():
    with engine.begin() as conn:
        existing = conn.execute(text("SELECT COUNT(*) FROM routes")).scalar()
        print(f"Current routes in DB: {existing}")

        for name, rtype, difficulty, distance_km, elev, duration, lat, lng, tags, desc in SHENZHEN_ROUTES:
            gpx = make_mini_gpx(name, lat, lng, distance_km)
            location_wkt = f"POINT({lng} {lat})"
            conn.execute(text("""
                INSERT INTO routes (name, type, difficulty, distance_km, elevation_gain_m,
                    duration_min, gpx_data, location, source, tags)
                VALUES (:name, :type, :difficulty, :distance_km, :elev,
                    :duration, :gpx, ST_GeogFromText(:loc), 'seed', :tags)
            """), {
                "name": name,
                "type": rtype,
                "difficulty": difficulty,
                "distance_km": distance_km,
                "elev": elev,
                "duration": duration,
                "gpx": gpx,
                "loc": location_wkt,
                "tags": tags,
            })
            print(f"  + {name}")

        total = conn.execute(text("SELECT COUNT(*) FROM routes")).scalar()
        print(f"\nDone. Shenzhen routes added: {total - existing}/{len(SHENZHEN_ROUTES)}. Total routes: {total}")


if __name__ == "__main__":
    seed()
