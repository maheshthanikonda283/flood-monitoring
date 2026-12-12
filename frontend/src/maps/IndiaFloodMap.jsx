import React from 'react';
import { Link } from 'react-router-dom';
import { CircleMarker, MapContainer, Popup, TileLayer, Tooltip } from 'react-leaflet';
import { RiskBadge } from '../components/RiskBadge';

const RISK_COLORS = {
  LOW: '#10b981',
  MODERATE: '#f59e0b',
  HIGH: '#f97316',
  CRITICAL: '#f43f5e',
  UNKNOWN: '#64748b',
};

export default function IndiaFloodMap({ zones = [], showShelters = true, height = '460px' }) {
  return (
    <div style={{ height }} className="w-full rounded-xl overflow-hidden border border-slate-800 relative">
      <MapContainer center={[22.3, 82.8]} zoom={5} scrollWheelZoom={true}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {zones.map((z) => {
          const color = RISK_COLORS[z.risk_level] || RISK_COLORS.UNKNOWN;
          return (
            <React.Fragment key={z.location_id}>
              <CircleMarker
                center={[z.latitude, z.longitude]}
                radius={z.risk_level === 'CRITICAL' ? 13 : z.risk_level === 'HIGH' ? 11 : 9}
                pathOptions={{ color, fillColor: color, fillOpacity: 0.65, weight: 2 }}
              >
                <Tooltip direction="top" offset={[0, -8]}>
                  <span className="font-semibold">{z.name}</span> ({z.state}) · {z.risk_level}
                </Tooltip>
                <Popup maxWidth={280}>
                  <div className="text-slate-900 space-y-1.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <strong className="text-sm">{z.name}</strong>
                      <RiskBadge level={z.risk_level} />
                    </div>
                    <p className="text-slate-600">{z.district}, {z.state} · {z.basin_name}</p>
                    <div className="grid grid-cols-2 gap-1 pt-1 border-t border-slate-200">
                      <div>Flood Prob: <strong>{(z.flood_probability * 100).toFixed(1)}%</strong></div>
                      <div>Confidence: <strong>{(z.model_confidence * 100).toFixed(0)}%</strong></div>
                      <div>Rain (24h): <strong>{z.rain_24h_mm ?? 'N/A'} mm</strong></div>
                      <div>Water Level: <strong>{z.water_level_m ?? 'N/A'} m</strong></div>
                    </div>
                    <p className="text-[11px] text-slate-500">
                      Sensor: {z.sensor_status} ({z.is_simulated_sensor ? 'Simulated Gauge' : 'Hardware'})
                    </p>
                    <Link
                      to={`/locations/${z.location_id}`}
                      className="inline-block mt-1 px-2.5 py-1 rounded bg-sky-600 text-white font-medium hover:bg-sky-500"
                    >
                      Open Location Details →
                    </Link>
                  </div>
                </Popup>
              </CircleMarker>

              {showShelters &&
                (z.shelters || []).map((s) => (
                  <CircleMarker
                    key={`shelter-${s.id}`}
                    center={[s.latitude, s.longitude]}
                    radius={5}
                    pathOptions={{ color: '#0ea5e9', fillColor: '#38bdf8', fillOpacity: 0.85, weight: 1.5 }}
                  >
                    <Popup>
                      <div className="text-xs text-slate-900">
                        <strong>Emergency Shelter</strong>
                        <div>{s.name}</div>
                        <div>Capacity: {s.capacity}</div>
                      </div>
                    </Popup>
                  </CircleMarker>
                ))}
            </React.Fragment>
          );
        })}
      </MapContainer>
      <div className="absolute bottom-2 left-2 z-[400] bg-slate-950/85 text-slate-200 text-[11px] px-2.5 py-1 rounded border border-slate-700">
        Markers indicate monitoring stations &amp; shelter points (not verified inundation boundaries).
      </div>
    </div>
  );
}
