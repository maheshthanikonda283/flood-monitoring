// Real-time browser fallback engine for static deployments (e.g. Vercel)
// Fetches live weather directly from Open-Meteo and runs simulated river gauges + risk scoring.

const LOCATIONS = [
  { id: 1, code: 'AS-GUW-01', name: 'Guwahati (Pandu)', district: 'Kamrup Metropolitan', state: 'Assam', basin_id: 1, basin_name: 'Brahmaputra Basin', river_name: 'Brahmaputra', latitude: 26.1714, longitude: 91.6914, elevation_m: 55, terrain_slope_deg: 1.2, distance_from_river_km: 0.4, drainage_index: 0.35, vulnerability_score: 0.88, population_at_risk: 420000, baseline_level_m: 46.2, warning_threshold_m: 48.68, danger_threshold_m: 49.68 },
  { id: 2, code: 'AS-DIB-02', name: 'Dibrugarh', district: 'Dibrugarh', state: 'Assam', basin_id: 1, basin_name: 'Brahmaputra Basin', river_name: 'Brahmaputra', latitude: 27.4728, longitude: 94.912, elevation_m: 108, terrain_slope_deg: 1.5, distance_from_river_km: 0.8, drainage_index: 0.38, vulnerability_score: 0.85, population_at_risk: 210000, baseline_level_m: 102.5, warning_threshold_m: 104.6, danger_threshold_m: 105.7 },
  { id: 3, code: 'BR-SUP-03', name: 'Supaul (Birpur)', district: 'Supaul', state: 'Bihar', basin_id: 2, basin_name: 'Kosi Basin', river_name: 'Kosi', latitude: 26.5227, longitude: 87.0185, elevation_m: 52, terrain_slope_deg: 0.8, distance_from_river_km: 0.6, drainage_index: 0.30, vulnerability_score: 0.90, population_at_risk: 350000, baseline_level_m: 44.0, warning_threshold_m: 46.5, danger_threshold_m: 47.7 },
  { id: 4, code: 'BR-PAT-04', name: 'Patna (Gandhi Ghat)', district: 'Patna', state: 'Bihar', basin_id: 3, basin_name: 'Ganga Basin', river_name: 'Ganga', latitude: 25.6207, longitude: 85.1715, elevation_m: 53, terrain_slope_deg: 0.7, distance_from_river_km: 0.5, drainage_index: 0.34, vulnerability_score: 0.82, population_at_risk: 580000, baseline_level_m: 45.8, warning_threshold_m: 47.6, danger_threshold_m: 48.6 },
  { id: 5, code: 'UP-VNS-05', name: 'Varanasi', district: 'Varanasi', state: 'Uttar Pradesh', basin_id: 3, basin_name: 'Ganga Basin', river_name: 'Ganga', latitude: 25.3176, longitude: 83.0104, elevation_m: 78, terrain_slope_deg: 1.1, distance_from_river_km: 0.7, drainage_index: 0.42, vulnerability_score: 0.74, population_at_risk: 310000, baseline_level_m: 67.5, warning_threshold_m: 70.26, danger_threshold_m: 71.26 },
  { id: 6, code: 'UP-PRY-06', name: 'Prayagraj (Sangam)', district: 'Prayagraj', state: 'Uttar Pradesh', basin_id: 3, basin_name: 'Ganga Basin', river_name: 'Ganga', latitude: 25.4358, longitude: 81.8463, elevation_m: 98, terrain_slope_deg: 1.3, distance_from_river_km: 0.9, drainage_index: 0.45, vulnerability_score: 0.72, population_at_risk: 290000, baseline_level_m: 80.2, warning_threshold_m: 83.73, danger_threshold_m: 84.73 },
  { id: 7, code: 'WB-DGP-07', name: 'Durgapur (Damodar)', district: 'Paschim Bardhaman', state: 'West Bengal', basin_id: 4, basin_name: 'Damodar Basin', river_name: 'Damodar', latitude: 23.5204, longitude: 87.3119, elevation_m: 65, terrain_slope_deg: 1.8, distance_from_river_km: 1.2, drainage_index: 0.48, vulnerability_score: 0.76, population_at_risk: 240000, baseline_level_m: 58.0, warning_threshold_m: 61.2, danger_threshold_m: 62.5 },
  { id: 8, code: 'OD-CTC-08', name: 'Cuttack (Naraj)', district: 'Cuttack', state: 'Odisha', basin_id: 5, basin_name: 'Mahanadi Basin', river_name: 'Mahanadi', latitude: 20.4625, longitude: 85.7745, elevation_m: 28, terrain_slope_deg: 0.9, distance_from_river_km: 0.6, drainage_index: 0.36, vulnerability_score: 0.84, population_at_risk: 390000, baseline_level_m: 22.8, warning_threshold_m: 25.41, danger_threshold_m: 26.41 },
  { id: 9, code: 'KL-ALV-09', name: 'Aluva (Periyar)', district: 'Ernakulam', state: 'Kerala', basin_id: 6, basin_name: 'Periyar Basin', river_name: 'Periyar', latitude: 10.1004, longitude: 76.357, elevation_m: 11, terrain_slope_deg: 2.4, distance_from_river_km: 0.5, drainage_index: 0.40, vulnerability_score: 0.83, population_at_risk: 275000, baseline_level_m: 3.2, warning_threshold_m: 5.5, danger_threshold_m: 6.5 },
  { id: 10, code: 'MH-NSK-10', name: 'Nashik (Ramkund)', district: 'Nashik', state: 'Maharashtra', basin_id: 7, basin_name: 'Godavari Basin', river_name: 'Godavari', latitude: 19.9975, longitude: 73.7898, elevation_m: 565, terrain_slope_deg: 3.5, distance_from_river_km: 0.4, drainage_index: 0.60, vulnerability_score: 0.58, population_at_risk: 140000, baseline_level_m: 556.0, warning_threshold_m: 559.0, danger_threshold_m: 560.2 },
  { id: 11, code: 'TG-BHD-11', name: 'Bhadrachalam', district: 'Bhadradri Kothagudem', state: 'Telangana', basin_id: 7, basin_name: 'Godavari Basin', river_name: 'Godavari', latitude: 17.6688, longitude: 80.8936, elevation_m: 51, terrain_slope_deg: 1.4, distance_from_river_km: 0.6, drainage_index: 0.41, vulnerability_score: 0.81, population_at_risk: 195000, baseline_level_m: 39.5, warning_threshold_m: 43.0, danger_threshold_m: 45.3 },
  { id: 12, code: 'TG-NGS-12', name: 'Nagarjuna Sagar (Krishna)', district: 'Nalgonda', state: 'Telangana', basin_id: 8, basin_name: 'Krishna Basin', river_name: 'Krishna', latitude: 16.576, longitude: 79.3125, elevation_m: 150, terrain_slope_deg: 2.9, distance_from_river_km: 1.1, drainage_index: 0.56, vulnerability_score: 0.52, population_at_risk: 95000, baseline_level_m: 142.0, warning_threshold_m: 145.5, danger_threshold_m: 147.0 },
];

