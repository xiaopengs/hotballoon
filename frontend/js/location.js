// Location module - GPS positioning (Android-friendly)

const LocationModule = {
  currentPosition: null,
  watchId: null,

  // Get current position using browser Geolocation API
  getCurrentPosition() {
    return new Promise((resolve, reject) => {
      if (!navigator.geolocation) {
        reject(new Error('浏览器不支持定位功能'));
        return;
      }

      // Android Chrome requires HTTPS or localhost for geolocation
      // Force high-accuracy GPS on mobile
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          this.currentPosition = {
            lat: pos.coords.latitude,
            lng: pos.coords.longitude,
          };
          resolve(this.currentPosition);
        },
        (err) => {
          let msg = '定位失败';
          switch (err.code) {
            case err.PERMISSION_DENIED:
              msg = '定位权限被拒绝，请在浏览器设置中开启位置权限';
              break;
            case err.POSITION_UNAVAILABLE:
              msg = '无法获取位置，请检查GPS是否开启';
              break;
            case err.TIMEOUT:
              msg = '定位超时，请重试或检查网络';
              break;
            default:
              msg = '定位失败: ' + err.message;
          }
          reject(new Error(msg));
        },
        {
          enableHighAccuracy: true,   // 启用 GPS 精度（移动端关键）
          timeout: 15000,
          maximumAge: 30000,         // 允许30秒内的缓存位置
        }
      );
    });
  },

  // Watch position for continuous tracking
  watchPosition(callback, errorCallback) {
    if (!navigator.geolocation) {
      errorCallback && errorCallback(new Error('浏览器不支持定位'));
      return null;
    }

    this.watchId = navigator.geolocation.watchPosition(
      (pos) => {
        this.currentPosition = {
          lat: pos.coords.latitude,
          lng: pos.coords.longitude,
        };
        callback && callback(this.currentPosition);
      },
      (err) => {
        let msg = '定位失败';
        switch (err.code) {
          case err.PERMISSION_DENIED:
            msg = '定位权限被拒绝';
            break;
          case err.POSITION_UNAVAILABLE:
            msg = '无法获取位置';
            break;
          case err.TIMEOUT:
            msg = '定位超时';
            break;
        }
        errorCallback && errorCallback(new Error(msg));
      },
      { enableHighAccuracy: true }
    );
    return this.watchId;
  },

  clearWatch() {
    if (this.watchId !== null) {
      navigator.geolocation.clearWatch(this.watchId);
      this.watchId = null;
    }
  },
};

window.LocationModule = LocationModule;
