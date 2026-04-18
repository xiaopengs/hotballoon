App({
  globalData: {
    userInfo: null,
    location: null,
    apiBase: 'https://thinkspc.fun/api'
  },

  onLaunch() {
    // 检查更新
    const updateManager = wx.getUpdateManager();
    updateManager.onUpdateReady(() => {
      wx.showModal({
        title: '更新提示',
        content: '新版本已准备好，是否重启应用？',
        success: (res) => {
          if (res.confirm) updateManager.applyUpdate();
        }
      });
    });
  },

  onShow() {
    // 初始化位置
  }
});