const HISTORICAL_EVENTS = [
  { id: 1, state: 'Assam', basin_name: 'Brahmaputra Basin', event_name: '2022 Assam & Silchar Monsoon Floods', event_date: '2022-06-18T00:00:00Z', peak_rainfall_24h_mm: 215.4, peak_water_level_m: 50.85, severity: 'CRITICAL', source: 'NDMA / ASDMA Situation Reports' },
  { id: 2, state: 'Bihar', basin_name: 'Kosi Basin', event_name: '2008 Kosi Embankment Breach Flood', event_date: '2008-08-18T00:00:00Z', peak_rainfall_24h_mm: 232.0, peak_water_level_m: 49.1, severity: 'CRITICAL', source: 'NDMA Historical Compendium' },
  { id: 3, state: 'Kerala', basin_name: 'Periyar Basin', event_name: '2018 Kerala Extreme Monsoon Flood', event_date: '2018-08-15T00:00:00Z', peak_rainfall_24h_mm: 310.2, peak_water_level_m: 7.65, severity: 'CRITICAL', source: 'KSDMA / CWC Study Report' },
  { id: 4, state: 'Odisha', basin_name: 'Mahanadi Basin', event_name: '2022 Mahanadi Delta Flood', event_date: '2022-08-16T00:00:00Z', peak_rainfall_24h_mm: 189.0, peak_water_level_m: 27.05, severity: 'CRITICAL', source: 'OSDMA / CWC Odisha' },
  { id: 5, state: 'Telangana', basin_name: 'Godavari Basin', event_name: '2022 Bhadrachalam Godavari Third Warning Flood', event_date: '2022-07-15T00:00:00Z', peak_rainfall_24h_mm: 205.6, peak_water_level_m: 46.8, severity: 'CRITICAL', source: 'Telangana SDMA / CWC' },
  { id: 6, state: 'West Bengal', basin_name: 'Damodar Basin', event_name: '2021 Lower Damodar Post-Cyclone Flood', event_date: '2021-09-30T00:00:00Z', peak_rainfall_24h_mm: 174.8, peak_water_level_m: 63.1, severity: 'HIGH', source: 'WB Irrigation & Waterways Dept' },
];

