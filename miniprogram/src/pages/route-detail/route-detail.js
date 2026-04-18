const api = require('../../utils/api.js');
const gpx = require('../../utils/gpx.js');
const location = require('../../utils/location.js');

Page({
  data: {
    id: '',
    route: null,
    polyline: [],
    markers: [],
    gpxPoints: [],
    mapHeight: '400rpx',
    showGPX: false,
    loading: true,
    routeTypes: {
      cycling: { color: '#1565C0', name: '骑行' },
      hiking: { color: '#2E7D32', name: '徒步' }
    }
  },

  onLoad(options) {
    if (options.id) {
      this.setData({ id: options.id });
      this.loadRouteDetail(options.id);
    }
    if (options.lat && options.lng) {
      this.setData({
        latitude: parseFloat(options.lat),
        longitude: parseFloat(options.lng)
      });
    }
  },

  // 加载路线详情
  async loadRouteDetail(id) {
    this.setData({ loading: true });
    wx.showLoading({ title: '加载中...' });

    try {
      const res = await api.getRouteDetail(id);
      const route = res.data;

      // 处理 markers
      const markers = [{
        id: 0,
        latitude: route.start_lat,
        longitude: route.start_lng,
        width: 32,
        height: 32,
        iconPath: '/images/start-point.png',
        title: '起点'
      }];

      if (route.end_lat && route.end_lng) {
        markers.push({
          id: 1,
          latitude: route.end_lat,
          longitude: route.end_lng,
          width: 32,
          height: 32,
          iconPath: '/images/end-point.png',
          title: '终点'
        });
      }

      this.setData({
        route,
        markers,
        loading: false
      });
      wx.hideLoading();

      // 加载 GPX 轨迹
      this.loadGPX(id);
    } catch (err) {
      this.setData({ loading: false });
      wx.hideLoading();
      wx.showToast({ title: '加载失败', icon: 'none' });
    }
  },

  // 加载 GPX 轨迹
  async loadGPX(id) {
    try {
      const res = await api.getRouteGPX(id);
      const gpxString = res.data;

      if (gpxString) {
        const points = gpx.parseGPX(gpxString);
        const polyline = [{
          points: gpx.pointsToPolyline(points),
          color: '#FF6B35',
          width: 4,
          dottedLine: false,
          arrowIconPath: '/images/arrow.png',
          borderColor: '#FF6B35',
          borderWidth: 2
        }];

        this.setData({
          gpxPoints: points,
          polyline
        });
      }
    } catch (err) {
      console.log('GPX加载失败', err);
    }
  },

  // 切换GPX轨迹显示
  toggleGPX() {
    this.setData({ showGPX: !this.data.showGPX });
  },

  // 调起微信导航
  openNavigation() {
    const { route } = this.data;
    if (!route) return;

    wx.openLocation({
      latitude: route.start_lat,
      longitude: route.start_lng,
      name: route.name,
      address: route.description || route.name,
      scale: 15
    });
  },

  // 分享路线
  onShareAppMessage() {
    const { route } = this.data;
    return {
      title: route ? `${route.name} - 热气球` : '热气球路线',
      path: `/pages/route-detail/route-detail?id=${this.data.id}`,
      imageUrl: route?.cover_image || ''
    };
  },

  // 地图视野变化，确保轨迹可见
  onMapReady() {
    if (this.data.gpxPoints.length > 0) {
      this.includePoints();
    }
  },

  // 将所有点包含在视野内
  includePoints() {
    const map = wx.createMapContext('routeMap');
    map.includePoints({
      points: this.data.markers,
      padding: [80, 80, 80, 80]
    });
  },

  // 收藏路线
  async toggleFavorite() {
    const { route } = this.data;
    if (!route) return;

    try {
      // 调用收藏API
      wx.showToast({
        title: route.is_favorite ? '已取消收藏' : '已收藏',
        icon: 'success'
      });
      this.setData({
        'route.is_favorite': !route.is_favorite
      });
    } catch (err) {
      wx.showToast({ title: '操作失败', icon: 'none' });
    }
  }
});
