#!/usr/bin/env python3
"""
Crawl OSM cycling/hiking routes for Shenzhen Nanshan District
"""
import json, sys, math, logging, time
sys.path.insert(0, '/root/.openclaw/workspace/projects/traveshare/backend')

import requests
import gpxpy.gpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from config import get_settings

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger("crawl_sz")

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# Shenzhen Nanshan bounding box
S, W, N, E = 22.48, 113.85, 22.54, 113.98

def overpass_query(query, timeout=180):
    resp = requests.post(
        OVERPASS_URL,
        data={'data': query},
        timeout=timeout,
        headers={'User-Agent': 'TraveShare-Crawler/1.0 (Shenzhen-Nanshan)'}
    )
    resp.raise_for_status()
    return resp.json()

def build_gpx(coords, name):
    gpx = gpxpy.gpx.GPX()
    gpx.name = name
    track = gpxpy.gpx.GPXTrack()
    track.name = name
    seg = gpxpy.gpx.GPXTrackSegment()
    for lat, lon in coords:
        seg.points.append(gpxpy.gpx.GPXTrackPoint(lat, lon))
    track.segments.append(seg)
    gpx.tracks.append(track)
    return gpx.to_xml()

def compute_distance(coords):
    total = 0.0
    for i in range(1, len(coords)):
        lat1, lon1 = coords[i-1]
        lat2, lon2 = coords[i]
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(dlon/2)**2
        total += 6371 * 2 * math.asin(math.sqrt(a))
    return round(total, 2)

def estimate_difficulty(tags):
    sac = tags.get('sac_scale', '')
    diff_map = {'1': '简单', '2': '简单', '3': '中等', '4': '中等', '5': '困难', '6': '困难'}
    diff = diff_map.get(sac)
    if diff:
        return diff
    hw = tags.get('highway', '')
    if hw == 'cycleway':
        return '简单'
    return '中等'

def estimate_elevation(tags, distance_km):
    sac = tags.get('sac_scale', '')
    elev_map = {'1': 50, '2': 100, '3': 200, '4': 400, '5': 700, '6': 1000}
    if sac in elev_map:
        return elev_map[sac]
    return int(distance_km * 40)

def route_type_from_tags(tags):
    rt = tags.get('route', '')
    if rt == 'bicycle':
        return 'cycling'
    elif rt in ('foot',):
        return 'hiking'
    elif rt in ('hiking',):
        return 'hiking'
    hw = tags.get('highway', '')
    if hw == 'cycleway':
        return 'cycling'
    return 'hiking'

