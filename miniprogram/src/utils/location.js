/**
 * 定位封装
 * 使用腾讯地图逆地址解析
 */
const QQMapWX = require('./qqmap-wx-jssdk.min.js');

// 初始化腾讯地图
const qqmapsdk = new QQMapWX({
  key: 'YOUR_TENCENT_MAP_KEY' // 需要在微信公众平台配置
});

/**
 * 获取当前位置
 * @returns {Promise<{lat: number, lng: number, address: string}>}
 */
const getCurrentLocation = () => {
  return new Promise((resolve, reject) => {
    wx.getLocation({
      type: 'gcj02',
      success: (res) => {
        const { latitude: lat, longitude: lng } = res;
        // 逆地址解析获取地址
        qqmapsdk.reverseGeocoder({
          location: { lat, lng },
          success: (addressRes) => {
            resolve({
              lat,
              lng,
              address: addressRes.result.address || '',
              city: addressRes.result.ad_info.city || ''
            });
          },
          fail: () => {
            resolve({ lat, lng, address: '', city: '' });
          }
        });
      },
      fail: (err) => {
        if (err.errMsg.includes('auth deny')) {
          wx.showModal({
            title: '提示',
            content: '需要获取您的位置信息，请在设置中开启',
            confirmText: '去设置',
            success: (res) => {
              if (res.confirm) wx.openSetting();
            }
          });
        }
        reject(err);
      }
    });
  });
};

/**
 * 计算两点之间的距离（米）
 * 使用小程序内置方法
 */
const calculateDistance = (lat1, lng1, lat2, lng2) => {
  return new Promise((resolve) => {
    const plugin = requirePlugin('route-planner');
    // 使用微信小程序 distance API
    wx.getDistance({
      from: { latitude: lat1, longitude: lng1 },
      to: { latitude: lat2, longitude: lng2 },
      success: (res) => resolve(res.distance),
      fail: () => {
        // 降级：使用 Haversine 公式
        resolve(haversineDistance(lat1, lng1, lat2, lng2));
      }
    });
  });
};

/**
 * Haversine公式计算两点距离
 */
const haversineDistance = (lat1, lng1, lat2, lng2) => {
  const R = 6371000; // 地球半径（米）
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLng = (lng2 - lng1) * Math.PI / 180;
  const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
    Math.sin(dLng / 2) * Math.sin(dLng / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c;
};

module.exports = {
  getCurrentLocation,
  calculateDistance,
  qqmapsdk
};
