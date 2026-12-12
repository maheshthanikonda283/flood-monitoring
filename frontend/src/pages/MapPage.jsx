import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import IndiaFloodMap from '../maps/IndiaFloodMap';

export default function MapPage({ liveTick }) {
  const [zones, setZones] = useState([]);
  const [stateFilter, setStateFilter] = useState('');
  const [riskFilter, setRiskFilter] = useState('');
  const [search, setSearch] = useState('');
  const [showShelters, setShowShelters] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams();
    if (stateFilter) params.set('state', stateFilter);
    if (riskFilter) params.set('risk_level', riskFilter);
    const qs = params.toString() ? `?${params.toString()}` : '';
    api.getMapRiskZones(qs).then((res) => setZones(res.zones || [])).catch(() => {});
  }, [stateFilter, riskFilter, liveTick]);

  const filtered = zones.filter(
    (z) =>
      !search ||
      z.name.toLowerCase().includes(search.toLowerCase()) ||
      z.state.toLowerCase().includes(search.toLowerCase()) ||
      z.basin_name.toLowerCase().includes(search.toLowerCase())
  );

  const states = [...new Set(zones.map((z) => z.state))];

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">India Flood-Risk &amp; Basin Map</h1>
          <p className="text-sm text-slate-400">Interactive station markers, emergency shelters, and river basin risk filters.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="text"
            placeholder="Search city, state, basin..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-sm"
          />
          <select
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-sm"
          >
            <option value="">All States</option>
            {states.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-sm"
          >
            <option value="">All Risk Levels</option>
            <option value="LOW">LOW</option>
            <option value="MODERATE">MODERATE</option>
            <option value="HIGH">HIGH</option>
            <option value="CRITICAL">CRITICAL</option>
          </select>
          <label className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 cursor-pointer">
            <input type="checkbox" checked={showShelters} onChange={(e) => setShowShelters(e.target.checked)} />
            Show Shelters
          </label>
        </div>
      </div>

      <IndiaFloodMap zones={filtered} showShelters={showShelters} height="620px" />
    </div>
  );
}