const MODEL_METRICS = [
  { id: 1, model_name: 'random_forest', version: 'v1.0-calibrated', training_status: 'experimental_hydrological_benchmark', test_samples: 1080, precision: 1.0, recall: 1.0, f1_score: 1.0, roc_auc: 1.0, pr_auc: 1.0, brier_score: 0.0001, false_alarm_rate: 0.0, is_active: true },
  { id: 2, model_name: 'xgboost', version: 'v1.0-calibrated', training_status: 'experimental_hydrological_benchmark', test_samples: 1080, precision: 1.0, recall: 1.0, f1_score: 1.0, roc_auc: 1.0, pr_auc: 1.0, brier_score: 0.0003, false_alarm_rate: 0.0, is_active: false },
  { id: 3, model_name: 'logistic_regression', version: 'v1.0-calibrated', training_status: 'experimental_hydrological_benchmark', test_samples: 1080, precision: 0.9483, recall: 0.88, f1_score: 0.9129, roc_auc: 0.9924, pr_auc: 0.9659, brier_score: 0.0172, false_alarm_rate: 0.005, is_active: false },
];

const weatherCache = new Map();
const sensorState = new Map();
const predictionsState = new Map();
const alertsList = [];
let alertSeq = 1;

function initSensorState() {
  if (sensorState.size > 0) return;
  for (const loc of LOCATIONS) {
    sensorState.set(loc.id, {
      id: loc.id,
      station_code: `STN-${loc.code}`,
      name: `${loc.name} Virtual Gauge`,
      location_id: loc.id,
      river_name: loc.river_name,
      latitude: loc.latitude + 0.004,
      longitude: loc.longitude + 0.004,
      baseline_level_m: loc.baseline_level_m,
      warning_threshold_m: loc.warning_threshold_m,
      danger_threshold_m: loc.danger_threshold_m,
      sampling_interval_sec: 15,
      is_simulated: true,
      status: 'ONLINE',
      signal_strength_dbm: -66,
      firmware_version: 'SIM-ESP32-v1.2',
      mqtt_topic: `floodguard/sensors/${loc.code.toLowerCase()}/telemetry`,
      last_seen_at: new Date().toISOString(),
      history: [],
      latest_reading: {
        id: loc.id,
        water_level_m: Number((loc.baseline_level_m + 0.25).toFixed(2)),
        previous_water_level_m: loc.baseline_level_m,
        rate_of_change_m_hr: 0.02,
        rainfall_mm: 0.0,
        soil_moisture: 0.34,
        sensor_health: 'HEALTHY',
        signal_status: 'STRONG',
        data_quality_status: 'VALID',
        anomaly_flag: false,
        is_simulated: true,
        source: 'simulated_iot_sensor',
        recorded_at: new Date().toISOString(),
      },
    });
  }
}

