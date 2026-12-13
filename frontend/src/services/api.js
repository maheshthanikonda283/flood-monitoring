const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

export function getAuthToken() {
  return localStorage.getItem('fg_token');
}

export function setAuthSession(token, user) {
  localStorage.setItem('fg_token', token);
  localStorage.setItem('fg_user', JSON.stringify(user));
}

export function clearAuthSession() {
  localStorage.removeItem('fg_token');
  localStorage.removeItem('fg_user');
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem('fg_user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

async function request(path, options = {}) {
  const token = getAuthToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  health: () => request('/api/health'),
  login: (email, password) =>
    request('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (full_name, email, password) =>
    request('/api/auth/register', { method: 'POST', body: JSON.stringify({ full_name, email, password }) }),
  getLocations: (params = '') => request(`/api/locations${params}`),
  getLocationDetail: (id) => request(`/api/locations/${id}`),
  getWeather: (locationId, refresh = false) =>
    request(`/api/weather/${locationId}?refresh=${refresh}`),
  getSensors: () => request('/api/sensors'),
  getSensorDetail: (id) => request(`/api/sensors/${id}`),
  controlSensor: (id, payload) =>
    request(`/api/sensors/${id}/control`, { method: 'POST', body: JSON.stringify(payload) }),
  simulateTick: () => request('/api/sensors/simulate-tick', { method: 'POST' }),
  getPredictions: (limit = 50) => request(`/api/predictions?limit=${limit}`),
  getLocationPredictions: (id) => request(`/api/predictions/${id}`),
  runPredictions: (payload = {}) =>
    request('/api/predictions/run', { method: 'POST', body: JSON.stringify(payload) }),
  getAlerts: (status = '') => request(`/api/alerts${status ? `?status=${status}` : ''}`),
  createAlert: (payload) =>
    request('/api/alerts', { method: 'POST', body: JSON.stringify(payload) }),
  acknowledgeAlert: (id) => request(`/api/alerts/${id}/acknowledge`, { method: 'PATCH' }),
  getRainfallAnalytics: (locationId = '') =>
    request(`/api/analytics/rainfall${locationId ? `?location_id=${locationId}` : ''}`),
  getWaterLevelAnalytics: (stationId = '') =>
    request(`/api/analytics/water-levels${stationId ? `?station_id=${stationId}` : ''}`),
  getHistoricalFloods: (state = '') =>
    request(`/api/analytics/historical-floods${state ? `?state=${encodeURIComponent(state)}` : ''}`),
  getModelPerformance: () => request('/api/model/performance'),
  get10YearProjections: (scenario = 'ssp2_45', locationId = '') =>
    request(`/api/projections/10-year?scenario=${encodeURIComponent(scenario)}${locationId ? `&location_id=${locationId}` : ''}`),
  retrainModels: () => request('/api/model/retrain', { method: 'POST' }),
  getMapRiskZones: (params = '') => request(`/api/map/risk-zones${params}`),
  getAuditLogs: () => request('/api/admin/audit-logs'),
  getSystemSettings: () => request('/api/admin/settings'),
};
