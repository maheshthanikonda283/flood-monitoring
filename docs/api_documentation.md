# FloodGuard AI — REST & WebSocket API Reference

Interactive Swagger UI is available at `http://localhost:8000/docs` when running the backend.

## Authentication
- `POST /api/auth/register` — Register operator/viewer account, returns JWT.
- `POST /api/auth/login` — Authenticate and receive JWT bearer token.
- `GET /api/auth/me` — Current user profile.

## Monitoring & Telemetry
- `GET /api/health` — Service health, monitored location count, active alerts.
- `GET /api/locations` — List monitored Indian locations (`?state=`, `?search=`).
- `GET /api/locations/{id}` — Full telemetry, weather, sensor, prediction, and shelters for a location.
- `GET /api/weather/{location_id}?refresh=true` — Latest or live-refreshed Open-Meteo weather observation.
- `GET /api/sensors` — All virtual river gauge stations and latest readings.
- `GET /api/sensors/{sensor_id}` — Station metadata and recent time-series readings.
- `POST /api/sensors/{sensor_id}/control` — Simulate rainfall surge, water spike, packet drop, or failure.
- `POST /api/sensors/simulate-tick` — Trigger one simulation tick across all stations.

## Predictions & Alerts
- `GET /api/predictions` — Recent flood predictions.
- `GET /api/predictions/{location_id}` — Prediction history for a location.
- `POST /api/predictions/run` — Execute real-time prediction pipeline (`location_id`, `forecast_horizon`).
- `GET /api/alerts` — List alerts (`?status=ACTIVE|ACKNOWLEDGED`).
- `POST /api/alerts` — Issue manual advisory (authenticated).
- `PATCH /api/alerts/{alert_id}/acknowledge` — Acknowledge an active alert.

## Analytics, Map & Admin
- `GET /api/analytics/rainfall` — Rainfall time-series across locations.
- `GET /api/analytics/water-levels` — River water-level time-series.
- `GET /api/analytics/historical-floods` — Documented historical Indian flood events.
- `GET /api/model/performance` — Evaluation metrics (Precision, Recall, F1, ROC-AUC, PR-AUC, Brier).
- `POST /api/model/retrain` — Retrain and re-evaluate ML models (Admin only).
- `GET /api/map/risk-zones` — Geo-coordinates, risk levels, and shelters for India map.
- `WS /ws/live` — Real-time WebSocket stream for sensor, prediction, and alert events.