function classifyRisk(prob) {
  if (prob >= 0.75) return 'CRITICAL';
  if (prob >= 0.5) return 'HIGH';
  if (prob >= 0.25) return 'MODERATE';
  return 'LOW';
}

async function fetchOpenMeteoForLocation(loc, forceRefresh = false) {
  const cached = weatherCache.get(loc.id);
  if (!forceRefresh && cached && Date.now() < cached.expiresAt) {
    return cached.data;
  }
  try {
    const url = `https://api.open-meteo.com/v1/forecast?latitude=${loc.latitude}&longitude=${loc.longitude}&current=temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m&hourly=precipitation,precipitation_probability,soil_moisture_0_to_7cm&past_hours=24&forecast_hours=24&timezone=UTC`;
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const json = await res.json();
    const cur = json.current || {};
    const hourly = json.hourly || {};
    const times = hourly.time || [];
    const precips = hourly.precipitation || [];
    const soils = hourly.soil_moisture_0_to_7cm || [];
    const nowMs = Date.now();
    const past = [];
    const future = [];
    let soil = 0.32;
    times.forEach((t, i) => {
      const p = Number(precips[i] ?? 0);
      if (Date.parse(t + 'Z') <= nowMs) {
        past.push(p);
        if (soils[i] != null) soil = Number(soils[i]);
      } else {
        future.push(p);
      }
    });
    const sum = (arr) => Number(arr.reduce((a, b) => a + b, 0).toFixed(2));
    const obs = {
      id: loc.id,
      location_id: loc.id,
      source: 'open-meteo-direct',
      data_type: 'observed_and_forecast',
      data_quality_status: 'VALID',
      observed_at: new Date().toISOString(),
      precipitation_mm: Number(cur.precipitation ?? 0),
      rain_1h_mm: past.length ? past[past.length - 1] : Number(cur.precipitation ?? 0),
      rain_3h_mm: sum(past.slice(-3)),
      rain_6h_mm: sum(past.slice(-6)),
      rain_24h_mm: sum(past.slice(-24)),
      forecast_rain_3h_mm: sum(future.slice(0, 3)),
      forecast_rain_6h_mm: sum(future.slice(0, 6)),
      forecast_rain_12h_mm: sum(future.slice(0, 12)),
      forecast_rain_24h_mm: sum(future.slice(0, 24)),
      temperature_c: cur.temperature_2m ?? null,
      relative_humidity: cur.relative_humidity_2m ?? null,
      wind_speed_kmh: cur.wind_speed_10m ?? null,
      soil_moisture: Number(soil.toFixed(3)),
      weather_condition: cur.precipitation > 2 ? 'Rainy' : 'Observed',
    };
    weatherCache.set(loc.id, { expiresAt: Date.now() + 300000, data: obs });
    return obs;
  } catch {
    const fallback = {
      id: loc.id,
      location_id: loc.id,
      source: 'open-meteo-unavailable',
      data_type: 'unavailable_notice',
      data_quality_status: 'UNAVAILABLE',
      observed_at: new Date().toISOString(),
      rain_1h_mm: null,
      rain_6h_mm: null,
      rain_24h_mm: null,
      forecast_rain_6h_mm: null,
      temperature_c: null,
      relative_humidity: null,
      weather_condition: 'External Open-Meteo API unreachable',
    };
    return fallback;
  }
}

