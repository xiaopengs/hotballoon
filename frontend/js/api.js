// API module - communication with backend

const API_BASE = '/api';

async function apiGet(path) {
  const res = await fetch(API_BASE + path);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

async function apiPost(path, data) {
  const res = await fetch(API_BASE + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

async function apiUploadMultipart(path, formData) {
  const res = await fetch(API_BASE + path, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

const HotBalloonAPI = {
  healthCheck() {
    return apiGet('/health');
  },

  searchNearby(lat, lng, radius = 3000, type = null, limit = 20) {
    let url = `/routes/nearby?lat=${lat}&lng=${lng}&radius=${radius}&limit=${limit}`;
    if (type) url += `&type=${type}`;
    return apiGet(url);
  },

  getRoute(id) {
    return apiGet(`/routes/${id}`);
  },

  getRouteGPX(id) {
    return apiGet(`/routes/${id}/gpx`);
  },

  getTypeStats() {
    return apiGet('/routes/types');
  },

  uploadGPX(formData) {
    return apiUploadMultipart('/routes/upload', formData);
  },
};

window.HotBalloonAPI = HotBalloonAPI;
