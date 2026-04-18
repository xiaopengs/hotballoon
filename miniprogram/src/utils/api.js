/**
 * API 封装
 * 后端地址：https://thinkspc.fun/api/
 */
const app = getApp();

const request = (options) => {
  return new Promise((resolve, reject) => {
    const token = wx.getStorageSync('token') || '';
    wx.request({
      url: `${app.globalData.apiBase}${options.url}`,
      method: options.method || 'GET',
      data: options.data || {},
      header: {
        'Content-Type': 'application/json',
        'Authorization': token ? `Bearer ${token}` : ''
      },
      success: (res) => {
        if (res.statusCode === 200) {
          resolve(res.data);
        } else if (res.statusCode === 401) {
          wx.showToast({ title: '请先登录', icon: 'none' });
          reject(res);
        } else {
          wx.showToast({ title: res.data.message || '请求失败', icon: 'none' });
          reject(res);
        }
      },
      fail: (err) => {
        wx.showToast({ title: '网络错误', icon: 'none' });
        reject(err);
      }
    });
  });
};

/**
 * 搜索附近路线
 * @param {number} lat 纬度
 * @param {number} lng 经度
 * @param {number} radius 搜索半径（米）
 * @param {string} type 路线类型：cycling/hiking
 * @param {number} limit 返回数量
 */
const searchNearby = (lat, lng, radius = 5000, type = '', limit = 20) => {
  const data = { lat, lng, radius, limit };
  if (type) data.type = type;
  return request({
    url: '/routes/nearby',
    method: 'GET',
    data
  });
};

/**
 * 获取路线详情
 * @param {string} id 路线ID
 */
const getRouteDetail = (id) => {
  return request({
    url: `/routes/${id}`,
    method: 'GET'
  });
};

/**
 * 获取路线GPX轨迹
 * @param {string} id 路线ID
 */
const getRouteGPX = (id) => {
  return request({
    url: `/routes/${id}/gpx`,
    method: 'GET'
  });
};

/**
 * 获取路线列表（附近页面用）
 */
const getRouteList = (lat, lng, type = '', limit = 20) => {
  return searchNearby(lat, lng, 50000, type, limit);
};

module.exports = {
  searchNearby,
  getRouteDetail,
  getRouteGPX,
  getRouteList
};