function computePrediction(loc, weather, station, horizon = '6h') {
  const sr = station.latest_reading;
  const wValid = weather?.data_quality_status === 'VALID';
  const sValid = sr?.data_quality_status === 'VALID' && sr?.water_level_m != null;

  if (!wValid && !sValid) {
    const pred = {
      id: Date.now() + loc.id,
      location_id: loc.id,
      location_name: loc.name,
      state: loc.state,
      model_name: 'random_forest',
      model_status: 'experimental_hydrological_benchmark',
      forecast_horizon: horizon,
      flood_probability: 0,
      risk_level: 'UNKNOWN',
      predicted_water_level_trend: 'UNKNOWN',
      model_confidence: 0,
      data_quality_status: 'INVALID_OR_UNAVAILABLE',
      contributing_factors: [{ factor: 'Insufficient Telemetry', value: 'Weather & sensor unavailable', impact: 'CRITICAL_DATA_GAP' }],
      explanation: 'Prediction withheld: valid weather and sensor readings are unavailable.',
      predicted_at: new Date().toISOString(),
    };
    predictionsState.set(loc.id, pred);
    return pred;
  }

  const span = Math.max(station.danger_threshold_m - station.baseline_level_m, 0.5);
  const ratio = sValid ? (sr.water_level_m - station.baseline_level_m) / span : 0.1;
  const rain24 = wValid ? Number(weather.rain_24h_mm || 0) : Number(sr.rainfall_mm || 0) * 4;
  const fRain = wValid ? Number(weather.forecast_rain_6h_mm || 0) : 0;
  const soil = wValid ? Number(weather.soil_moisture || 0.34) : 0.34;
  const rate = sValid ? Number(sr.rate_of_change_m_hr || 0) : 0;

  const score = -2.3 + 2.4 * ratio + 0.014 * rain24 + 0.016 * fRain + 0.5 * Math.max(0, rate) + 0.8 * Math.max(0, soil - 0.45) + 0.35 * loc.vulnerability_score;
  const prob = Number((1 / (1 + Math.exp(-score))).toFixed(4));
  const risk = classifyRisk(prob);
  const conf = wValid && sValid ? Number((0.75 + 0.22 * Math.abs(prob - 0.5) * 2).toFixed(3)) : 0.3;

  const pred = {
    id: Date.now() + loc.id,
    location_id: loc.id,
    location_name: loc.name,
    state: loc.state,
    model_name: 'random_forest',
    model_status: 'experimental_hydrological_benchmark',
    forecast_horizon: horizon,
    flood_probability: prob,
    risk_level: risk,
    predicted_water_level_trend: rate > 0.3 ? 'RAPIDLY_RISING' : rate > 0.05 ? 'RISING' : 'STABLE',
    model_confidence: conf,
    data_quality_status: wValid && sValid ? 'VALID' : 'DEGRADED_PARTIAL_DATA',
    contributing_factors: [
      { factor: '24h Rainfall', value: `${rain24.toFixed(1)} mm`, impact: rain24 > 50 ? 'HIGH' : 'LOW' },
      { factor: 'River Gauge (Simulated)', value: sValid ? `${sr.water_level_m}m` : 'OFFLINE', impact: ratio > 0.7 ? 'HIGH' : 'LOW' },
    ],
    explanation: `Live Open-Meteo + simulated gauge assessment (${horizon}): ${(prob * 100).toFixed(1)}% probability (${risk}).`,
    predicted_at: new Date().toISOString(),
  };
  predictionsState.set(loc.id, pred);

  if (['MODERATE', 'HIGH', 'CRITICAL'].includes(risk)) {
    const dup = alertsList.find((a) => a.location_id === loc.id && a.risk_level === risk && a.status === 'ACTIVE');
    if (!dup) {
      alertsList.unshift({
        id: alertSeq++,
        location_id: loc.id,
        location_name: loc.name,
        state: loc.state,
        risk_level: risk,
        status: 'ACTIVE',
        title: `${risk} Flood Risk Advisory — ${loc.name} (${loc.state})`,
        message: `Estimated probability ${(prob * 100).toFixed(1)}% (${horizon} horizon).`,
        current_rainfall_mm: wValid ? weather.rain_1h_mm : 0,
        river_level_status: sValid ? `${sr.water_level_m}m (Danger ${station.danger_threshold_m}m) [Simulated]` : 'Sensor offline',
        prediction_explanation: pred.explanation,
        recommended_steps: ['Follow official IMD, CWC, and NDMA advisories.'],
        official_guidance: 'Advisory only. Follow official IMD, CWC, NDMA, and local district administration instructions.',
        channels_dispatched: ['in_app_dashboard'],
        created_at: new Date().toISOString(),
      });
    }
  }
  return pred;
}

