import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { QualityBadge } from '../components/RiskBadge';

export default function WeatherAnalyticsPage({ liveTick }) {
  const [locations, setLocations] = useState([]);
  const [selectedLoc, setSelectedLoc] = useState('');
  const [records, setRecords] = useState([]);

  const load = async () => {
    const [locs, rain] = await Promise.all([
      api.getLocations(),
      api.getRainfallAnalytics(selectedLoc),
    ]);
    setLocations(locs);
    setRecords(rain);
  };

  useEffect(() => {
    load();
  }, [selectedLoc, liveTick]);

  const handleRefresh = async () => {
    if (selectedLoc) {
      await api.getWeather(selectedLoc, true);
    } else if (locations[0]) {
      await api.getWeather(locations[0].id, true);
    }
    await load();
  };

  const chartData = records.slice(-20).map((r) => ({
    name: `${r.location_name.split(' ')[0]} ${new Date(r.observed_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`,
    rain_24h: r.rain_24h_mm ?? 0,
    forecast_6h: r.forecast_rain_6h_mm ?? 0,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Weather &amp; Rainfall Analytics</h1>
          <p className="text-sm text-slate-400">Live Open-Meteo precipitation, 6h–24h forecasts, temperature, and humidity.</p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={selectedLoc}
            onChange={(e) => setSelectedLoc(e.target.value)}
            className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm"
          >
            <option value="">All Locations</option>
            {locations.map((l) => (
              <option key={l.id} value={l.id}>{l.name} ({l.state})</option>
            ))}
          </select>
          <button onClick={handleRefresh} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs bg-sky-600 text-white hover:bg-sky-500">
            <RefreshCw className="w-3.5 h-3.5" /> Sync Open-Meteo
          </button>
        </div>
      </div>

      <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 h-80">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
            <Legend />
            <Bar dataKey="rain_24h" name="24h Rainfall (mm)" fill="#38bdf8" />
            <Bar dataKey="forecast_6h" name="6h Forecast (mm)" fill="#818cf8" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2 pr-4">Location</th>
              <th className="py-2 pr-4">Status</th>
              <th className="py-2 pr-4">1h Rain</th>
              <th className="py-2 pr-4">6h Rain</th>
              <th className="py-2 pr-4">24h Rain</th>
              <th className="py-2 pr-4">6h Forecast</th>
              <th className="py-2 pr-4">Temp / Humidity</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {records.slice(-15).reverse().map((r) => (
              <tr key={r.id}>
                <td className="py-2 pr-4 font-medium">{r.location_name}</td>
                <td className="py-2 pr-4"><QualityBadge status={r.data_quality_status} /></td>
                <td className="py-2 pr-4">{r.rain_1h_mm ?? 'N/A'} mm</td>
                <td className="py-2 pr-4">{r.rain_6h_mm ?? 'N/A'} mm</td>
                <td className="py-2 pr-4">{r.rain_24h_mm ?? 'N/A'} mm</td>
                <td className="py-2 pr-4">{r.forecast_rain_6h_mm ?? 'N/A'} mm</td>
                <td className="py-2 pr-4">{r.temperature_c ?? '—'}°C / {r.relative_humidity ?? '—'}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
