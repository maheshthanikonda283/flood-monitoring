import React from 'react';

const RISK_STYLES = {
  LOW: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  MODERATE: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  HIGH: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  CRITICAL: 'bg-rose-500/20 text-rose-400 border-rose-500/40',
  UNKNOWN: 'bg-slate-500/20 text-slate-300 border-slate-500/40',
};

export function RiskBadge({ level }) {
  const key = (level || 'UNKNOWN').toUpperCase();
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${RISK_STYLES[key] || RISK_STYLES.UNKNOWN}`}>
      {key}
    </span>
  );
}

export function QualityBadge({ status, simulated = false }) {
  const isOk = status === 'VALID';
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium border ${
      isOk ? 'bg-sky-500/10 text-sky-400 border-sky-500/30' : 'bg-rose-500/15 text-rose-400 border-rose-500/30'
    }`}>
      {simulated ? 'SIMULATED' : 'LIVE'} · {status || 'UNKNOWN'}
    </span>
  );
}
