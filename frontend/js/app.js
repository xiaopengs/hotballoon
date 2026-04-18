// Main app logic

const App = {
  currentPosition: null,
  currentRoutes: [],
  selectedRoute: null,

  async init() {
    // Initialize map with default center (Beijing)
    await MapModule.init([116.397428, 39.90923]);

    // Set up event listeners first
    this.bindEvents();

    // Try to get user location, wait for result
    await this.tryLocate();

    // Search nearby routes (uses currentPosition if available, falls back to default)
    await this.searchNearby();
  },

  bindEvents() {
    // Locate button
    document.getElementById('btn-locate').addEventListener('click', () => {
      this.tryLocate(true);
    });

    // Upload button
    document.getElementById('btn-upload').addEventListener('click', () => {
      this.openUploadModal();
    });

    // Radius selector
    document.getElementById('radius-select').addEventListener('change', () => {
      this.searchNearby();
    });

    // Modal close
    document.getElementById('modal-close').addEventListener('click', () => {
      this.closeRouteModal();
    });

    document.getElementById('upload-close').addEventListener('click', () => {
      this.closeUploadModal();
    });

    // Click outside modal to close
    document.getElementById('route-modal').addEventListener('click', (e) => {
      if (e.target.id === 'route-modal') this.closeRouteModal();
    });

    document.getElementById('upload-modal').addEventListener('click', (e) => {
      if (e.target.id === 'upload-modal') this.closeUploadModal();
    });

    // Upload form
    document.getElementById('upload-form').addEventListener('submit', (e) => {
      e.preventDefault();
      this.handleUpload();
    });
  },

  async tryLocate(showMessage = false) {
    try {
      const pos = await LocationModule.getCurrentPosition();
      this.currentPosition = pos;
      MapModule.setCenter(pos.lat, pos.lng, 14);
      this.showToast(`已定位：${pos.lat.toFixed(4)}, ${pos.lng.toFixed(4)}`);
    } catch (err) {
      if (showMessage) {
        this.showToast(err.message);
      }
    }
  },

  async searchNearby() {
    const lat = this.currentPosition ? this.currentPosition.lat : 39.9;
    const lng = this.currentPosition ? this.currentPosition.lng : 116.4;
    const radius = parseInt(document.getElementById('radius-select').value);

    const listEl = document.getElementById('route-list');
    listEl.innerHTML = '<div class="loading-spinner">搜索中...</div>';

    try {
      const res = await HotBalloonAPI.searchNearby(lat, lng, radius);
      this.currentRoutes = res.data.routes;

      this.renderRouteList(this.currentRoutes);
      this.updateMapMarkers(this.currentRoutes, lat, lng);
    } catch (err) {
      console.error('Search failed:', err);
      listEl.innerHTML = '<div class="empty-state">加载失败，请重试</div>';
    }
  },

  renderRouteList(routes) {
    const listEl = document.getElementById('route-list');

    if (!routes || routes.length === 0) {
      listEl.innerHTML = '<div class="empty-state">附近没有找到路线</div>';
      return;
    }

    listEl.innerHTML = routes.map(route => `
      <div class="route-item${this.selectedRoute && this.selectedRoute.id === route.id ? ' route-item-selected' : ''}" data-id="${route.id}">
        <div class="route-name">
          <span>${route.name}</span>
          <span class="route-dist">${route.dist_km.toFixed(1)}km</span>
        </div>
        <div class="route-meta">
          <span class="route-badge badge-${route.type === 'cycling' ? 'cycling' : 'hiking'}">${route.type === 'cycling' ? '🚴骑行' : '🚶徒步'}</span>
          <span>${route.distance_km}km</span>
          ${route.elevation_gain_m ? `<span>⬆${route.elevation_gain_m}m</span>` : ''}
          ${route.difficulty ? `<span class="route-badge badge-${route.difficulty === '简单' ? 'simple' : route.difficulty === '中等' ? 'medium' : 'hard'}">${route.difficulty}</span>` : ''}
        </div>
      </div>
    `).join('');

    // Bind click events
    listEl.querySelectorAll('.route-item').forEach(item => {
      item.addEventListener('click', () => {
        const id = parseInt(item.dataset.id);
        this.showRouteDetail(id);
      });
    });
  },

  updateMapMarkers(routes, userLat, userLng) {
    MapModule.clearMarkers();
    MapModule.clearRoutes();

    // Add user marker
    MapModule.addMarker(userLng, userLat, '我的位置', this.createUserMarker());

    // Add route markers at their actual start positions (from API lat/lng)
    routes.forEach(route => {
      if (route.lat && route.lng) {
        route._lat = route.lat;
        route._lng = route.lng;
      }
    });

    MapModule.addRouteMarkers(routes);
  },

  createUserMarker() {
    // Red pulsing dot for current location (like standard map apps)
    return new AMap.DivIcon({
      html: `<div style="
        width:20px;height:20px;
        background:#e53935;
        border-radius:50%;
        border:3px solid #fff;
        box-shadow:0 0 0 8px rgba(229,57,53,0.25), 0 2px 6px rgba(0,0,0,0.3);
        position:relative;
      ">
        <div style="
          position:absolute;top:50%;left:50%;
          width:8px;height:8px;
          background:#fff;border-radius:50%;
          transform:translate(-50%,-50%);
        "></div>
      </div>`,
      size: new AMap.Size(20, 20),
      imageSize: new AMap.Size(20, 20),
    });
  },

  async showRouteDetail(id) {
    const modal = document.getElementById('route-modal');
    const body = document.getElementById('modal-body');
    const nameEl = document.getElementById('modal-route-name');

    modal.classList.remove('hidden');
    body.innerHTML = '<div class="loading-spinner">加载中...</div>';

    try {
      const res = await HotBalloonAPI.getRoute(id);
      const route = res.data;
      this.selectedRoute = route;
      nameEl.textContent = route.name;

      body.innerHTML = `
        <div class="route-detail">
          <div class="detail-row"><span class="detail-label">类型</span><span class="detail-value">${route.type === 'cycling' ? '🚴 骑行' : '🚶 徒步'}</span></div>
          <div class="detail-row"><span class="detail-label">难度</span><span class="detail-value">${route.difficulty || '-'}</span></div>
          <div class="detail-row"><span class="detail-label">距离</span><span class="detail-value">${route.distance_km || '-'} km</span></div>
          <div class="detail-row"><span class="detail-label">爬升</span><span class="detail-value">${route.elevation_gain_m ? route.elevation_gain_m + ' m' : '-'}</span></div>
          <div class="detail-row"><span class="detail-label">预计时长</span><span class="detail-value">${route.duration_min ? route.duration_min + ' 分钟' : '-'}</span></div>
          <div class="detail-row"><span class="detail-label">标签</span><span class="detail-value">${route.tags || '-'}</span></div>
          <div class="detail-row"><span class="detail-label">来源</span><span class="detail-value">${route.source === 'crawl' ? '爬取' : '用户上传'}</span></div>
        </div>
      `;

      // Re-render list to highlight selected item
      this.renderRouteList(this.currentRoutes);

      // Try to load GPX and draw on map
      this.loadAndDrawGPX(id);
    } catch (err) {
      body.innerHTML = '<div class="empty-state">加载失败</div>';
      console.error(err);
    }
  },

  async loadAndDrawGPX(routeId) {
    try {
      const res = await HotBalloonAPI.getRouteGPX(routeId);
      if (res.data && res.data.gpx) {
        // Clear previous route overlay, then draw new one
        MapModule.clearRoutes();
        MapModule.drawGPX(res.data.gpx);
      }
    } catch (err) {
      console.warn('Could not load GPX:', err);
    }
  },

  closeRouteModal() {
    document.getElementById('route-modal').classList.add('hidden');
    this.selectedRoute = null;
  },

  openUploadModal() {
    document.getElementById('upload-modal').classList.remove('hidden');
  },

  closeUploadModal() {
    document.getElementById('upload-modal').classList.add('hidden');
    document.getElementById('upload-form').reset();
    document.getElementById('upload-status').textContent = '';
  },

  async handleUpload() {
    const fileInput = document.getElementById('gpx-file');
    const nameInput = document.getElementById('route-name');
    const typeSelect = document.getElementById('route-type');
    const difficultySelect = document.getElementById('route-difficulty');
    const tagsInput = document.getElementById('route-tags');
    const statusEl = document.getElementById('upload-status');
    const submitBtn = document.querySelector('#upload-form button[type="submit"]');

    if (!fileInput.files[0]) {
      statusEl.textContent = '请选择GPX文件';
      statusEl.style.color = '#c62828';
      return;
    }

    submitBtn.disabled = true;
    statusEl.textContent = '上传中...';
    statusEl.style.color = '#666';

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    if (nameInput.value) formData.append('name', nameInput.value);
    if (typeSelect.value) formData.append('type', typeSelect.value);
    if (difficultySelect.value) formData.append('difficulty', difficultySelect.value);
    if (tagsInput.value) formData.append('tags', tagsInput.value);

    try {
      const res = await HotBalloonAPI.uploadGPX(formData);
      statusEl.textContent = `✅ 上传成功！路线ID: ${res.data.id}`;
      statusEl.style.color = '#2e7d32';

      setTimeout(() => {
        this.closeUploadModal();
        this.searchNearby();
      }, 1500);
    } catch (err) {
      statusEl.textContent = '上传失败: ' + err.message;
      statusEl.style.color = '#c62828';
    } finally {
      submitBtn.disabled = false;
    }
  },

  showToast(message) {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.classList.remove('hidden');
    setTimeout(() => {
      toast.classList.add('hidden');
    }, 3000);
  },
};

window.App = App;

// Start app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
  App.init();
});
