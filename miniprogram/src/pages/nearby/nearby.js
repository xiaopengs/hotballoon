const api = require('../../utils/api.js');
const location = require('../../utils/location.js');

Page({
  data: {
    routes: [],
    allRoutes: [],
    latitude: 39.908823,
    longitude: 116.397470,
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
    loading: true,
    searchKey: '',
    sortBy: 'distance' // distance | difficulty | time
  },

  onLoad(options) {
    if (options.lat && options.lng) {
      this.setData({
        latitude: parseFloat(options.lat),
        longitude: parseFloat(options.lng)
      });
    }
    this.loadRoutes();
  },

  onShow() {
    // 刷新数据
  },

  // 加载路线列表
  async loadRoutes() {
    this.setData({ loading: true });
    wx.showLoading({ title: '加载中...' });

    try {
      const { latitude: lat, longitude: lng, selectedType } = this.data;
      const res = await api.searchNearby(lat, lng, 50000, selectedType, 100);
      let routes = res.data || [];

      // 计算距离并排序
      routes = routes.map(route => {
        const routeLat = route.centroid_lat || route.start_lat;
        const routeLng = route.centroid_lng || route.start_lng;
        const dist = this.calculateDistance(lat, lng, routeLat, routeLng);
        return { ...route, distance_km: dist };
      });

      // 按距离排序
      routes.sort((a, b) => a.distance_km - b.distance_km);

      this.setData({
        routes,
        allRoutes: routes,
        loading: false
      });
      wx.hideLoading();
    } catch (err) {
      this.setData({ loading: false });
      wx.hideLoading();
      wx.showToast({ title: '加载失败', icon: 'none' });
    }
  },

  // 计算两点距离（米）
  calculateDistance(lat1, lng1, lat2, lng2) {
    const R = 6371000;
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLng = (lng2 - lng1) * Math.PI / 180;
    const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
      Math.sin(dLng / 2) * Math.sin(dLng / 2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return R * c;
  },

  // 类型筛选
  onTypeChange(e) {
    const type = e.currentTarget.dataset.type;
    this.setData({ selectedType: type });
    this.loadRoutes();
  },

  // 搜索
  onSearch(e) {
    const key = e.detail.value || '';
    this.setData({ searchKey: key });
    this.filterRoutes();
  },

  // 搜索确认
  onSearchConfirm(e) {
    this.onSearch(e);
  },

  // 筛选路线
  filterRoutes() {
    const { allRoutes, searchKey } = this.data;
    if (!searchKey) {
      this.setData({ routes: allRoutes });
      return;
    }

    const filtered = allRoutes.filter(route =>
      route.name.includes(searchKey) ||
      (route.description && route.description.includes(searchKey))
    );
    this.setData({ routes: filtered });
  },

  // 排序方式切换
  onSortChange(e) {
    const sortBy = e.currentTarget.dataset.sort;
    this.setData({ sortBy });

    const { routes } = this.data;
    if (sortBy === 'distance') {
      routes.sort((a, b) => a.distance_km - b.distance_km);
    } else if (sortBy === 'difficulty') {
      routes.sort((a, b) => (a.difficulty || 0) - (b.difficulty || 0));
    } else if (sortBy === 'time') {
      routes.sort((a, b) => (a.estimated_time || '').localeCompare(b.estimated_time || ''));
    }

    this.setData({ routes: [...routes] });
  },

  // 跳转详情
  goToDetail(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({
      url: `/pages/route-detail/route-detail?id=${id}&lat=${this.data.latitude}&lng=${this.data.longitude}`
    });
  },

  // 下拉刷新
  onPullDownRefresh() {
    this.loadRoutes().finally(() => {
      wx.stopPullDownRefresh();
    });
  },

  // 滚动到底部加载更多
  onReachBottom() {
    // 可以实现分页加载
  }
});
