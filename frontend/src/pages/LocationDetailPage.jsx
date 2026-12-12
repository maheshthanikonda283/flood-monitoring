import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { RefreshCw, Play } from 'lucide-react';
import { api } from '../services/api';
import { QualityBadge, RiskBadge } from '../components/RiskBadge';

export default function LocationDetailPage() {
  const { id } = useParams();
  const [detail, setDetail] = useState(null);
  const [history, setHistory] = useState([]);
  const [horizon, setHorizon] = useState('6h');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [d, p] = await Promise.all([api.getLocationDetail(id), api.getLocationPredictions(id)]);
      setDetail(d);
      setHistory(p || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const handleRefreshWeather = async () => {
    await api.getWeather(id, true);
    await load();
  };

  const handleRunPred = async () => {
    await api.runPredictions({ location_id: Number(id), forecast_horizon: horizon });
    await load();
  };

  if (loading || !detail) return <div className="text-sm text-slate-400">Loading location telemetry...</div>;

  const { location: loc, latest_weather: w, sensor_station: st, latest_sensor_reading: sr, latest_prediction: pred, emergency_shelters: shelters } = detail;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">{loc.name} — {loc.state}</h1>
          <p className="text-sm text-slate-400">
            {loc.district} District · {loc.basin_name} ({loc.river_name}) · Elev {loc.elevation_m}m · Slope {loc.terrain_slope_deg}°
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={handleRefreshWeather} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs border border-slate-700 hover:bg-slate-800">
            <RefreshCw className="w-3.5 h-3.5" /> Refresh Open-Meteo
          </button>
          <select value={horizon} onChange={(e) => setHorizon(e.target.value)} className="px-2.5 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs">
            <option value="current">Current</option>
            <option value="3h">3h Horizon</option>
            <option value="6h">6h Horizon</option>
            <option value="12h">12h Horizon</option>
            <option value="24h">24h Horizon</option>
          </select>
          <button onClick={handleRunPred} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold bg-sky-600 text-white hover:bg-sky-500">
            <Play className="w-3.5 h-3.5" /> Predict
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold">Weather Observation</h2>
            <QualityBadge status={w?.data_quality_status} />
          </div>
          {w ? (
            <div className="grid grid-cols-2 gap-2 text-xs pt-2">
              <div>Temp: <strong>{w.temperature_c ?? 'N/A'} °C</strong></div>
              <div>Humidity: <strong>{w.relative_humidity ?? 'N/A'} %</strong></div>
              <div>Rain 1h: <strong>{w.rain_1h_mm ?? 'N/A'} mm</strong></div>
              <div>Rain 24h: <strong>{w.rain_24h_mm ?? 'N/A'} mm</strong></div>
              <div>Forecast 6h: <strong>{w.forecast_rain_6h_mm ?? 'N/A'} mm</strong></div>
              <div>Soil Moisture: <strong>{w.soil_moisture ?? 'N/A'}</strong></div>
              <div className="col-span-2 text-slate-400">Condition: {w.weather_condition}</div>
            </div>
          ) : <p className="text-xs text-slate-400">No weather data yet.</p>}
        </div>

        <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold">River Gauge ({st?.station_code})</h2>
            <QualityBadge status={sr?.data_quality_status} simulated={st?.is_simulated} />
          </div>
          {st && (
            <div className="grid grid-cols-2 gap-2 text-xs pt-2">
              <div>Water Level: <strong>{sr?.water_level_m ?? 'N/A'} m</strong></div>
              <div>Rate: <strong>{sr?.rate_of_change_m_hr ?? 'N/A'} m/hr</strong></div>
              <div>Warning: <strong>{st.warning_threshold_m} m</strong></div>
              <div>Danger: <strong>{st.danger_threshold_m} m</strong></div>
              <div>Status: <strong>{st.status}</strong></div>
              <div>Signal: <strong>{st.signal_strength_dbm} dBm</strong></div>
            </div>
          )}
        </div>

        <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold">AI Risk Assessment</h2>
            <RiskBadge level={pred?.risk_level} />
          </div>
          {pred ? (
            <div className="space-y-2 text-xs pt-1">
              <div className="flex justify-between">
                <span>Flood Probability ({pred.forecast_horizon}):</span>
                <strong className="text-base">{(pred.flood_probability * 100).toFixed(1)}%</strong>
              </div>
              <div className="flex justify-between">
                <span>Model Confidence:</span>
                <strong>{(pred.model_confidence * 100).toFixed(0)}%</strong>
              </div>
              <p className="text-slate-300">{pred.explanation}</p>
            </div>
          ) : <p className="text-xs text-slate-400">No prediction yet.</p>}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800">
          <h2 className="font-semibold mb-3">Emergency Shelters Nearby</h2>
          {shelters.map((s) => (
            <div key={s.id} className="p-3 rounded-lg bg-slate-950/60 border border-slate-800 text-xs flex justify-between">
              <div>
                <div className="font-medium text-sm">{s.name}</div>
                <div className="text-slate-400">{s.shelter_type} · Elev {s.elevation_m}m · Contact: {s.contact_number}</div>
              </div>
              <div className="text-right">
                <div className="font-semibold">{s.capacity} cap</div>
                <div className="text-emerald-400">{s.status}</div>
              </div>
            </div>
          ))}
        </div>

        <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800">
          <h2 className="font-semibold mb-3">Recent Prediction History</h2>
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {history.map((h) => (
              <div key={h.id} className="p-2.5 rounded bg-slate-950/60 border border-slate-800 text-xs flex items-center justify-between">
                <div>
                  <span className="font-medium">{h.model_name}</span> ({h.forecast_horizon}) · {new Date(h.predicted_at).toLocaleString()}
                </div>
                <div className="flex items-center gap-2">
                  <span>{(h.flood_probability * 100).toFixed(1)}%</span>
                  <RiskBadge level={h.risk_level} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
