# FloodGuard AI Architecture

```
DATA SOURCES
  |-- Open-Meteo Weather & Elevation APIs
  |-- Simulated IoT River Gauges (12 stations, ESP32/MQTT-ready)
  |-- Geographical & Basin Metadata (8 Indian River Basins)
        |
DATA COLLECTION & VALIDATION LAYER
  |-- weather_service.py (TTL cache, retries, timestamp freshness check)
  |-- simulator.py (gradual changes, rainfall coupling, anomaly detection)
        |
ML PREDICTION & RISK ENGINE
  |-- pipeline.py (chronological split, CalibratedClassifierCV, RF/XGB/LR)
  |-- prediction_service.py (14 features, confidence degradation on stale/missing data)
        |
APPLICATION BACKEND (FastAPI + SQLAlchemy + WebSockets)
  |-- 12 relational tables (SQLite local / PostgreSQL production)
  |-- REST APIs + WS /ws/live
        |
EARLY WARNING & FRONTEND (React + Vite + Tailwind + Leaflet + Recharts)
  |-- alert_engine.py (duplicate suppression, email/SMS hooks, acknowledgement)
  |-- 13-page disaster command center UI
```
