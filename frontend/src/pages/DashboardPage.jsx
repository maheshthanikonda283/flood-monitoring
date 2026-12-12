import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertOctagon,
  CloudRain,
  MapPin,
  Play,
  Radio,
  RefreshCw,
  ShieldAlert,
} from 'lucide-react';
import { api } from '../services/api';
import IndiaFloodMap from '../maps/IndiaFloodMap';
import { QualityBadge, RiskBadge } from '../components/RiskBadge';

export default function DashboardPage({ liveTick }) {
  const [zones, setZones] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [sensors, setSensors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [runningPred, setRunningPred] = useState(false);
  const [error, setError] = useState('');

  const loadData = async () => {
    try {
      const [mapRes, alertRes, sensorRes] = await Promise.all([
        api.getMapRiskZones(),
        api.getAlerts('ACTIVE'),
        api.getSensors(),
      ]);
      setZones(mapRes.zones || []);
      setAlerts(alertRes || []);
      setSensors(sensorRes || []);
      setError('');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [liveTick]);

  const handleRunAllPredictions = async () => {
    setRunningPred(true);
    try {
      await api.runPredictions({ forecast_horizon: '6h' });
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setRunningPred(false);
    }
  };

  const highRiskCount = zones.filter((z) => z.risk_level === 'HIGH').length;
  const criticalCount = zones.filter((z) => z.risk_level === 'CRITICAL').length;
  const validRain = zones.map((z) => z.rain_24h_mm).filter((v) => typeof v === 'number');
  const avgRain = validRain.length ? (validRain.reduce((a, b) => a + b, 0) / validRain.length).toFixed(1) : '0.0';
  const onlineSensors = sensors.filter((s) => s.status === 'ONLINE').length;

  const cards = [
    { label: 'Monitored Locations', value: zones.length, icon: MapPin, color: 'text-sky-400' },
    { label: 'High-Risk Locations', value: highRiskCount, icon: ShieldAlert, color: 'text-orange-400' },
    { label: 'Critical-Risk Locations', value: criticalCount, icon: AlertOctagon, color: 'text-rose-400' },
    { label: 'Avg 24h Rainfall (mm)', value: avgRain, icon: CloudRain, color: 'text-cyan-400' },
    { label: 'Active Alerts', value: alerts.length, icon: Activity, color: 'text-amber-400' },
    { label: 'Connected Sensors', value: `${onlineSensors}/${sensors.length}`, icon: Radio, color: 'text-emerald-400' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">India Flood Monitoring Command Center</h1>
          <p className="text-sm text-slate-400">
            Real-time Open-Meteo weather integration, simulated river gauges, and calibrated ML risk assessment.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={loadData}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-slate-700 hover:bg-slate-800/60"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
          <button
            onClick={handleRunAllPredictions}
            disabled={runningPred}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold bg-sky-600 text-white hover:bg-sky-500 disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" />
            {runningPred ? 'Running Pipeline...' : 'Run Live Prediction'}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/30 text-rose-300 text-sm">
          {error}
        </div>
      )}

      {/* Top Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className="p-4 rounded-xl bg-slate-900/70 border border-slate-800">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
                <span>{c.label}</span>
                <Icon className={`w-4 h-4 ${c.color}`} />
              </div>
              <div className="text-2xl font-bold">{loading ? '—' : c.value}</div>
            </div>
          );
        })}
      </div>

      {/* Map + Active Alerts */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 bg-slate-900/70 border border-slate-800 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base">Live India Basin Risk Map</h2>
            <Link to="/map" className="text-xs text-sky-400 hover:underline">
              Expand Full Map →
            </Link>
          </div>
          <IndiaFloodMap zones={zones} height="420px" />
        </div>

        <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-4 flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold text-base">Active Early Warnings</h2>
            <Link to="/alerts" className="text-xs text-sky-400 hover:underline">
              Alert Center →
            </Link>
          </div>
          <div className="space-y-3 overflow-y-auto max-h-[400px] pr-1">
            {alerts.length === 0 ? (
              <p className="text-sm text-slate-400 py-8 text-center">No active flood warnings at this time.</p>
            ) : (
              alerts.slice(0, 6).map((a) => (
                <div key={a.id} className="p-3 rounded-lg bg-slate-950/70 border border-slate-800 space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium text-sm truncate">{a.location_name}</span>
                    <RiskBadge level={a.risk_level} />
                  </div>
                  <p className="text-xs text-slate-300">{a.message}</p>
                  <p className="text-[11px] text-slate-400">{a.river_level_status}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Monitoring Locations Table */}
      <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-4">
        <h2 className="font-semibold text-base mb-3">Basin Monitoring Stations &amp; Latest AI Risk</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2.5 pr-4">Location</th>
                <th className="py-2.5 pr-4">State / Basin</th>
                <th className="py-2.5 pr-4">Weather Quality</th>
                <th className="py-2.5 pr-4">Rain 24h</th>
                <th className="py-2.5 pr-4">Water Level (Sim)</th>
                <th className="py-2.5 pr-4">Flood Prob</th>
                <th className="py-2.5 pr-4">Risk</th>
                <th className="py-2.5">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {zones.map((z) => (
                <tr key={z.location_id} className="hover:bg-slate-800/30">
                  <td className="py-2.5 pr-4 font-medium">{z.name}</td>
                  <td className="py-2.5 pr-4 text-slate-400">{z.state} · {z.river_name}</td>
                  <td className="py-2.5 pr-4"><QualityBadge status={z.weather_quality} /></td>
                  <td className="py-2.5 pr-4">{z.rain_24h_mm != null ? `${z.rain_24h_mm} mm` : 'N/A'}</td>
                  <td className="py-2.5 pr-4">
                    {z.water_level_m != null ? `${z.water_level_m}m / ${z.danger_threshold_m}m` : 'OFFLINE'}
                  </td>
                  <td className="py-2.5 pr-4 font-semibold">{(z.flood_probability * 100).toFixed(1)}%</td>
                  <td className="py-2.5 pr-4"><RiskBadge level={z.risk_level} /></td>
                  <td className="py-2.5">
                    <Link to={`/locations/${z.location_id}`} className="text-sky-400 hover:underline text-xs">
                      Inspect →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
