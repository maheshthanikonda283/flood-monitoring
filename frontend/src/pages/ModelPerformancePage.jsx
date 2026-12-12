import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../services/api';

export default function ModelPerformancePage() {
  const [metrics, setMetrics] = useState([]);

  useEffect(() => {
    api.getModelPerformance().then(setMetrics);
  }, []);

  const latestByModel = [];
  const seen = new Set();
  for (const m of metrics) {
    if (!seen.has(m.model_name)) {
      seen.add(m.model_name);
      latestByModel.push(m);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">ML Model Evaluation &amp; Calibration</h1>
        <p className="text-sm text-slate-400">
          Chronological time-aware evaluation (zero future leakage). Labeled as experimental hydrological benchmark.
        </p>
      </div>

      <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 h-72">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={latestByModel}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="model_name" tick={{ fill: '#94a3b8', fontSize: 12 }} />
            <YAxis domain={[0, 1]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
            <Legend />
            <Bar dataKey="recall" name="Recall" fill="#10b981" />
            <Bar dataKey="precision" name="Precision" fill="#38bdf8" />
            <Bar dataKey="pr_auc" name="PR-AUC" fill="#818cf8" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {latestByModel.map((m) => (
          <div key={m.id} className={`p-4 rounded-xl border space-y-2 ${m.is_active ? 'bg-sky-950/30 border-sky-500/50' : 'bg-slate-900/70 border-slate-800'}`}>
            <div className="flex items-center justify-between">
              <span className="font-bold text-base uppercase">{m.model_name.replace('_', ' ')}</span>
              {m.is_active && (
                <span className="text-[11px] px-2 py-0.5 rounded bg-sky-500/20 text-sky-300 border border-sky-500/40">ACTIVE</span>
              )}
            </div>
            <div className="text-xs text-slate-400">{m.training_status}</div>
            <div className="grid grid-cols-2 gap-2 text-xs pt-2">
              <div>Recall: <strong>{m.recall}</strong></div>
              <div>Precision: <strong>{m.precision}</strong></div>
              <div>F1 Score: <strong>{m.f1_score}</strong></div>
              <div>ROC-AUC: <strong>{m.roc_auc}</strong></div>
              <div>PR-AUC: <strong>{m.pr_auc}</strong></div>
              <div>Brier Score: <strong>{m.brier_score}</strong></div>
              <div>False Alarm Rate: <strong>{m.false_alarm_rate}</strong></div>
              <div>Test Samples: <strong>{m.test_samples}</strong></div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
