import { realtimeFallback } from './realtimeFallback';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';
let usingFallbackMode = false;

export function isStandaloneRealtimeMode() {
  return usingFallbackMode;
}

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

async function request(path, options = {}, fallbackFn = null) {
  const token = getAuthToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });

    const contentType = res.headers.get('content-type') || '';
    if (!contentType.includes('application/json')) {
      // Static host (e.g. Vercel SPA rewrite returning index.html) -> switch to live Open-Meteo client engine
      if (fallbackFn) {
        usingFallbackMode = true;
        return fallbackFn();
      }
      throw new Error(`Unexpected non-JSON response from ${path}`);
    }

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
    usingFallbackMode = false;
    return res.json();
  } catch (err) {
    if (fallbackFn && (err instanceof TypeError || err.message?.includes('non-JSON'))) {
      usingFallbackMode = true;
      return fallbackFn();
    }
    throw err;
  }
}

export const api = {
  health: () => request('/api/health', {}, () => realtimeFallback.health()),
  login: (email, password) =>
    request('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }, () => realtimeFallback.login(email)),
  register: (full_name, email, password) =>
    request('/api/auth/register', { method: 'POST', body: JSON.stringify({ full_name, email, password }) }, () => realtimeFallback.register(full_name, email)),
  getLocations: (params = '') => request(`/api/locations${params}`, {}, () => realtimeFallback.getLocations()),
  getLocationDetail: (id) => request(`/api/locations/${id}`, {}, () => realtimeFallback.getLocationDetail(id)),
  getWeather: (locationId, refresh = false) =>
    request(`/api/weather/${locationId}?refresh=${refresh}`, {}, () => realtimeFallback.getWeather(locationId, refresh)),
  getSensors: () => request('/api/sensors', {}, () => realtimeFallback.getSensors()),
  getSensorDetail: (id) => request(`/api/sensors/${id}`, {}, () => realtimeFallback.getLocationDetail(id)),
  controlSensor: (id, payload) =>
    request(`/api/sensors/${id}/control`, { method: 'POST', body: JSON.stringify(payload) }, () => realtimeFallback.controlSensor(id, payload)),
  simulateTick: () => request('/api/sensors/simulate-tick', { method: 'POST' }, () => realtimeFallback.simulateTick()),
  getPredictions: (limit = 50) => request(`/api/predictions?limit=${limit}`, {}, () => realtimeFallback.getPredictions()),
  getLocationPredictions: (id) => request(`/api/predictions/${id}`, {}, () => realtimeFallback.getLocationPredictions(id)),
  runPredictions: (payload = {}) =>
    request('/api/predictions/run', { method: 'POST', body: JSON.stringify(payload) }, () => realtimeFallback.runPredictions(payload)),
  getAlerts: (status = '') => request(`/api/alerts${status ? `?status=${status}` : ''}`, {}, () => realtimeFallback.getAlerts(status)),
  createAlert: (payload) =>
    request('/api/alerts', { method: 'POST', body: JSON.stringify(payload) }),
  acknowledgeAlert: (id) => request(`/api/alerts/${id}/acknowledge`, { method: 'PATCH' }, () => realtimeFallback.acknowledgeAlert(id)),
  getRainfallAnalytics: (locationId = '') =>
    request(`/api/analytics/rainfall${locationId ? `?location_id=${locationId}` : ''}`, {}, () => realtimeFallback.getRainfallAnalytics(locationId)),
  getWaterLevelAnalytics: (stationId = '') =>
    request(`/api/analytics/water-levels${stationId ? `?station_id=${stationId}` : ''}`, {}, () => realtimeFallback.getWaterLevelAnalytics()),
  getHistoricalFloods: (state = '') =>
    request(`/api/analytics/historical-floods${state ? `?state=${encodeURIComponent(state)}` : ''}`, {}, () => realtimeFallback.getHistoricalFloods(state)),
  getModelPerformance: () => request('/api/model/performance', {}, () => realtimeFallback.getModelPerformance()),
  get10YearProjections: (scenario = 'ssp2_45', locationId = '') =>
    request(
      `/api/projections/10-year?scenario=${encodeURIComponent(scenario)}${locationId ? `&location_id=${locationId}` : ''}`,
      {},
      () => realtimeFallback.get10YearProjections(scenario, locationId)
    ),
  retrainModels: () => request('/api/model/retrain', { method: 'POST' }),
  getMapRiskZones: (params = '') => request(`/api/map/risk-zones${params}`, {}, () => realtimeFallback.getMapRiskZones(params)),
  getAuditLogs: () => request('/api/admin/audit-logs', {}, () => realtimeFallback.getAuditLogs()),
  getSystemSettings: () => request('/api/admin/settings', {}, () => realtimeFallback.getSystemSettings()),
};