def main():
    settings = get_settings()
    engine = create_engine(settings.database_url_sync)
    Session = sessionmaker(bind=engine)
    db = Session()

    # ── Step 1: Get relations with geometry embedded ──────────────────────────
    query = f"""
    [out:json][timeout:180];
    (
      relation["route"="bicycle"]["name"]({S},{W},{N},{E});
      relation["route"="hiking"]["name"]({S},{W},{N},{E});
      relation["route"="foot"]["name"]({S},{W},{N},{E});
      relation["route"="cycling"]["name"]({S},{W},{N},{E});
    );
    out body geom;
    """
    logger.info(f"Fetching route relations in Nanshan ({S},{W},{N},{E})...")
    try:
        data = overpass_query(query, timeout=180)
    except Exception as e:
        logger.error(f"Overpass query failed: {e}")
        data = {'elements': []}

    elements = data.get('elements', [])
    relations = [e for e in elements if e['type'] == 'relation']
    logger.info(f"Got {len(relations)} relations from Overpass")

    # ── Step 2: Also fetch named ways with center points ──────────────────────
    way_query = f"""
    [out:json][timeout:120];
    (
      way["highway"="cycleway"]["name"]({S},{W},{N},{E});
      way["highway"="path"]["name"]({S},{W},{N},{E});
      way["highway"="footway"]["name"]({S},{W},{N},{E});
      way["highway"="path"]["sac_scale"]({S},{W},{N},{E});
      way["highway"="footway"]["sac_scale"]({S},{W},{N},{E});
    );
    out center 50;
    """
    logger.info("Fetching named ways with center points...")
    try:
        wdata = overpass_query(way_query, timeout=120)
        way_elements = wdata.get('elements', [])
        named_ways = [e for e in way_elements if e.get('tags', {}).get('name')]
        logger.info(f"Got {len(named_ways)} named ways")
    except Exception as e:
        logger.warning(f"Way query failed: {e}")
        named_ways = []

    all_routes = []

    # ── Step 3: Parse relation routes (with embedded geometry) ────────────────
    for rel in relations:
        tags = rel.get('tags', {})
        name = tags.get('name') or tags.get('ref')
        if not name:
            continue

        # Collect geometry from 'geometry' key in relation
        geom = rel.get('geometry', [])
        coords = [(p['lat'], p['lon']) for p in geom]
        if len(coords) < 2:
            logger.warning(f"  Skipping (no geom): {name}")
            continue

        distance = compute_distance(coords)
        start_lat, start_lon = coords[0]
        bounds = (min(c[0] for c in coords), min(c[1] for c in coords),
                  max(c[0] for c in coords), max(c[1] for c in coords))
        difficulty = estimate_difficulty(tags)
        elevation = estimate_elevation(tags, distance)
        rt = route_type_from_tags(tags)
        duration = int(distance / 15 * 60) if rt == 'cycling' else int(distance / 4 * 60)
        gpx_data = build_gpx(coords, name)
        tags_str = json.dumps(dict(tags), ensure_ascii=False)

        all_routes.append({
            'name': name, 'type': rt, 'difficulty': difficulty,
            'distance_km': distance, 'elevation_gain_m': elevation,
            'duration_min': duration, 'start_lat': start_lat, 'start_lon': start_lon,
            'bounds': bounds, 'gpx_data': gpx_data, 'source': 'osm',
            'osm_id': rel['id'], 'tags': tags_str
        })
        logger.info(f"  ✓ Relation: {name} ({rt}) {distance}km, {len(coords)} pts")

    # ── Step 4: Parse named ways (center-point only, no GPX) ─────────────────
    for way in named_ways[:30]:
        tags = way.get('tags', {})
        name = tags.get('name')
        if not name:
            continue
        center = way.get('center', {})
        lat, lon = center.get('lat'), center.get('lon')
        if not lat or not lon:
            continue

        rt = 'cycling' if tags.get('highway') == 'cycleway' else 'hiking'
        difficulty = estimate_difficulty(tags)
        sac = tags.get('sac_scale', '')
        if sac == '1':
            dist_est = 3.0
        elif sac == '2':
            dist_est = 5.0
        elif sac == '3':
            dist_est = 8.0
        elif sac == '4':
            dist_est = 12.0
        elif sac in ('5', '6'):
            dist_est = 15.0
        else:
            dist_est = 5.0

        elevation = estimate_elevation(tags, dist_est)
        duration = int(dist_est / 15 * 60) if rt == 'cycling' else int(dist_est / 4 * 60)
        tags_str = json.dumps(dict(tags), ensure_ascii=False)

        all_routes.append({
            'name': name, 'type': rt, 'difficulty': difficulty,
            'distance_km': dist_est, 'elevation_gain_m': elevation,
            'duration_min': duration, 'start_lat': lat, 'start_lon': lon,
            'bounds': None, 'gpx_data': None, 'source': 'osm',
            'osm_id': way['id'], 'tags': tags_str
        })
        logger.info(f"  ✓ Way: {name} ({rt}) ~{dist_est}km (center only)")

    logger.info(f"\nTotal OSM routes parsed: {len(all_routes)}")

    # ── Step 5: Supplement with mock data ─────────────────────────────────────
    mock_data = [
        {'name': '深圳湾公园骑行', 'type': 'cycling', 'difficulty': '简单',
         'distance_km': 12.5, 'elevation_gain_m': 20, 'duration_min': 60,
         'start_lat': 22.497, 'start_lon': 113.947, 'source': 'mock'},
        {'name': '人才公园散步', 'type': 'hiking', 'difficulty': '简单',
         'distance_km': 3.2, 'elevation_gain_m': 10, 'duration_min': 45,
         'start_lat': 22.509, 'start_lon': 113.941, 'source': 'mock'},
        {'name': '大沙河生态长廊骑行', 'type': 'cycling', 'difficulty': '简单',
         'distance_km': 15.0, 'elevation_gain_m': 30, 'duration_min': 70,
         'start_lat': 22.531, 'start_lon': 113.926, 'source': 'mock'},
        {'name': '阳台山森林公园徒步', 'type': 'hiking', 'difficulty': '中等',
         'distance_km': 8.5, 'elevation_gain_m': 350, 'duration_min': 150,
         'start_lat': 22.585, 'start_lon': 113.900, 'source': 'mock'},
        {'name': '塘朗山郊野公园徒步', 'type': 'hiking', 'difficulty': '中等',
         'distance_km': 10.0, 'elevation_gain_m': 420, 'duration_min': 180,
         'start_lat': 22.545, 'start_lon': 113.870, 'source': 'mock'},
        {'name': '蛇口海上世界周边骑行', 'type': 'cycling', 'difficulty': '简单',
         'distance_km': 7.0, 'elevation_gain_m': 15, 'duration_min': 35,
         'start_lat': 22.489, 'start_lon': 113.902, 'source': 'mock'},
    ]

    # Only add mock data if we have fewer than 5 real routes
    osm_count = len(all_routes)
    if osm_count < 5:
        logger.info(f"OSM routes ({osm_count}) < 5, adding {len(mock_data)} mock routes")
        for m in mock_data:
            all_routes.append(m)
    else:
        logger.info(f"OSM routes ({osm_count}) sufficient, skipping mock data")

    # ── Step 6: Insert into DB ────────────────────────────────────────────────
    inserted = 0
    skipped = 0
    for r in all_routes:
        try:
            bounds = r.get('bounds')
            if bounds:
                minlat, minlon, maxlat, maxlon = bounds
                bounds_wkt = f"POLYGON(({minlon} {minlat},{maxlon} {minlat},{maxlon} {maxlat},{minlon} {maxlat},{minlon} {minlat}))"
            else:
                bounds_wkt = None

            result = db.execute(text("""
                INSERT INTO routes (name, type, difficulty, distance_km, elevation_gain_m,
                    duration_min, gpx_data, location, bounds, source, tags)
                VALUES (
                    :name, :type, :difficulty, :distance_km, :elevation_gain_m,
                    :duration_min, :gpx_data,
                    ST_GeogFromText(:location_wkt),
                    CASE WHEN :bounds_wkt IS NOT NULL THEN ST_GeogFromText(:bounds_wkt) ELSE NULL END,
                    :source, :tags
                )
                RETURNING id
            """), {
                'name': r['name'][:80],  # Truncate to avoid byte overflow in VARCHAR(255)
                'type': r.get('type', 'hiking'),
                'difficulty': r.get('difficulty', '中等'),
                'distance_km': r.get('distance_km', 0),
                'elevation_gain_m': r.get('elevation_gain_m', 0),
                'duration_min': r.get('duration_min', 0),
                'gpx_data': r.get('gpx_data'),
                'location_wkt': f"POINT({r['start_lon']} {r['start_lat']})",
                'bounds_wkt': bounds_wkt,
                'source': r.get('source', 'crawl'),
                'tags': r.get('tags', '')
            })
            row = result.fetchone()
            if row:
                db.commit()
                inserted += 1
                logger.info(f"  ✓ Inserted: {r['name']} (id={row[0]})")
            else:
                skipped += 1
        except Exception as e:
            skipped += 1
            logger.error(f"  ✗ {r['name']}: {e}")
            db.rollback()  # Reset transaction state after error

    # ── Step 7: Verify ────────────────────────────────────────────────────────
    result = db.execute(text("""
        SELECT id, name, type, distance_km, ST_Y(location::geometry) as lat,
               ST_X(location::geometry) as lng, source
        FROM routes
        WHERE ST_Y(location::geometry) BETWEEN 22.4 AND 22.6
        ORDER BY id
    """))
    rows = result.fetchall()

    logger.info(f"\n{'='*60}")
    logger.info(f"✅ Crawl complete!")
    logger.info(f"   OSM routes found: {osm_count}")
    logger.info(f"   Routes inserted: {inserted}")
    logger.info(f"   Routes skipped: {skipped}")
    logger.info(f"   Total in DB (Shenzhen area): {len(rows)}")
    logger.info(f"{'='*60}")
    logger.info("Route清单:")
    for row in rows:
        logger.info(f"  [{row[0]}] {row[1]} | {row[2]} | {row[3]}km | ({row[4]:.4f}, {row[5]:.4f}) | {row[6]}")

    db.close()

if __name__ == '__main__':
    main()
