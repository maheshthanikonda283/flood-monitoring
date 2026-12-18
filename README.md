# FloodGuard AI — Intelligent Flood Prediction & Early Warning System (India)

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2Fmaheshthanikonda283%2Fflood-monitoring)

- **GitHub Repository**: https://github.com/maheshthanikonda283/flood-monitoring
- **Vercel Deployment**: Import `maheshthanikonda283/flood-monitoring` on Vercel (configured via root `vercel.json` with automatic real-time Open-Meteo streaming even without a separate backend, or connect `VITE_API_BASE_URL` / `VITE_WS_URL` to your FastAPI server).

FloodGuard AI is a full-stack real-time flood monitoring, hydrological ML prediction, and early warning web application built for Indian river basins (including 2026–2036 10-year climate-scenario projections).

## Key Features
- **Live Weather Integration**: Fetches real-time precipitation, forecasts (3h–24h), soil moisture, temperature, and humidity from **Open-Meteo** with retries, TTL caching, timestamp validation, and honest `UNAVAILABLE` fallback (never fabricates weather).
- **Simulated IoT River Gauges**: 12 configurable virtual river stations across 8 Indian basins (Brahmaputra, Kosi, Ganga, Damodar, Mahanadi, Periyar, Godavari, Krishna), clearly labeled `is_simulated=True`, with anomaly detection, failure/packet-drop simulation, and an ESP32/MQTT ingestion interface.
- **Calibrated ML Prediction Engine**: Chronological time-aware training & evaluation (`LogisticRegression`, `RandomForest`, `XGBoost`) with Precision, Recall, F1, ROC-AUC, PR-AUC, Brier Score, and calibration curves. Predictions degrade confidence or withhold output when telemetry is stale or offline.
- **Early Warning System**: Configurable risk bands (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`), duplicate-alert suppression, acknowledgement workflow, and SMTP/SMS webhook hooks. Includes explicit guidance to follow official IMD, CWC, and NDMA advisories.
- **Interactive React Dashboard**: 13 views including an interactive Leaflet India Flood Map, Recharts analytics, Sensor Simulator console, and live WebSocket (`/ws/live`) updates.

## Quick Start (Local Development)

### 1. Backend Setup
```powershell
cd "floodguard-ai\backend"
.\.venv\Scripts\Activate.ps1
python ..\scripts\train_model.py
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```powershell
cd "floodguard-ai\frontend"
npm.cmd run dev
```

Open `http://localhost:5173` in your browser.
- **Demo Operator**: `operator@floodguard.in` / `Operator@123`
- **Demo Admin**: `admin@floodguard.in` / `Admin@123`

## Docker Deployment
```bash
docker compose up --build
```

## Running Tests
```powershell
cd "floodguard-ai\backend"
.\.venv\Scripts\pytest.exe -v
```
