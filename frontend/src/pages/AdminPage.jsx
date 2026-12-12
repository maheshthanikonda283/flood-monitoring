import React, { useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { api, getStoredUser } from '../services/api';

export default function AdminPage() {
  const [logs, setLogs] = useState([]);
  const [locations, setLocations] = useState([]);
  const [alertLoc, setAlertLoc] = useState('');
  const [alertRisk, setAlertRisk] = useState('HIGH');
  const [alertTitle, setAlertTitle] = useState('');
  const [alertMsg, setAlertMsg] = useState('');
  const [statusMsg, setStatusMsg] = useState('');
  const user = getStoredUser();

  const load = async () => {
    const [l, locs] = await Promise.all([api.getAuditLogs(), api.getLocations()]);
    setLogs(l);
    setLocations(locs);
    if (locs[0] && !alertLoc) setAlertLoc(String(locs[0].id));
  };

  useEffect(() => {
    load();
  }, []);

  const handleRetrain = async () => {
    setStatusMsg('');
    try {
      await api.retrainModels();
      setStatusMsg('Models retrained and evaluation metrics updated.');
      await load();
    } catch (err) {
      setStatusMsg(`Retrain failed: ${err.message} (Admin login required)`);
    }
  };

  const handleManualAlert = async (e) => {
    e.preventDefault();
    setStatusMsg('');
    try {
      await api.createAlert({
        location_id: Number(alertLoc),
        risk_level: alertRisk,
        title: alertTitle,
        message: alertMsg,
      });
      setAlertTitle('');
      setAlertMsg('');
      setStatusMsg('Manual advisory alert created and broadcast.');
      await load();
    } catch (err) {
      setStatusMsg(`Alert creation failed: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Admin Operations Console</h1>
          <p className="text-sm text-slate-400">Manual advisory issuance, ML model retraining, and system audit trail.</p>
        </div>
        <button
          onClick={handleRetrain}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-500"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Retrain ML Models
        </button>
      </div>

      {statusMsg && <div className="p-3 rounded-lg bg-sky-500/15 border border-sky-500/30 text-sky-300 text-xs">{statusMsg}</div>}
      {!user && <div className="p-3 rounded-lg bg-amber-500/15 border border-amber-500/30 text-amber-300 text-xs">Sign in as Admin (`admin@floodguard.in`) to issue manual alerts or retrain models.</div>}

      <form onSubmit={handleManualAlert} className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-3">
        <h2 className="font-semibold">Issue Manual Advisory Alert</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <select value={alertLoc} onChange={(e) => setAlertLoc(e.target.value)} className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm">
            {locations.map((l) => (
              <option key={l.id} value={l.id}>{l.name} ({l.state})</option>
            ))}
          </select>
          <select value={alertRisk} onChange={(e) => setAlertRisk(e.target.value)} className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm">
            <option value="MODERATE">MODERATE</option>
            <option value="HIGH">HIGH</option>
            <option value="CRITICAL">CRITICAL</option>
          </select>
          <input
            type="text"
            required
            placeholder="Advisory title"
            value={alertTitle}
            onChange={(e) => setAlertTitle(e.target.value)}
            className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
          />
        </div>
        <textarea
          required
          rows={2}
          placeholder="Advisory message & preparedness instructions..."
          value={alertMsg}
          onChange={(e) => setAlertMsg(e.target.value)}
          className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
        />
        <button type="submit" className="px-4 py-2 rounded-lg bg-sky-600 text-white text-xs font-semibold hover:bg-sky-500">
          Publish Advisory
        </button>
      </form>

      <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 overflow-x-auto">
        <h2 className="font-semibold mb-3">Recent Audit Logs</h2>
        <table className="w-full text-xs text-left">
          <thead className="text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2 pr-4">Timestamp</th>
              <th className="py-2 pr-4">Actor</th>
              <th className="py-2 pr-4">Action</th>
              <th className="py-2">Resource</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {logs.map((l) => (
              <tr key={l.id}>
                <td className="py-2 pr-4">{new Date(l.created_at).toLocaleString()}</td>
                <td className="py-2 pr-4">{l.actor_email || 'system'}</td>
                <td className="py-2 pr-4 font-semibold">{l.action}</td>
                <td className="py-2">{l.resource_type} {l.resource_id ? `#${l.resource_id}` : ''}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
