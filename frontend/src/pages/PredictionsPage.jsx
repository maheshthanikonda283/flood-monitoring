import React, { useEffect, useState } from 'react';
import { Play } from 'lucide-react';
import { api } from '../services/api';
import { QualityBadge, RiskBadge } from '../components/RiskBadge';

export default function PredictionsPage({ liveTick }) {
  const [predictions, setPredictions] = useState([]);
  const [horizon, setHorizon] = useState('6h');
  const [running, setRunning] = useState(false);

  const load = () => api.getPredictions(40).then(setPredictions);
  useEffect(() => {
    load();
  }, [liveTick]);

  const handleRun = async () => {
    setRunning(true);
    try {
      await api.runPredictions({ forecast_horizon: horizon });
      await load();
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">AI Flood Prediction Results</h1>
          <p className="text-sm text-slate-400">
            Calibrated experimental ML forecasts with contributing hydrological factors and data-quality guards.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select value={horizon} onChange={(e) => setHorizon(e.target.value)} className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm">
            <option value="current">Current</option>
            <option value="3h">Next 3h</option>
            <option value="6h">Next 6h</option>
            <option value="12h">Next 12h</option>
            <option value="24h">Next 24h</option>
          </select>
          <button
            onClick={handleRun}
            disabled={running}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-sky-600 text-white text-xs font-semibold hover:bg-sky-500 disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" /> {running ? 'Running...' : 'Run All Locations'}
          </button>
        </div>
      </div>

      <div className="space-y-3">
        {predictions.map((p) => (
          <div key={p.id} className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="font-semibold">{p.location_name}</span>
                <span className="text-xs text-slate-400">({p.state}) · {p.model_name} · {p.forecast_horizon}</span>
              </div>
              <div className="flex items-center gap-2">
                <QualityBadge status={p.data_quality_status} />
                <span className="text-sm font-bold">{(p.flood_probability * 100).toFixed(1)}%</span>
                <RiskBadge level={p.risk_level} />
              </div>
            </div>
            <p className="text-xs text-slate-300">{p.explanation}</p>
            <div className="flex flex-wrap gap-2 pt-1">
              {(p.contributing_factors || []).map((f, idx) => (
                <span key={idx} className="px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-[11px] text-slate-300">
                  {f.factor}: <strong>{f.value}</strong>
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
