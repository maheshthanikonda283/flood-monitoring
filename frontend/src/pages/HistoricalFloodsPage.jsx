import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../services/api';
import { RiskBadge } from '../components/RiskBadge';

export default function HistoricalFloodsPage() {
  const [events, setEvents] = useState([]);
  const [stateFilter, setStateFilter] = useState('');

  useEffect(() => {
    api.getHistoricalFloods(stateFilter).then(setEvents);
  }, [stateFilter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Historical Flood Events (India)</h1>
          <p className="text-sm text-slate-400">Documented major riverine &amp; monsoon flood benchmarks across Indian basins.</p>
        </div>
        <input
          type="text"
          placeholder="Filter by state..."
          value={stateFilter}
          onChange={(e) => setStateFilter(e.target.value)}
          className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm"
        />
      </div>

      <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 h-72">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={events}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="state" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
            <Bar dataKey="peak_rainfall_24h_mm" name="Peak 24h Rainfall (mm)" fill="#f97316" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2 pr-4">Event</th>
              <th className="py-2 pr-4">State / Basin</th>
              <th className="py-2 pr-4">Date</th>
              <th className="py-2 pr-4">Peak 24h Rain</th>
              <th className="py-2 pr-4">Peak Level</th>
              <th className="py-2 pr-4">Severity</th>
              <th className="py-2">Source</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {events.map((ev) => (
              <tr key={ev.id}>
                <td className="py-2.5 pr-4 font-medium">{ev.event_name}</td>
                <td className="py-2.5 pr-4 text-slate-400">{ev.state} · {ev.basin_name}</td>
                <td className="py-2.5 pr-4">{new Date(ev.event_date).toLocaleDateString()}</td>
                <td className="py-2.5 pr-4">{ev.peak_rainfall_24h_mm} mm</td>
                <td className="py-2.5 pr-4">{ev.peak_water_level_m} m</td>
                <td className="py-2.5 pr-4"><RiskBadge level={ev.severity} /></td>
                <td className="py-2.5 text-xs text-slate-400">{ev.source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
