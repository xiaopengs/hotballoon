#!/usr/bin/env python3
"""
Single-query Overpass crawler - builds all geometry from embedded node coords
"""
import json, sys, math, logging
sys.path.insert(0, '/root/.openclaw/workspace/projects/traveshare/backend')

import requests
import gpxpy.gpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from config import get_settings

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger("crawl_v3")

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

def overpass_query(query, timeout=120):
    resp = requests.post(OVERPASS_URL, data={'data': query}, 
                       timeout=timeout,
                       headers={'User-Agent': 'TraveShare-Crawler/1.0 (educational)'})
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
    diff = {'1': '简单', '2': '简单', '3': '中等', '4': '中等', '5': '困难', '6': '困难'}.get(sac)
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

def main():
    settings = get_settings()
    engine = create_engine(settings.database_url_sync)
    Session = sessionmaker(bind=engine)
    db = Session()

    # Query: get all relations + all nodes (with coordinates) in one shot
    query = """
    [out:json][timeout:120];
    (
      relation["route"="bicycle"]["name"](39.7,116.0,40.1,116.6);
      relation["route"="cycling"]["name"](39.7,116.0,40.1,116.6);
      relation["route"="hiking"]["name"](39.7,116.0,40.1,116.6);
      relation["route"="foot"]["name"](39.7,116.0,40.1,116.6);
    );
    out body;
    >;
    out skel qt;
    """
    logger.info("Fetching all route relations + node coordinates...")
    data = overpass_query(query, timeout=120)

    elements = data.get('elements', [])
    relations = [e for e in elements if e['type'] == 'relation']
    nodes = {e['id']: e for e in elements if e['type'] == 'node'}

    logger.info(f"Got {len(relations)} relations, {len(nodes)} nodes")

    # Build node coordinate lookup
    def node_coord(nid):
        n = nodes.get(nid)
        return (n['lat'], n['lon']) if n else None

    all_routes = []

    for rel in relations:
        tags = rel.get('tags', {})
        name = tags.get('name') or tags.get('ref')
        if not name:
            continue

        route_type = tags.get('route', 'hiking')
        if route_type in ('foot',):
            route_type = 'hiking'
        elif route_type in ('cycling',):
            route_type = 'cycling'

        # Get member way IDs in order
        members = rel.get('members', [])
        way_ids = [m['ref'] for m in members if m['type'] == 'way']
        # Get node order for each way (stored in way's 'nodes' list - but we used out skel qt not out geom)
        # With out skel qt, we only have node coords, not way->node mappings
        # So we need to extract geometry from the members' roles or just use node refs directly

        # The 'members' list for a relation contains way refs, but we need way->node mapping
        # Since we used '>;out skel qt' the ways are also in elements but without node lists
        # Let's check what we have for ways
        ways_in_resp = {e['id']: e for e in elements if e['type'] == 'way'}
        
        # Build coords by following the member ways in order
        all_coords = []
        seen_nodes = set()
        for wid in way_ids:
            way = ways_in_resp.get(wid)
            if not way:
                continue
            # Way members are the node IDs
            node_refs = way.get('nodes', [])
            for nid in node_refs:
                if nid in seen_nodes:
                    continue
                c = node_coord(nid)
                if c:
                    all_coords.append(c)
                    seen_nodes.add(nid)

        if len(all_coords) < 2:
            logger.warning(f"  Skipping {name}: only {len(all_coords)} coords")
            continue

        distance = compute_distance(all_coords)
        start_lat, start_lon = all_coords[0]
        bounds = (min(c[0] for c in all_coords), min(c[1] for c in all_coords),
                  max(c[0] for c in all_coords), max(c[1] for c in all_coords))
        difficulty = estimate_difficulty(tags)
        elevation = estimate_elevation(tags, distance)
        duration = int(distance / 15 * 60) if route_type == 'cycling' else int(distance / 4 * 60)
        gpx_data = build_gpx(all_coords, name)
        tags_str = json.dumps({k: v for k, v in tags.items() if k not in ('nodes', 'members')}, ensure_ascii=False)

        all_routes.append({
            'name': name, 'type': route_type, 'difficulty': difficulty,
            'distance_km': distance, 'elevation_gain_m': elevation,
            'duration_min': duration, 'start_lat': start_lat, 'start_lon': start_lon,
            'bounds': bounds, 'gpx_data': gpx_data, 'source': 'osm',
            'osm_id': rel['id'], 'tags': tags_str
        })
        logger.info(f"  ✓ {name} ({route_type}) {distance}km, {len(all_coords)} pts")

    logger.info(f"\nTotal routes parsed: {len(all_routes)}")

    # Now also get named paths with center points
    path_query = """
    [out:json][timeout:60];
    (
      way["highway"="path"]["name"]["sac_scale"](39.7,116.0,40.1,116.6);
      way["highway"="footway"]["name"]["sac_scale"](39.7,116.0,40.1,116.6);
      way["highway"="path"]["name"](39.7,116.0,40.1,116.6)["sac_scale"];
      way["highway"="footway"]["name"](39.7,116.0,40.1,116.6);
      way["highway"="cycleway"]["name"](39.7,116.0,40.1,116.6);
    );
    out center 40;
    """
    logger.info("Fetching named hiking paths...")
    try:
        pdata = overpass_query(path_query, timeout=60)
        path_elements = pdata.get('elements', [])
        named_paths = [e for e in path_elements if e.get('tags', {}).get('name')]
        logger.info(f"Got {len(named_paths)} named paths")
    except Exception as e:
        logger.warning(f"Path query failed: {e}")
        named_paths = []

    for way in named_paths[:25]:
        tags = way.get('tags', {})
        name = tags.get('name')
        if not name:
            continue
        center = way.get('center', {})
        lat, lon = center.get('lat'), center.get('lon')
        if not lat or not lon:
            continue
        
        hw = tags.get('highway', '')
        route_type = 'cycling' if hw == 'cycleway' else 'hiking'
        difficulty = estimate_difficulty(tags)
        sac = tags.get('sac_scale', '')
        distance_est = 5.0  # default
        if sac == '1':
            distance_est = 3.0
        elif sac == '2':
            distance_est = 5.0
        elif sac == '3':
            distance_est = 8.0
        elif sac == '4':
            distance_est = 12.0
        elif sac in ('5', '6'):
            distance_est = 15.0

        elevation = estimate_elevation(tags, distance_est)
        duration = int(distance_est / 15 * 60) if route_type == 'cycling' else int(distance_est / 4 * 60)
        tags_str = json.dumps(dict(tags), ensure_ascii=False)
        bounds_wkt = f"POLYGON(({(lon-0.02)} {(lat-0.02)},{(lon+0.02)} {(lat-0.02)},{(lon+0.02)} {(lat+0.02)},{(lon-0.02)} {(lat+0.02)},{(lon-0.02)} {(lat-0.02)}))"

        all_routes.append({
            'name': name, 'type': route_type, 'difficulty': difficulty,
            'distance_km': distance_est, 'elevation_gain_m': elevation,
            'duration_min': duration, 'start_lat': lat, 'start_lon': lon,
            'bounds': None, 'gpx_data': None, 'source': 'osm',
            'osm_id': way['id'], 'tags': tags_str
        })
        logger.info(f"  Path: {name} ({route_type}) ~{distance_est}km")

    logger.info(f"\nTotal routes to insert: {len(all_routes)}")

    # Insert into DB
    inserted = 0
    for r in all_routes:
        try:
            bounds = r['bounds']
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
                'name': r['name'][:200], 'type': r['type'], 'difficulty': r['difficulty'],
                'distance_km': r['distance_km'], 'elevation_gain_m': r['elevation_gain_m'],
                'duration_min': r['duration_min'], 'gpx_data': r['gpx_data'],
                'location_wkt': f"POINT({r['start_lon']} {r['start_lat']})",
                'bounds_wkt': bounds_wkt,
                'source': r['source'], 'tags': r['tags']
            })
            row = result.fetchone()
            if row:
                db.commit()
                inserted += 1
        except Exception as e:
            logger.error(f"  ✗ {r['name']}: {e}")

    result = db.execute(text("SELECT COUNT(*) FROM routes"))
    total = result.scalar()
    logger.info(f"\n✅ Done! Inserted {inserted} routes. Total in DB: {total}")
    db.close()

if __name__ == '__main__':
    main()
