import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { TrendingUp, Info } from 'lucide-react';
import { api } from '../services/api';
import { RiskBadge } from '../components/RiskBadge';

export default function ProjectionsPage() {
  const [scenario, setScenario] = useState('ssp2_45');
  const [selectedLoc, setSelectedLoc] = useState('');
  const [allLocations, setAllLocations] = useState([]);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getLocations().then(setAllLocations).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    api
      .get10YearProjections(scenario, selectedLoc)
      .then((res) => setData(res))
      .finally(() => setLoading(false));
  }, [scenario, selectedLoc]);

  const yearlyChart = (data?.aggregate_yearly || []).map((y) => ({
    year: y.year,
    prob_pct: Number((y.avg_flood_probability * 100).toFixed(1)),
    rain_index: y.avg_extreme_rainfall_index,
    pop_lakhs: Number((y.total_population_at_risk / 100000).toFixed(2)),
  }));

  const milestoneData =
    yearlyChart.length >= 11
      ? [yearlyChart[0], yearlyChart[5], yearlyChart[10]]
      : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <TrendingUp className="w-6 h-6 text-sky-400" />
            10-Year Flood Risk Outlook (2026–2036)
          </h1>
          <p className="text-sm text-slate-400">
            Climate-scenario stress projections extending live 2026 baselines across the next decade.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={scenario}
            onChange={(e) => setScenario(e.target.value)}
            className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm"
          >
            <option value="baseline">Historical Trend (Baseline)</option>
            <option value="ssp2_45">Moderate Warming (SSP2-4.5)</option>
            <option value="ssp5_85">High Emissions (SSP5-8.5)</option>
          </select>

          <select
            value={selectedLoc}
            onChange={(e) => setSelectedLoc(e.target.value)}
            className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm"
          >
            <option value="">All India Basins</option>
            {allLocations.map((l) => (
              <option key={l.id} value={l.id}>
                {l.name} ({l.state})
              </option>
            ))}
          </select>
        </div>
      </div>

      {data && (
        <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs flex items-start gap-2">
          <Info className="w-4 h-4 shrink-0 mt-0.5" />
          <div>
            <strong>{data.scenario_meta?.label}:</strong> {data.scenario_meta?.description} — {data.disclaimer}
          </div>
        </div>
      )}

      {loading || !data ? (
        <div className="text-sm text-slate-400">Calculating 2026–2036 climate stress projections...</div>
      ) : (
        <>
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-2">
              <h2 className="font-semibold text-sm">Projected Annual Flood Probability (%) · 2026–2036</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={yearlyChart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="year" tick={{ fill: '#94a3b8', fontSize: 12 }} />
                    <YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
                    <Legend />
                    <Area
                      type="monotone"
                      dataKey="prob_pct"
                      name="Flood Probability (%)"
                      stroke="#f97316"
                      fill="#f97316"
                      fillOpacity={0.22}
                      strokeWidth={2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-2">
              <h2 className="font-semibold text-sm">Population at Risk (Lakhs) · 2026 vs 2031 vs 2036</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={milestoneData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="year" tick={{ fill: '#94a3b8', fontSize: 12 }} />
                    <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
                    <Legend />
                    <Bar dataKey="pop_lakhs" name="Exposed Population (Lakhs)" fill="#38bdf8" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 overflow-x-auto">
            <h2 className="font-semibold text-base mb-3">Basin-by-Basin 2026 → 2036 Trajectory</h2>
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 pr-4">Location</th>
                  <th className="py-2 pr-4">State / Basin</th>
                  <th className="py-2 pr-4">2026 Prob</th>
                  <th className="py-2 pr-4">2031 Prob</th>
                  <th className="py-2 pr-4">2036 Prob</th>
                  <th className="py-2 pr-4">10-Yr Delta</th>
                  <th className="py-2 pr-4">2036 Risk</th>
                  <th className="py-2">Top Adaptation Priority</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {data.locations.map((loc) => (
                  <tr key={loc.location_id} className="hover:bg-slate-800/30">
                    <td className="py-2.5 pr-4 font-medium">{loc.name}</td>
                    <td className="py-2.5 pr-4 text-slate-400">
                      {loc.state} · {loc.basin_name}
                    </td>
                    <td className="py-2.5 pr-4">{(loc.prob_2026 * 100).toFixed(1)}%</td>
                    <td className="py-2.5 pr-4">{(loc.prob_2031 * 100).toFixed(1)}%</td>
                    <td className="py-2.5 pr-4 font-semibold">{(loc.prob_2036 * 100).toFixed(1)}%</td>
                    <td className="py-2.5 pr-4 text-orange-400">+{loc.delta_pct_points} pts</td>
                    <td className="py-2.5 pr-4">
                      <RiskBadge level={loc.risk_2036} />
                    </td>
                    <td className="py-2.5 text-xs text-slate-300">{loc.adaptation_steps?.[0]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
