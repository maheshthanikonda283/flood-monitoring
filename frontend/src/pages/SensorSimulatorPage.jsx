import React, { useEffect, useState } from 'react';
import { Cpu, Play, WifiOff, Zap } from 'lucide-react';
import { api } from '../services/api';
import { QualityBadge } from '../components/RiskBadge';

export default function SensorSimulatorPage({ liveTick }) {
  const [stations, setStations] = useState([]);
  const [message, setMessage] = useState('');

  const load = () => api.getSensors().then(setStations);
  useEffect(() => {
    load();
  }, [liveTick]);

  const handleControl = async (stationId, payload, label) => {
    setMessage('');
    const res = await api.controlSensor(stationId, payload);
    setMessage(`${label}: ${res.station.station_code} -> Risk ${res.prediction?.risk_level || 'N/A'}`);
    await load();
  };

  const handleGlobalTick = async () => {
    const res = await api.simulateTick();
    setMessage(`Simulated tick generated ${res.readings_generated} station readings.`);
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Virtual IoT Sensor Simulator</h1>
          <p className="text-sm text-slate-400">
            Inject rainfall surges, river-level spikes, missing packets, or sensor failures to test early warnings.
          </p>
        </div>
        <button
          onClick={handleGlobalTick}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-sky-600 text-white text-xs font-semibold hover:bg-sky-500"
        >
          <Play className="w-3.5 h-3.5" /> Run Simulation Tick
        </button>
      </div>

      {message && (
        <div className="p-3 rounded-lg bg-sky-500/15 border border-sky-500/30 text-sky-300 text-xs">{message}</div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {stations.map((st) => (
          <div key={st.id} className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Cpu className="w-4 h-4 text-sky-400" />
                <span className="font-semibold text-sm">{st.name}</span>
              </div>
              <QualityBadge status={st.latest_reading?.data_quality_status || st.status} simulated={true} />
            </div>

            <div className="text-xs text-slate-400 flex flex-wrap gap-3">
              <span>Level: <strong className="text-slate-100">{st.latest_reading?.water_level_m ?? 'OFFLINE'}m</strong></span>
              <span>Danger: <strong className="text-rose-400">{st.danger_threshold_m}m</strong></span>
              <span>MQTT: <code className="text-slate-300">{st.mqtt_topic}</code></span>
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                onClick={() => handleControl(st.id, { inject_rainfall_mm: 95, inject_water_level_spike_m: 2.8 }, 'Surge Injected')}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded bg-orange-600/90 text-white text-xs hover:bg-orange-500"
              >
                <Zap className="w-3.5 h-3.5" /> Simulate Flood Surge
              </button>
              <button
                onClick={() => handleControl(st.id, { simulate_missing: true }, 'Missing Packet')}
                className="px-2.5 py-1.5 rounded bg-amber-600/80 text-white text-xs hover:bg-amber-500"
              >
                Drop Packet
              </button>
              {st.status === 'OFFLINE' ? (
                <button
                  onClick={() => handleControl(st.id, { status: 'ONLINE', simulate_failure: false }, 'Restored Online')}
                  className="px-2.5 py-1.5 rounded bg-emerald-600 text-white text-xs hover:bg-emerald-500"
                >
                  Restore Online
                </button>
              ) : (
                <button
                  onClick={() => handleControl(st.id, { simulate_failure: true }, 'Sensor Offline')}
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded bg-rose-600/80 text-white text-xs hover:bg-rose-500"
                >
                  <WifiOff className="w-3.5 h-3.5" /> Simulate Failure
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
