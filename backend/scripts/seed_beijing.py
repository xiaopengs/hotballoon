#!/usr/bin/env python3
"""
Seed Beijing routes — 15 real cycling/hiking routes.
Usage: python scripts/seed_beijing.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from config import get_settings

settings = get_settings()
engine = create_engine(settings.database_url_sync)

# Each entry: (name, type, difficulty, distance_km, elevation, duration_min, lat, lng, tags, description)
BEIJING_ROUTES = [
    # Cycling routes
    ("天安门-故宫-景山晨骑", "cycling", "easy", 5.2, 20, 40, 39.9073, 116.3970, "天安门,故宫,景山,晨骑", "清晨骑行穿越中轴线"),
    ("胡同骑行穿越", "cycling", "easy", 8.0, 35, 60, 39.9350, 116.4100, "胡同,老北京,什刹海", "穿胡同、逛老北京经典路线"),
    ("奥森北园骑行", "cycling", "easy", 6.5, 15, 35, 40.0280, 116.3720, "奥林匹克森林公园,骑行", "北园绕圈休闲骑"),
    ("通州大运河骑行", "cycling", "moderate", 22.0, 40, 90, 39.9080, 116.6580, "大运河,通州,骑行", "沿运河西岸骑行观景"),
    ("西山国家森林公园骑行", "cycling", "moderate", 18.0, 120, 120, 39.9400, 116.2050, "西山,国家森林公园,爬坡", "山区道路，有爬升"),
    ("戒台寺-潭柘寺骑行", "cycling", "hard", 35.0, 450, 180, 39.8700, 116.0500, "戒台寺,潭柘寺,爬山,骑行", "经典北京骑行爬坡路线"),
    ("十三陵水库环湖骑行", "cycling", "moderate", 28.0, 80, 120, 40.2900, 116.2200, "十三陵,水库,环湖", "环湖一圈景色宜人"),
    ("延庆百里山水画廊", "cycling", "moderate", 42.0, 200, 210, 40.5800, 116.3100, "延庆,百里画廊,骑行", "北京最美骑行路线之一"),
    ("妙峰山爬坡挑战", "cycling", "hard", 22.0, 800, 150, 40.0500, 115.9500, "妙峰山,爬坡,挑战", "北京经典爬坡路线"),
    # Hiking routes
    ("香山公园-鬼笑石徒步", "hiking", "moderate", 12.0, 500, 180, 39.9970, 116.1930, "香山,鬼笑石,夜爬", "北京夜爬观日出经典路线"),
    ("北灵山徒步", "hiking", "hard", 10.0, 700, 240, 40.0300, 115.4500, "北灵山,高山草甸,徒步", "北京最美高山草甸"),
    ("司马台长城徒步", "hiking", "moderate", 8.0, 350, 150, 40.1700, 116.8500, "司马台,长城,徒步", "保存最完整的长城段落"),
    ("白虎涧徒步穿越", "hiking", "moderate", 11.0, 420, 180, 40.1100, 116.1200, "白虎涧,凤凰岭,穿越", "山势险峻景色壮观"),
    ("坡峰岭秋色徒步", "hiking", "easy", 7.0, 250, 120, 39.7300, 115.7200, "坡峰岭,红叶,秋天", "秋季赏红叶最佳路线"),
    ("东灵山-北京最高峰", "hiking", "hard", 14.0, 900, 300, 40.0300, 115.4300, "东灵山,北京最高峰,徒步", "挑战北京最高峰"),
    ("黄花城水长城徒步", "hiking", "moderate", 9.0, 300, 150, 40.4200, 116.5500, "水长城,怀柔,徒步", "长城入水，独特景观"),
    ("金海湖环湖徒步", "hiking", "easy", 13.0, 180, 150, 40.1300, 117.3000, "金海湖,平谷,环湖", "环湖赏景轻松愉快"),
    ("凤凰岭中线穿越", "hiking", "moderate", 10.0, 480, 180, 40.1100, 116.1000, "凤凰岭,中线,穿越", "山势陡峭需注意安全"),
]


def make_mini_gpx(name: str, lat: float, lng: float, distance_km: float) -> str:
    """Generate a minimal but valid GPX around a point."""
    import math
    points = []
    # Create a rough loop using bearing offsets
    num_pts = max(4, int(distance_km * 3))
    for i in range(num_pts + 1):
        frac = i / num_pts
        bearing = frac * 2 * math.pi
        offset = distance_km / 111.0 * 0.3  # rough km to degree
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
        # Check how many routes already exist
        existing = conn.execute(text("SELECT COUNT(*) FROM routes")).scalar()
        print(f"Current routes in DB: {existing}")

        for name, rtype, difficulty, distance_km, elev, duration, lat, lng, tags, desc in BEIJING_ROUTES:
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
        print(f"\nDone. Beijing routes added: {total - existing}/{len(BEIJING_ROUTES)}. Total routes: {total}")


if __name__ == "__main__":
    seed()
