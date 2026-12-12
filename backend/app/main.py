import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.alerts.alert_engine import evaluate_and_create_alert
from app.api.auth import router as auth_router
from app.api.routes import router as api_router
from app.core.config import get_settings
from app.core.logging_config import logger
from app.database.seed import seed_database
from app.database.session import Base, SessionLocal, engine
from app.ml.pipeline import MODELS_DIR, train_and_evaluate_models
from app.models.tables import Location, ModelMetric
from app.sensors.simulator import simulate_all_stations
from app.services.prediction_service import run_prediction_for_location
from app.services.weather_service import sync_location_weather
from app.services.ws_manager import ws_manager

settings = get_settings()


async def _background_monitoring_loop():
    """Periodically simulates river telemetry, refreshes weather, runs predictions, and broadcasts via WS."""
    await asyncio.sleep(2)
    while True:
        try:
            db = SessionLocal()
            try:
                locs = db.query(Location).filter(Location.is_active.is_(True)).all()
                simulate_all_stations(db)
                alerts_count = 0
                for loc in locs:
                    await sync_location_weather(db, loc, force_refresh=False)
                    pred = run_prediction_for_location(db, loc, forecast_horizon="6h")
                    alert = evaluate_and_create_alert(db, pred, loc)
                    if alert:
                        alerts_count += 1
                await ws_manager.broadcast(
                    "live_cycle_complete",
                    {
                        "locations_updated": len(locs),
                        "new_alerts": alerts_count,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    },
                )
            finally:
                db.close()
        except Exception as exc:
            logger.error(f"Background monitoring loop error: {exc}")

        await asyncio.sleep(max(settings.SENSOR_SIMULATION_INTERVAL_SECONDS, 10))


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        if not (MODELS_DIR / "evaluation_summary.json").exists() or db.query(ModelMetric).count() == 0:
            train_and_evaluate_models(db)
    finally:
        db.close()

    task = asyncio.create_task(_background_monitoring_loop())
    logger.info("FloodGuard AI backend started with live monitoring worker.")
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="FloodGuard AI — India Flood Prediction & Early Warning API",
    version="1.0.0",
    description="Real-time weather integration, simulated IoT river gauges, ML flood-risk prediction, and early warning alerts.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(api_router)


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        await websocket.send_json(
            {"event": "connected", "data": {"message": "Connected to FloodGuard AI live telemetry stream"}}
        )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