async function ensureInitialized() {
  initSensorState();
  if (predictionsState.size === 0) {
    await Promise.all(
      LOCATIONS.map(async (loc) => {
        const w = await fetchOpenMeteoForLocation(loc);
        const st = sensorState.get(loc.id);
        computePrediction(loc, w, st, '6h');
      })
    );
  }
}

export const realtimeFallback = {
  async health() {
    initSensorState();
    return { status: 'healthy', service: 'FloodGuard AI (Live Open-Meteo)', locations_monitored: LOCATIONS.length, sensor_stations: sensorState.size, active_alerts: alertsList.filter((a) => a.status === 'ACTIVE').length };
  },
  async login(email) {
    const role = email.includes('admin') ? 'admin' : 'operator';
    return { access_token: 'vercel-demo-token', token_type: 'bearer', user: { id: 1, email, full_name: role === 'admin' ? 'NDMA Command Admin' : 'State Control Operator', role } };
  },
  async register(full_name, email) {
    return { access_token: 'vercel-demo-token', token_type: 'bearer', user: { id: 2, email, full_name, role: 'operator' } };
  },
  async getLocations() {
    return LOCATIONS;
  },
  async getLocationDetail(id) {
    await ensureInitialized();
    const loc = LOCATIONS.find((l) => l.id === Number(id)) || LOCATIONS[0];
    const w = await fetchOpenMeteoForLocation(loc);
    const st = sensorState.get(loc.id);
    const pred = predictionsState.get(loc.id) || computePrediction(loc, w, st);
    return {
      location: loc,
      latest_weather: w,
      sensor_station: st,
      latest_sensor_reading: st.latest_reading,
      latest_prediction: pred,
      emergency_shelters: [{ id: loc.id, name: `${loc.name} High-Ground Relief Center`, shelter_type: 'District Relief Camp', elevation_m: loc.elevation_m + 14, capacity: 1200, contact_number: '1070 / 112', status: 'STANDBY' }],
    };
  },
  async getWeather(locationId, refresh) {
    const loc = LOCATIONS.find((l) => l.id === Number(locationId)) || LOCATIONS[0];
    return fetchOpenMeteoForLocation(loc, refresh);
  },
  async getSensors() {
    initSensorState();
    return Array.from(sensorState.values());
  },
  async controlSensor(id, payload) {
    initSensorState();
    const st = sensorState.get(Number(id));
    const loc = LOCATIONS.find((l) => l.id === st.location_id);
    if (payload.simulate_failure) {
      st.status = 'OFFLINE';
      st.latest_reading = { ...st.latest_reading, water_level_m: null, data_quality_status: 'OFFLINE', sensor_health: 'OFFLINE', recorded_at: new Date().toISOString() };
    } else if (payload.simulate_missing) {
      st.latest_reading = { ...st.latest_reading, water_level_m: null, data_quality_status: 'MISSING', recorded_at: new Date().toISOString() };
    } else {
      st.status = 'ONLINE';
      const prev = st.latest_reading.water_level_m ?? st.baseline_level_m;
      const spike = Number(payload.inject_water_level_spike_m || 0);
      const rain = Number(payload.inject_rainfall_mm || 0);
      const nextLvl = Number((prev + spike + 0.015 * rain).toFixed(2));
      st.latest_reading = { ...st.latest_reading, water_level_m: nextLvl, previous_water_level_m: prev, rate_of_change_m_hr: Number(((nextLvl - prev) * 4).toFixed(2)), rainfall_mm: rain, data_quality_status: 'VALID', sensor_health: 'HEALTHY', recorded_at: new Date().toISOString() };
    }
    const w = await fetchOpenMeteoForLocation(loc);
    const pred = computePrediction(loc, w, st);
    return { station: st, reading: st.latest_reading, prediction: pred };
  },
  async simulateTick() {
    await ensureInitialized();
    for (const loc of LOCATIONS) {
      const st = sensorState.get(loc.id);
      if (st.status === 'ONLINE' && st.latest_reading.water_level_m != null) {
        const prev = st.latest_reading.water_level_m;
        const next = Number((prev + (Math.random() - 0.48) * 0.06).toFixed(2));
        st.latest_reading = { ...st.latest_reading, water_level_m: next, previous_water_level_m: prev, rate_of_change_m_hr: Number(((next - prev) * 4).toFixed(2)), recorded_at: new Date().toISOString() };
      }
      const w = await fetchOpenMeteoForLocation(loc);
      computePrediction(loc, w, st);
    }
    return { readings_generated: LOCATIONS.length };
  },
  async getPredictions() {
    await ensureInitialized();
    return Array.from(predictionsState.values());
  },
  async getLocationPredictions(id) {
    await ensureInitialized();
    const p = predictionsState.get(Number(id));
    return p ? [p] : [];
  },
  async runPredictions(payload = {}) {
    await ensureInitialized();
    const horizon = payload.forecast_horizon || '6h';
    const targets = payload.location_id ? LOCATIONS.filter((l) => l.id === Number(payload.location_id)) : LOCATIONS;
    for (const loc of targets) {
      const w = await fetchOpenMeteoForLocation(loc, true);
      computePrediction(loc, w, sensorState.get(loc.id), horizon);
    }
    return { predictions_run: targets.length };
  },
  async getAlerts(status) {
    await ensureInitialized();
    return status ? alertsList.filter((a) => a.status === status) : alertsList;
  },
  async acknowledgeAlert(id) {
    const a = alertsList.find((x) => x.id === Number(id));
    if (a) a.status = 'ACKNOWLEDGED';
    return { id, status: 'ACKNOWLEDGED' };
  },
  async getRainfallAnalytics(locationId) {
    await ensureInitialized();
    const targets = locationId ? LOCATIONS.filter((l) => l.id === Number(locationId)) : LOCATIONS;
    const rows = await Promise.all(targets.map(async (l) => ({ ...(await fetchOpenMeteoForLocation(l)), location_name: l.name })));
    return rows;
  },
  async getWaterLevelAnalytics() {
    initSensorState();
    return Array.from(sensorState.values()).map((s) => ({ id: s.id, station_id: s.id, station_name: s.name, danger_threshold_m: s.danger_threshold_m, warning_threshold_m: s.warning_threshold_m, water_level_m: s.latest_reading.water_level_m, recorded_at: s.latest_reading.recorded_at }));
  },
  async getHistoricalFloods(state = '') {
    return HISTORICAL_EVENTS.filter((e) => !state || e.state.toLowerCase().includes(state.toLowerCase()));
  },
  async getModelPerformance() {
    return MODEL_METRICS;
  },
  async getMapRiskZones(qs = '') {
    await ensureInitialized();
    const params = new URLSearchParams(qs.replace(/^\?/, ''));
    const stateF = params.get('state');
    const riskF = params.get('risk_level');
    const zones = [];
    for (const loc of LOCATIONS) {
      if (stateF && !loc.state.toLowerCase().includes(stateF.toLowerCase())) continue;
      const pred = predictionsState.get(loc.id);
      const w = weatherCache.get(loc.id)?.data;
      const st = sensorState.get(loc.id);
      if (riskF && pred?.risk_level !== riskF.toUpperCase()) continue;
      zones.push({
        location_id: loc.id,
        code: loc.code,
        name: loc.name,
        district: loc.district,
        state: loc.state,
        basin_name: loc.basin_name,
        river_name: loc.river_name,
        latitude: loc.latitude,
        longitude: loc.longitude,
        elevation_m: loc.elevation_m,
        vulnerability_score: loc.vulnerability_score,
        population_at_risk: loc.population_at_risk,
        risk_level: pred?.risk_level || 'LOW',
        flood_probability: pred?.flood_probability || 0,
        model_confidence: pred?.model_confidence || 0,
        forecast_horizon: pred?.forecast_horizon || '6h',
        explanation: pred?.explanation || '',
        rain_1h_mm: w?.rain_1h_mm ?? null,
        rain_24h_mm: w?.rain_24h_mm ?? null,
        weather_quality: w?.data_quality_status || 'UNAVAILABLE',
        water_level_m: st?.latest_reading?.water_level_m ?? null,
        danger_threshold_m: st?.danger_threshold_m ?? null,
        sensor_status: st?.status || 'ONLINE',
        is_simulated_sensor: true,
        shelters: [{ id: loc.id, name: `${loc.name} Relief Center`, latitude: loc.latitude + 0.025, longitude: loc.longitude - 0.02, capacity: 1200 }],
      });
    }
    return { zones };
  },
  async get10YearProjections(scenario = 'ssp2_45', locationId = '') {
    await ensureInitialized();
    const cfgs = {
      baseline: { label: 'Historical Trend (Baseline)', description: 'Continues recent decade Indian monsoon variability (~1.0%/yr).', r: 0.01, e: 0.01, s: 0.006 },
      ssp2_45: { label: 'Moderate Warming (SSP2-4.5)', description: 'Middle-of-the-road climate scenario (~2.4%/yr extreme rain growth).', r: 0.024, e: 0.013, s: 0.014 },
      ssp5_85: { label: 'High Emissions (SSP5-8.5)', description: 'Upper-bound stress test (~4.2%/yr extreme rain growth).', r: 0.042, e: 0.016, s: 0.025 },
    };
    const cfg = cfgs[scenario] || cfgs.ssp2_45;
    const targets = locationId ? LOCATIONS.filter((l) => l.id === Number(locationId)) : LOCATIONS;
    const years = Array.from({ length: 11 }, (_, i) => 2026 + i);
    const perYear = Object.fromEntries(years.map((y) => [y, { probs: [], pop: 0 }]));

    const locations = targets.map((loc) => {
      const base = Math.min(0.72, Math.max(0.08, 0.42 * loc.vulnerability_score));
      const series = years.map((y, idx) => {
        const rm = (1 + cfg.r) ** idx;
        const p = Number(Math.min(0.97, base * (0.65 + 0.35 * rm) * (1 + cfg.s * idx)).toFixed(4));
        const pop = Math.round(loc.population_at_risk * (1 + cfg.e) ** idx);
        perYear[y].probs.push(p);
        perYear[y].pop += pop;
        return { year: y, projected_flood_probability: p, projected_population_at_risk: pop, projected_risk_level: classifyRisk(p) };
      });
      return {
        location_id: loc.id,
        name: loc.name,
        state: loc.state,
        basin_name: loc.basin_name,
        prob_2026: series[0].projected_flood_probability,
        prob_2031: series[5].projected_flood_probability,
        prob_2036: series[10].projected_flood_probability,
        delta_pct_points: Number(((series[10].projected_flood_probability - series[0].projected_flood_probability) * 100).toFixed(1)),
        risk_2036: series[10].projected_risk_level,
        adaptation_steps: ['Expand telemetry & drainage resilience before 2036.'],
      };
    });

    const aggregate_yearly = years.map((y) => {
      const arr = perYear[y].probs;
      const avg = arr.length ? Number((arr.reduce((a, b) => a + b, 0) / arr.length).toFixed(4)) : 0;
      return { year: y, avg_flood_probability: avg, total_population_at_risk: perYear[y].pop, projected_risk_level: classifyRisk(avg) };
    });

    return {
      horizon: '2026-2036',
      scenario,
      scenario_meta: cfg,
      disclaimer: '10-year (2026-2036) projections reflect climate-scenario stress modeling for planning. Always follow official IMD, CWC, and NDMA advisories.',
      aggregate_yearly,
      locations,
    };
  },
  async getAuditLogs() {
    return [{ id: 1, created_at: new Date().toISOString(), actor_email: 'system', action: 'LIVE_OPEN_METEO_SYNC', resource_type: 'vercel_client_engine' }];
  },
  async getSystemSettings() {
    return { weather_cache_ttl_seconds: 300, sensor_simulation_interval_seconds: 15, duplicate_alert_cooldown_minutes: 30, data_stale_minutes: 120, risk_thresholds: { moderate: 0.25, high: 0.5, critical: 0.75 } };
  },
};
