import React, { useEffect, useState } from 'react';
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../services/api';
import { QualityBadge } from '../components/RiskBadge';

export default function RiverMonitoringPage({ liveTick }) {
  const [stations, setStations] = useState([]);
  const [selectedStation, setSelectedStation] = useState('');
  const [series, setSeries] = useState([]);

  useEffect(() => {
    api.getSensors().then(setStations);
    api.getWaterLevelAnalytics(selectedStation).then(setSeries);
  }, [selectedStation, liveTick]);

  const chartData = series.slice(-25).map((s) => ({
    time: new Date(s.recorded_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
    level: s.water_level_m,
    danger: s.danger_threshold_m,
    warning: s.warning_threshold_m,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">River Water-Level Monitoring</h1>
          <p className="text-sm text-slate-400">
            Virtual river gauge telemetry (clearly labeled as simulated; ESP32/MQTT-ready schema).
          </p>
        </div>
        <select
          value={selectedStation}
          onChange={(e) => setSelectedStation(e.target.value)}
          className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm"
        >
          <option value="">All Stations</option>
          {stations.map((s) => (
            <option key={s.id} value={s.id}>{s.name} ({s.river_name})</option>
          ))}
        </select>
      </div>

      {selectedStation && (
        <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="time" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} domain={['auto', 'auto']} />
              <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
              <Line type="monotone" dataKey="level" name="Water Level (m)" stroke="#38bdf8" strokeWidth={2} />
              <Line type="monotone" dataKey="warning" name="Warning (m)" stroke="#f59e0b" strokeDasharray="4 4" dot={false} />
              <Line type="monotone" dataKey="danger" name="Danger (m)" stroke="#f43f5e" strokeDasharray="4 4" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {stations.map((st) => {
          const r = st.latest_reading;
          return (
            <div key={st.id} className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <div className="font-semibold text-sm">{st.name}</div>
                <QualityBadge status={r?.data_quality_status || st.status} simulated={st.is_simulated} />
              </div>
              <div className="text-xs text-slate-400">{st.station_code} · River {st.river_name}</div>
              <div className="grid grid-cols-3 gap-2 pt-2 text-xs">
                <div>
                  <div className="text-slate-400">Current</div>
                  <div className="font-bold text-base">{r?.water_level_m != null ? `${r.water_level_m}m` : 'OFFLINE'}</div>
                </div>
                <div>
                  <div className="text-slate-400">Warning</div>
                  <div className="font-semibold text-amber-400">{st.warning_threshold_m}m</div>
                </div>
                <div>
                  <div className="text-slate-400">Danger</div>
                  <div className="font-semibold text-rose-400">{st.danger_threshold_m}m</div>
                </div>
              </div>
              <div className="text-[11px] text-slate-400">
                Rate: {r?.rate_of_change_m_hr ?? '—'} m/hr · Signal: {st.signal_strength_dbm} dBm
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
