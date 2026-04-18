const api = require('../../utils/api.js');
const location = require('../../utils/location.js');

Page({
  data: {
    latitude: 39.908823,
    longitude: 116.397470,
    markers: [],
    routes: [],
    selectedType: '',
    typeList: [
      { key: '', name: '全部' },
      { key: 'cycling', name: '骑行' },
      { key: 'hiking', name: '徒步' }
    ],
    routeTypes: {
      cycling: { color: '#1565C0', name: '骑行' },
      hiking: { color: '#2E7D32', name: '徒步' }
    },
    showRoutePanel: false,
    currentRoute: null,
    locationLoading: false,
    scale: 14
  },

  onLoad() {
    this.initLocation();
  },

  onShow() {
    // 每次显示页面时刷新位置
  },

  // 初始化定位
  async initLocation() {
    this.setData({ locationLoading: true });
    try {
      const loc = await location.getCurrentLocation();
      this.setData({
        latitude: loc.lat,
        longitude: loc.lng,
        locationLoading: false
      });
      wx.setStorageSync('lastLocation', loc);
      this.loadNearbyRoutes(loc.lat, loc.lng);
    } catch (err) {
      this.setData({ locationLoading: false });
      // 使用默认位置
      this.loadNearbyRoutes(this.data.latitude, this.data.longitude);
    }
  },

  // 加载附近路线
  async loadNearbyRoutes(lat, lng, type = '') {
    wx.showLoading({ title: '加载中...' });
    try {
      const res = await api.searchNearby(lat, lng, 10000, type, 50);
      const routes = res.data || [];
      
      // 转换 markers
      const markers = routes.map((route, index) => ({
        id: route.id,
        latitude: route.start_lat || route.centroid_lat || lat,
        longitude: route.start_lng || route.centroid_lng || lng,
        width: 36,
        height: 36,
        iconPath: route.type === 'cycling' 
          ? '/images/marker-cycling.png' 
          : '/images/marker-hiking.png',
        callout: {
          content: route.name,
          color: '#333',
          fontSize: 12,
          borderRadius: 8,
          padding: 6,
          display: 'ALWAYS',
          bgColor: '#fff'
        }
      }));

      this.setData({ routes, markers });
      wx.hideLoading();
    } catch (err) {
      wx.hideLoading();
      wx.showToast({ title: '加载失败', icon: 'none' });
    }
  },

  // 类型筛选
  onTypeChange(e) {
    const type = e.currentTarget.dataset.type;
    this.setData({ selectedType: type });
    this.loadNearbyRoutes(
      this.data.latitude, 
      this.data.longitude, 
      type
    );
  },

  // 地图点击
  onMapTap(e) {
    this.setData({ showRoutePanel: false });
  },

  // 标记点击
  onMarkerTap(e) {
    const markerId = e.detail.markerId;
    const route = this.data.routes.find(r => r.id === markerId);
    if (route) {
      this.showRouteDetail(route);
    }
  },

  // 显示路线详情
  showRouteDetail(route) {
    this.setData({
      currentRoute: route,
      showRoutePanel: true
    });
  },

  // 关闭面板
  onClosePanel() {
    this.setData({ showRoutePanel: false });
  },

  // 跳转到详情页
  goToDetail(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({
      url: `/pages/route-detail/route-detail?id=${id}`
    });
  },

  // 跳转到附近列表
  goToNearby() {
    const { latitude: lat, longitude: lng } = this.data;
    wx.navigateTo({
      url: `/pages/nearby/nearby?lat=${lat}&lng=${lng}`
    });
  },

  // 重新定位
  onRelocate() {
    this.initLocation();
  },

  // 路线卡片点击
  onRouteCardTap(e) {
    const route = e.detail || e.currentTarget.dataset.route;
    if (route) {
      this.goToDetail({ currentTarget: { dataset: { id: route.id } } });
    }
  },

  // 地图视野变化
  onMapChange(e) {
    // 可以在这里监听视野变化，动态加载路线
  }
});
