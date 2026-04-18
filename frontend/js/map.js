// Map module - AMap integration

let map = null;
let markers = [];
let routeMarkers = [];

const MapModule = {
  // Initialize the map centered on a location
  init(center = [116.397428, 39.90923]) {
    return new Promise((resolve) => {
      map = new AMap.Map('amap', {
        zoom: 13,
        center: center,
        resizeEnable: true,
      });

      map.on('complete', () => {
        resolve(map);
      });
    });
  },

  // Set center and zoom
  setCenter(lat, lng, zoom = 13) {
    if (!map) return;
    map.setCenter([lng, lat]);
    if (zoom) map.setZoom(zoom);
  },

  // Add a marker at position
  addMarker(lng, lat, title = '', icon = null) {
    if (!map) return null;

    const marker = new AMap.Marker({
      position: [lng, lat],
      title: title,
      icon: icon,
    });

    if (title) {
      marker.setLabel({
        offset: new AMap.Pixel(10, -20),
        content: title,
      });
    }

    marker.setMap(map);
    markers.push(marker);
    return marker;
  },

  // Clear all markers
  clearMarkers() {
    markers.forEach(m => m.setMap(null));
    markers = [];
  },

  // Clear route overlays
  clearRoutes() {
    routeMarkers.forEach(r => r.setMap(null));
    routeMarkers = [];
  },

  // Add route markers from route data
  addRouteMarkers(routes) {
    this.clearRoutes();
    routes.forEach(route => {
      if (!route._lat || !route._lng) return;
      const marker = new AMap.Marker({
        position: [route._lng, route._lat],
        title: route.name,
        content: this.createRouteMarkerContent(route),
      });

      marker.on('click', () => {
        window.App && window.App.showRouteDetail(route.id);
      });

      marker.setMap(map);
      routeMarkers.push(marker);
    });
  },

  // Create custom marker content
  createRouteMarkerContent(route) {
    const color = route.type === 'cycling' ? '#1565c0' : '#2e7d32';
    const emoji = route.type === 'cycling' ? '🚴' : '🚶';
    return `<div style="background:${color};color:#fff;padding:4px 8px;border-radius:12px;font-size:12px;font-weight:500;white-space:nowrap;">${emoji} ${route.name}</div>`;
  },

  // Draw a polyline from GPX points
  drawGPX(gpxData) {
    // Parse GPX and draw route on map
    const parser = new GPXDrawer();
    const points = parser.parse(gpxData);
    if (points.length < 2) return;

    const lineArr = points.map(p => [p.lng, p.lat]);
    const polyline = new AMap.Polyline({
      path: lineArr,
      strokeColor: '#1a73e8',
      strokeWeight: 4,
      strokeOpacity: 0.8,
      lineJoin: 'round',
    });

    polyline.setMap(map);
    routeMarkers.push(polyline);

    // Fit bounds
    map.setFitView(polyline, false, [50, 50, 50, 50]);
  },
};

// Simple GPX parser for the client side
class GPXDrawer {
  parse(gpxText) {
    const parser = new DOMParser();
    const doc = parser.parseFromString(gpxText, 'text/xml');
    const points = [];

    const trackPoints = doc.querySelectorAll('trkpt');
    trackPoints.forEach(pt => {
      points.push({
        lat: parseFloat(pt.getAttribute('lat')),
        lng: parseFloat(pt.getAttribute('lon')),
      });
    });

    if (points.length === 0) {
      const waypoints = doc.querySelectorAll('wpt');
      waypoints.forEach(pt => {
        points.push({
          lat: parseFloat(pt.getAttribute('lat')),
          lng: parseFloat(pt.getAttribute('lon')),
        });
      });
    }

    return points;
  }
}

window.MapModule = MapModule;
window.GPXDrawer = GPXDrawer;
