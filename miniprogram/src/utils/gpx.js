/**
 * GPX 解析工具
 * 解析 GPX XML，提取轨迹点数组
 */

/**
 * 解析 GPX 字符串
 * @param {string} gpxString GPX XML内容
 * @returns {Array<{lat: number, lng: number, ele?: number, time?: string}>}
 */
const parseGPX = (gpxString) => {
  if (!gpxString) return [];

  const points = [];

  // 解析 trkpt 标签
  const trkptRegex = /<trkpt\s+lat="([^"]+)"\s+lon="([^"]+)"[^>]*>([\s\S]*?)<\/trkpt>/g;
  let match;

  while ((match = trkptRegex.exec(gpxString)) !== null) {
    const lat = parseFloat(match[1]);
    const lng = parseFloat(match[2]);
    const content = match[3];

    const point = { lat, lng };

    // 提取海拔
    const eleMatch = /<ele>([^<]+)<\/ele>/.exec(content);
    if (eleMatch) {
      point.ele = parseFloat(eleMatch[1]);
    }

    // 提取时间
    const timeMatch = /<time>([^<]+)<\/time>/.exec(content);
    if (timeMatch) {
      point.time = timeMatch[1];
    }

    points.push(point);
  }

  // 如果没有 trkpt，尝试解析 rte/rtept
  if (points.length === 0) {
    const rteptRegex = /<rtept\s+lat="([^"]+)"\s+lon="([^"]+)"[^>]*>/g;
    while ((match = rteptRegex.exec(gpxString)) !== null) {
      points.push({
        lat: parseFloat(match[1]),
        lng: parseFloat(match[2])
      });
    }
  }

  // 如果还是没有，尝试解析 wpt 路点
  if (points.length === 0) {
    const wptRegex = /<wpt\s+lat="([^"]+)"\s+lon="([^"]+)"[^>]*>/g;
    while ((match = wptRegex.exec(gpxString)) !== null) {
      points.push({
        lat: parseFloat(match[1]),
        lng: parseFloat(match[2])
      });
    }
  }

  return points;
};

/**
 * 将轨迹点转换为 map 组件需要的 polyline 格式
 * @param {Array} points GPX解析后的轨迹点
 * @returns {Array} 适合 map 组件的 polyline 点数组
 */
const pointsToPolyline = (points) => {
  return points.map(p => ({
    latitude: p.lat,
    longitude: p.lng
  }));
};

/**
 * 计算轨迹总距离（米）
 */
const calculateRouteDistance = (points) => {
  if (points.length < 2) return 0;

  let totalDistance = 0;
  for (let i = 1; i < points.length; i++) {
    totalDistance += haversine(
      points[i - 1].lat, points[i - 1].lng,
      points[i].lat, points[i].lng
    );
  }
  return totalDistance;
};

/**
 * Haversine 公式计算两点距离
 */
const haversine = (lat1, lng1, lat2, lng2) => {
  const R = 6371000;
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLng = (lng2 - lng1) * Math.PI / 180;
  const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
    Math.sin(dLng / 2) * Math.sin(dLng / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c;
};

module.exports = {
  parseGPX,
  pointsToPolyline,
  calculateRouteDistance
};
