# FloodGuard AI — Setup & Deployment Guide

## 1. Local Development
1. Copy `.env.example` to `.env` and set a strong `SECRET_KEY`.
2. Backend:
   - `cd floodguard-ai/backend`
   - `.\.venv\Scripts\Activate.ps1`
   - `python ..\scripts\train_model.py`
   - `uvicorn app.main:app --reload --port 8000`
3. Frontend:
   - `cd floodguard-ai/frontend`
   - `npm.cmd install`
   - `npm.cmd run dev`

## 2. Docker Compose Deployment
```bash
cd floodguard-ai
docker compose up --build -d
```
This starts PostgreSQL 16 (with persistent volume `pg_data`), the FastAPI backend with healthcheck, and the Nginx-served React frontend.

## 3. Cloud Deployment (Render / AWS)
- Deploy `backend/Dockerfile` as a Web Service with `DATABASE_URL` pointing to managed PostgreSQL and `SECRET_KEY` configured.
- Deploy `frontend/Dockerfile` or static `frontend/dist` with `VITE_API_BASE_URL` and `VITE_WS_URL` pointing to your backend domain.
