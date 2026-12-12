import React, { useEffect, useState } from 'react';
import { api } from '../services/api';

export default function SettingsPage({ darkMode, setDarkMode }) {
  const [cfg, setCfg] = useState(null);

  useEffect(() => {
    api.getSystemSettings().then(setCfg);
  }, []);

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold">System Settings &amp; Thresholds</h1>
        <p className="text-sm text-slate-400">Active backend configuration, alert cooldowns, and UI preferences.</p>
      </div>

      <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 flex items-center justify-between">
        <div>
          <div className="font-semibold text-sm">Dashboard Color Theme</div>
          <div className="text-xs text-slate-400">Switch between command-center dark mode and light mode.</div>
        </div>
        <button
          onClick={() => setDarkMode(!darkMode)}
          className="px-4 py-2 rounded-lg bg-sky-600 text-white text-xs font-semibold hover:bg-sky-500"
        >
          {darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
        </button>
      </div>

      {cfg && (
        <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-3 text-sm">
          <h2 className="font-semibold">Backend Configuration</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded bg-slate-950/60 border border-slate-800">
              <div className="text-slate-400">Weather Cache TTL</div>
              <div className="font-semibold text-base">{cfg.weather_cache_ttl_seconds}s</div>
            </div>
            <div className="p-3 rounded bg-slate-950/60 border border-slate-800">
              <div className="text-slate-400">Sensor Simulation Interval</div>
              <div className="font-semibold text-base">{cfg.sensor_simulation_interval_seconds}s</div>
            </div>
            <div className="p-3 rounded bg-slate-950/60 border border-slate-800">
              <div className="text-slate-400">Duplicate Alert Cooldown</div>
              <div className="font-semibold text-base">{cfg.duplicate_alert_cooldown_minutes} min</div>
            </div>
            <div className="p-3 rounded bg-slate-950/60 border border-slate-800">
              <div className="text-slate-400">Data Staleness Limit</div>
              <div className="font-semibold text-base">{cfg.data_stale_minutes} min</div>
            </div>
            <div className="p-3 rounded bg-slate-950/60 border border-slate-800 sm:col-span-2">
              <div className="text-slate-400 mb-1">Prototype Risk Probability Bands</div>
              <div>
                LOW: 0–{(cfg.risk_thresholds.moderate * 100).toFixed(0)}% · MODERATE: {(cfg.risk_thresholds.moderate * 100).toFixed(0)}–{(cfg.risk_thresholds.high * 100).toFixed(0)}% · HIGH: {(cfg.risk_thresholds.high * 100).toFixed(0)}–{(cfg.risk_thresholds.critical * 100).toFixed(0)}% · CRITICAL: ≥{(cfg.risk_thresholds.critical * 100).toFixed(0)}%
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
