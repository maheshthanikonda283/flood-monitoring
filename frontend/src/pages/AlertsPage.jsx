import React, { useEffect, useState } from 'react';
import { CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';
import { RiskBadge } from '../components/RiskBadge';

export default function AlertsPage({ liveTick }) {
  const [alerts, setAlerts] = useState([]);
  const [statusFilter, setStatusFilter] = useState('');

  const load = () => api.getAlerts(statusFilter).then(setAlerts);
  useEffect(() => {
    load();
  }, [statusFilter, liveTick]);

  const handleAck = async (id) => {
    await api.acknowledgeAlert(id);
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Early Warning Alert Center</h1>
          <p className="text-sm text-slate-400">
            Automated &amp; manual advisories with duplicate suppression. Always follow official IMD, CWC &amp; NDMA orders.
          </p>
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="ACTIVE">ACTIVE</option>
          <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
        </select>
      </div>

      <div className="space-y-4">
        {alerts.length === 0 ? (
          <div className="p-8 text-center rounded-xl bg-slate-900/70 border border-slate-800 text-slate-400 text-sm">
            No alerts match the selected filter.
          </div>
        ) : (
          alerts.map((a) => (
            <div key={a.id} className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <RiskBadge level={a.risk_level} />
                  <h3 className="font-semibold">{a.title}</h3>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300">{a.status}</span>
                  {a.status === 'ACTIVE' && (
                    <button
                      onClick={() => handleAck(a.id)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-600 text-white text-xs hover:bg-emerald-500"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" /> Acknowledge
                    </button>
                  )}
                </div>
              </div>
              <p className="text-sm text-slate-200">{a.message}</p>
              <div className="text-xs text-slate-400">
                River Status: {a.river_level_status} · Rain: {a.current_rainfall_mm ?? 0} mm · Channels: {(a.channels_dispatched || []).join(', ')}
              </div>
              <div className="text-xs text-amber-300/90 bg-amber-500/10 p-2 rounded border border-amber-500/20">
                {a.official_guidance}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
