from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.alerts.alert_engine import RECOMMENDED_STEPS_BY_RISK, evaluate_and_create_alert
from app.core.config import get_settings
from app.core.security import get_current_user, get_current_user_optional, require_admin
from app.database.session import get_db
from app.ml.pipeline import MODEL_STATUS_LABEL, train_and_evaluate_models
from app.models.tables import (
    AuditLog,
    EmergencyShelter,
    FloodAlert,
    FloodPrediction,
    HistoricalFloodEvent,
    Location,
    ModelMetric,
    RiverBasin,
    SensorReading,
    SensorStation,
    User,
    WeatherObservation,
)
from app.schemas.schemas import (
    AlertCreateRequest,
    AlertOut,
    LocationOut,
    PredictionOut,
    PredictionRunRequest,
    SensorControlRequest,
    SensorStationOut,
    WeatherOut,
)
from app.sensors.simulator import generate_reading_for_station, set_station_override, simulate_all_stations
from app.services.prediction_service import run_prediction_for_location
from app.services.projection_service import generate_10_year_projections
from app.services.weather_service import sync_location_weather
from app.services.ws_manager import ws_manager

router = APIRouter(prefix="/api", tags=["FloodGuard API"])
settings = get_settings()


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    loc_count = db.query(Location).count()
    station_count = db.query(SensorStation).count()
    active_alerts = db.query(FloodAlert).filter(FloodAlert.status == "ACTIVE").count()
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "locations_monitored": loc_count,
        "sensor_stations": station_count,
        "active_alerts": active_alerts,
        "model_status": MODEL_STATUS_LABEL,
    }


@router.get("/locations", response_model=List[LocationOut])
def list_locations(
    state: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Location)
    if state:
        q = q.filter(Location.state.ilike(f"%{state}%"))
    if search:
        q = q.filter(
            (Location.name.ilike(f"%{search}%"))
            | (Location.district.ilike(f"%{search}%"))
            | (Location.state.ilike(f"%{search}%"))
        )
    locations = q.order_by(Location.state, Location.name).all()
    out = []
    for loc in locations:
        out.append(
            LocationOut(
                id=loc.id,
                code=loc.code,
                name=loc.name,
                district=loc.district,
                state=loc.state,
                basin_id=loc.basin_id,
                basin_name=loc.basin.name if loc.basin else None,
                river_name=loc.basin.river_name if loc.basin else None,
                latitude=loc.latitude,
                longitude=loc.longitude,
                elevation_m=loc.elevation_m,
                terrain_slope_deg=loc.terrain_slope_deg,
                distance_from_river_km=loc.distance_from_river_km,
                drainage_index=loc.drainage_index,
                vulnerability_score=loc.vulnerability_score,
                population_at_risk=loc.population_at_risk,
                is_active=loc.is_active,
            )
        )
    return out


@router.get("/locations/{location_id}")
def get_location_detail(location_id: int, db: Session = Depends(get_db)):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    weather = (
        db.query(WeatherObservation)
        .filter(WeatherObservation.location_id == loc.id)
        .order_by(WeatherObservation.observed_at.desc())
        .first()
    )
    station = db.query(SensorStation).filter(SensorStation.location_id == loc.id).first()
    reading = (
        db.query(SensorReading)
        .filter(SensorReading.station_id == station.id)
        .order_by(SensorReading.recorded_at.desc())
        .first()
        if station
        else None
    )
    prediction = (
        db.query(FloodPrediction)
        .filter(FloodPrediction.location_id == loc.id)
        .order_by(FloodPrediction.predicted_at.desc())
        .first()
    )
    shelters = db.query(EmergencyShelter).filter(EmergencyShelter.location_id == loc.id).all()
    return {
        "location": LocationOut(
            id=loc.id,
            code=loc.code,
            name=loc.name,
            district=loc.district,
            state=loc.state,
            basin_id=loc.basin_id,
            basin_name=loc.basin.name if loc.basin else None,
            river_name=loc.basin.river_name if loc.basin else None,
            latitude=loc.latitude,
            longitude=loc.longitude,
            elevation_m=loc.elevation_m,
            terrain_slope_deg=loc.terrain_slope_deg,
            distance_from_river_km=loc.distance_from_river_km,
            drainage_index=loc.drainage_index,
            vulnerability_score=loc.vulnerability_score,
            population_at_risk=loc.population_at_risk,
            is_active=loc.is_active,
        ),
        "latest_weather": weather,
        "sensor_station": station,
        "latest_sensor_reading": reading,
        "latest_prediction": prediction,
        "emergency_shelters": shelters,
    }


@router.get("/weather/{location_id}", response_model=WeatherOut)
async def get_weather(
    location_id: int,
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    if refresh:
        obs = await sync_location_weather(db, loc, force_refresh=True)
    else:
        obs = (
            db.query(WeatherObservation)
            .filter(WeatherObservation.location_id == location_id)
            .order_by(WeatherObservation.observed_at.desc())
            .first()
        )
        if not obs:
            obs = await sync_location_weather(db, loc, force_refresh=False)
    return obs


@router.get("/sensors", response_model=List[SensorStationOut])
def list_sensors(db: Session = Depends(get_db)):
    stations = db.query(SensorStation).order_by(SensorStation.id).all()
    out = []
    for st in stations:
        latest = (
            db.query(SensorReading)
            .filter(SensorReading.station_id == st.id)
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )
        latest_dict = None
        if latest:
            latest_dict = {
                "id": latest.id,
                "water_level_m": latest.water_level_m,
                "previous_water_level_m": latest.previous_water_level_m,
                "rate_of_change_m_hr": latest.rate_of_change_m_hr,
                "rainfall_mm": latest.rainfall_mm,
                "soil_moisture": latest.soil_moisture,
                "sensor_health": latest.sensor_health,
                "signal_status": latest.signal_status,
                "data_quality_status": latest.data_quality_status,
                "anomaly_flag": latest.anomaly_flag,
                "anomaly_reason": latest.anomaly_reason,
                "is_simulated": latest.is_simulated,
                "source": latest.source,
                "recorded_at": latest.recorded_at,
            }
        out.append(
            SensorStationOut(
                id=st.id,
                station_code=st.station_code,
                name=st.name,
                location_id=st.location_id,
                river_name=st.river_name,
                latitude=st.latitude,
                longitude=st.longitude,
                baseline_level_m=st.baseline_level_m,
                warning_threshold_m=st.warning_threshold_m,
                danger_threshold_m=st.danger_threshold_m,
                sampling_interval_sec=st.sampling_interval_sec,
                is_simulated=st.is_simulated,
                status=st.status,
                signal_strength_dbm=st.signal_strength_dbm,
                firmware_version=st.firmware_version,
                mqtt_topic=st.mqtt_topic,
                last_seen_at=st.last_seen_at,
                latest_reading=latest_dict,
            )
        )
    return out


@router.get("/sensors/{sensor_id}")
def get_sensor_detail(sensor_id: int, limit: int = 30, db: Session = Depends(get_db)):
    st = db.query(SensorStation).filter(SensorStation.id == sensor_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Sensor station not found")
    readings = (
        db.query(SensorReading)
        .filter(SensorReading.station_id == st.id)
        .order_by(SensorReading.recorded_at.desc())
        .limit(limit)
        .all()
    )
    return {"station": st, "readings": list(reversed(readings))}


@router.post("/sensors/{sensor_id}/control")
async def control_sensor(
    sensor_id: int,
    payload: SensorControlRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    st = db.query(SensorStation).filter(SensorStation.id == sensor_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Sensor station not found")

    if payload.status:
        st.status = payload.status
    if payload.sampling_interval_sec is not None:
        st.sampling_interval_sec = payload.sampling_interval_sec
    if payload.simulate_failure is False and st.status == "OFFLINE":
        st.status = "ONLINE"
    db.commit()

    set_station_override(
        st.station_code,
        inject_rainfall_mm=payload.inject_rainfall_mm,
        inject_water_level_spike_m=payload.inject_water_level_spike_m,
        simulate_failure=payload.simulate_failure,
        simulate_missing=payload.simulate_missing,
    )
    reading = generate_reading_for_station(db, st)

    # Re-run prediction for this location immediately after control action
    loc = db.query(Location).filter(Location.id == st.location_id).first()
    pred = run_prediction_for_location(db, loc) if loc else None
    alert = evaluate_and_create_alert(db, pred, loc) if (pred and loc) else None

    db.add(
        AuditLog(
            actor_email=current_user.email if current_user else "simulator_ui",
            action="SENSOR_CONTROL",
            resource_type="sensor_station",
            resource_id=str(st.id),
            details=payload.model_dump(exclude_none=True),
        )
    )
    db.commit()

    await ws_manager.broadcast(
        "sensor_update",
        {
            "station_id": st.id,
            "station_code": st.station_code,
            "status": st.status,
            "water_level_m": reading.water_level_m,
            "is_simulated": True,
        },
    )
    if alert:
        await ws_manager.broadcast("alert_created", {"alert_id": alert.id, "title": alert.title, "risk_level": alert.risk_level})

    return {"station": st, "reading": reading, "prediction": pred, "alert_created": alert is not None}


@router.post("/sensors/simulate-tick")
async def trigger_simulation_tick(db: Session = Depends(get_db)):
    readings = simulate_all_stations(db)
    await ws_manager.broadcast("simulation_tick", {"readings_generated": len(readings), "timestamp": datetime.now(timezone.utc).isoformat()})
    return {"readings_generated": len(readings)}


@router.get("/predictions", response_model=List[PredictionOut])
def list_predictions(limit: int = 50, db: Session = Depends(get_db)):
    # Return latest prediction per location if limit <= 20, or recent history
    preds = db.query(FloodPrediction).order_by(FloodPrediction.predicted_at.desc()).limit(limit).all()
    loc_map = {l.id: l for l in db.query(Location).all()}
    out = []
    for p in preds:
        loc = loc_map.get(p.location_id)
        out.append(
            PredictionOut(
                id=p.id,
                location_id=p.location_id,
                location_name=loc.name if loc else None,
                state=loc.state if loc else None,
                model_name=p.model_name,
                model_status=p.model_status,
                forecast_horizon=p.forecast_horizon,
                flood_probability=p.flood_probability,
                risk_level=p.risk_level,
                predicted_water_level_trend=p.predicted_water_level_trend,
                model_confidence=p.model_confidence,
                data_quality_status=p.data_quality_status,
                contributing_factors=p.contributing_factors,
                explanation=p.explanation,
                predicted_at=p.predicted_at,
            )
        )
    return out


@router.get("/predictions/{location_id}", response_model=List[PredictionOut])
def get_location_predictions(location_id: int, limit: int = 20, db: Session = Depends(get_db)):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    preds = (
        db.query(FloodPrediction)
        .filter(FloodPrediction.location_id == location_id)
        .order_by(FloodPrediction.predicted_at.desc())
        .limit(limit)
        .all()
    )
    return [
        PredictionOut(
            id=p.id,
            location_id=p.location_id,
            location_name=loc.name,
            state=loc.state,
            model_name=p.model_name,
            model_status=p.model_status,
            forecast_horizon=p.forecast_horizon,
            flood_probability=p.flood_probability,
            risk_level=p.risk_level,
            predicted_water_level_trend=p.predicted_water_level_trend,
            model_confidence=p.model_confidence,
            data_quality_status=p.data_quality_status,
            contributing_factors=p.contributing_factors,
            explanation=p.explanation,
            predicted_at=p.predicted_at,
        )
        for p in preds
    ]


@router.post("/predictions/run")
async def run_predictions(payload: PredictionRunRequest, db: Session = Depends(get_db)):
    if payload.location_id:
        locs = db.query(Location).filter(Location.id == payload.location_id).all()
        if not locs:
            raise HTTPException(status_code=404, detail="Location not found")
    else:
        locs = db.query(Location).filter(Location.is_active.is_(True)).all()

    results = []
    alerts_created = 0
    for loc in locs:
        await sync_location_weather(db, loc, force_refresh=False)
        pred = run_prediction_for_location(
            db, loc, forecast_horizon=payload.forecast_horizon, preferred_model=payload.model_name
        )
        alert = evaluate_and_create_alert(db, pred, loc)
        if alert:
            alerts_created += 1
        results.append(
            {
                "location_id": loc.id,
                "location_name": loc.name,
                "risk_level": pred.risk_level,
                "flood_probability": pred.flood_probability,
                "model_confidence": pred.model_confidence,
            }
        )

    await ws_manager.broadcast(
        "predictions_updated",
        {"count": len(results), "alerts_created": alerts_created, "timestamp": datetime.now(timezone.utc).isoformat()},
    )
    return {"predictions_run": len(results), "alerts_created": alerts_created, "results": results}


@router.get("/alerts", response_model=List[AlertOut])
def list_alerts(status_filter: Optional[str] = Query(default=None, alias="status"), db: Session = Depends(get_db)):
    q = db.query(FloodAlert)
    if status_filter:
        q = q.filter(FloodAlert.status == status_filter.upper())
    alerts = q.order_by(FloodAlert.created_at.desc()).limit(100).all()
    loc_map = {l.id: l for l in db.query(Location).all()}
    out = []
    for a in alerts:
        loc = loc_map.get(a.location_id)
        out.append(
            AlertOut(
                id=a.id,
                location_id=a.location_id,
                location_name=loc.name if loc else None,
                state=loc.state if loc else None,
                prediction_id=a.prediction_id,
                risk_level=a.risk_level,
                status=a.status,
                title=a.title,
                message=a.message,
                current_rainfall_mm=a.current_rainfall_mm,
                river_level_status=a.river_level_status,
                prediction_explanation=a.prediction_explanation,
                recommended_steps=a.recommended_steps,
                official_guidance=a.official_guidance,
                channels_dispatched=a.channels_dispatched,
                acknowledged_by=a.acknowledged_by,
                acknowledged_at=a.acknowledged_at,
                created_at=a.created_at,
            )
        )
    return out


@router.post("/alerts", response_model=AlertOut)
async def create_manual_alert(
    payload: AlertCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    loc = db.query(Location).filter(Location.id == payload.location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    steps = payload.recommended_steps or RECOMMENDED_STEPS_BY_RISK.get(payload.risk_level.upper(), [])
    alert = FloodAlert(
        location_id=loc.id,
        risk_level=payload.risk_level.upper(),
        status="ACTIVE",
        title=payload.title,
        message=payload.message,
        river_level_status=payload.river_level_status,
        prediction_explanation=f"Manual advisory issued by {current_user.full_name}.",
        recommended_steps=steps,
        channels_dispatched=["in_app_dashboard"],
    )
    db.add(alert)
    db.add(AuditLog(actor_email=current_user.email, action="MANUAL_ALERT", resource_type="flood_alert"))
    db.commit()
    db.refresh(alert)

    await ws_manager.broadcast("alert_created", {"alert_id": alert.id, "title": alert.title, "risk_level": alert.risk_level})
    return AlertOut(
        id=alert.id,
        location_id=alert.location_id,
        location_name=loc.name,
        state=loc.state,
        prediction_id=alert.prediction_id,
        risk_level=alert.risk_level,
        status=alert.status,
        title=alert.title,
        message=alert.message,
        current_rainfall_mm=alert.current_rainfall_mm,
        river_level_status=alert.river_level_status,
        prediction_explanation=alert.prediction_explanation,
        recommended_steps=alert.recommended_steps,
        official_guidance=alert.official_guidance,
        channels_dispatched=alert.channels_dispatched,
        acknowledged_by=alert.acknowledged_by,
        acknowledged_at=alert.acknowledged_at,
        created_at=alert.created_at,
    )


@router.patch("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    alert = db.query(FloodAlert).filter(FloodAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "ACKNOWLEDGED"
    alert.acknowledged_by = current_user.email if current_user else "operator@floodguard.in"
    alert.acknowledged_at = datetime.now(timezone.utc)
    db.add(
        AuditLog(
            actor_email=alert.acknowledged_by,
            action="ALERT_ACKNOWLEDGED",
            resource_type="flood_alert",
            resource_id=str(alert.id),
        )
    )
    db.commit()
    db.refresh(alert)
    await ws_manager.broadcast("alert_acknowledged", {"alert_id": alert.id})
    return {"id": alert.id, "status": alert.status, "acknowledged_by": alert.acknowledged_by}


@router.get("/analytics/rainfall")
def analytics_rainfall(location_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(WeatherObservation).order_by(WeatherObservation.observed_at.desc())
    if location_id:
        q = q.filter(WeatherObservation.location_id == location_id)
    rows = q.limit(60).all()
    loc_map = {l.id: l.name for l in db.query(Location).all()}
    return [
        {
            "id": r.id,
            "location_id": r.location_id,
            "location_name": loc_map.get(r.location_id, ""),
            "observed_at": r.observed_at,
            "rain_1h_mm": r.rain_1h_mm,
            "rain_6h_mm": r.rain_6h_mm,
            "rain_24h_mm": r.rain_24h_mm,
            "forecast_rain_6h_mm": r.forecast_rain_6h_mm,
            "temperature_c": r.temperature_c,
            "relative_humidity": r.relative_humidity,
            "data_quality_status": r.data_quality_status,
        }
        for r in reversed(rows)
    ]


@router.get("/analytics/water-levels")
def analytics_water_levels(station_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(SensorReading).filter(SensorReading.water_level_m.isnot(None)).order_by(SensorReading.recorded_at.desc())
    if station_id:
        q = q.filter(SensorReading.station_id == station_id)
    rows = q.limit(80).all()
    st_map = {s.id: s for s in db.query(SensorStation).all()}
    return [
        {
            "id": r.id,
            "station_id": r.station_id,
            "station_name": st_map[r.station_id].name if r.station_id in st_map else "",
            "danger_threshold_m": st_map[r.station_id].danger_threshold_m if r.station_id in st_map else None,
            "warning_threshold_m": st_map[r.station_id].warning_threshold_m if r.station_id in st_map else None,
            "water_level_m": r.water_level_m,
            "rate_of_change_m_hr": r.rate_of_change_m_hr,
            "is_simulated": r.is_simulated,
            "recorded_at": r.recorded_at,
        }
        for r in reversed(rows)
    ]


@router.get("/analytics/historical-floods")
def historical_floods(state: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(HistoricalFloodEvent).order_by(HistoricalFloodEvent.event_date.desc())
    if state:
        q = q.filter(HistoricalFloodEvent.state.ilike(f"%{state}%"))
    return q.all()


@router.get("/projections/10-year")
def get_10_year_projections(
    scenario: str = Query(default="ssp2_45"),
    location_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    return generate_10_year_projections(db, scenario=scenario, location_id=location_id)


@router.get("/model/performance")
def model_performance(db: Session = Depends(get_db)):
    metrics = db.query(ModelMetric).order_by(ModelMetric.evaluated_at.desc()).all()
    if not metrics:
        train_and_evaluate_models(db)
        metrics = db.query(ModelMetric).order_by(ModelMetric.evaluated_at.desc()).all()
    return metrics


@router.post("/model/retrain")
def retrain_models(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    results = train_and_evaluate_models(db)
    db.add(AuditLog(actor_email=admin.email, action="MODEL_RETRAIN", resource_type="ml_model"))
    db.commit()
    return {"status": "retrained", "models": results}


@router.get("/map/risk-zones")
def map_risk_zones(
    state: Optional[str] = None,
    risk_level: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Location)
    if state:
        q = q.filter(Location.state.ilike(f"%{state}%"))
    locations = q.all()

    zones = []
    for loc in locations:
        pred = (
            db.query(FloodPrediction)
            .filter(FloodPrediction.location_id == loc.id)
            .order_by(FloodPrediction.predicted_at.desc())
            .first()
        )
        weather = (
            db.query(WeatherObservation)
            .filter(WeatherObservation.location_id == loc.id)
            .order_by(WeatherObservation.observed_at.desc())
            .first()
        )
        station = db.query(SensorStation).filter(SensorStation.location_id == loc.id).first()
        reading = (
            db.query(SensorReading)
            .filter(SensorReading.station_id == station.id)
            .order_by(SensorReading.recorded_at.desc())
            .first()
            if station
            else None
        )
        shelters = db.query(EmergencyShelter).filter(EmergencyShelter.location_id == loc.id).all()

        r_level = pred.risk_level if pred else "LOW"
        if risk_level and r_level != risk_level.upper():
            continue

        zones.append(
            {
                "location_id": loc.id,
                "code": loc.code,
                "name": loc.name,
                "district": loc.district,
                "state": loc.state,
                "basin_name": loc.basin.name if loc.basin else "",
                "river_name": loc.basin.river_name if loc.basin else "",
                "latitude": loc.latitude,
                "longitude": loc.longitude,
                "elevation_m": loc.elevation_m,
                "vulnerability_score": loc.vulnerability_score,
                "population_at_risk": loc.population_at_risk,
                "risk_level": r_level,
                "flood_probability": pred.flood_probability if pred else 0.0,
                "model_confidence": pred.model_confidence if pred else 0.0,
                "forecast_horizon": pred.forecast_horizon if pred else "6h",
                "explanation": pred.explanation if pred else "Awaiting initial prediction.",
                "rain_1h_mm": weather.rain_1h_mm if weather else None,
                "rain_24h_mm": weather.rain_24h_mm if weather else None,
                "weather_quality": weather.data_quality_status if weather else "UNAVAILABLE",
                "water_level_m": reading.water_level_m if reading else None,
                "danger_threshold_m": station.danger_threshold_m if station else None,
                "sensor_status": station.status if station else "OFFLINE",
                "is_simulated_sensor": station.is_simulated if station else True,
                "shelters": [
                    {"id": s.id, "name": s.name, "latitude": s.latitude, "longitude": s.longitude, "capacity": s.capacity}
                    for s in shelters
                ],
            }
        )
    return {"zones": zones, "basins": db.query(RiverBasin).all()}


@router.get("/admin/audit-logs")
def get_audit_logs(limit: int = 50, db: Session = Depends(get_db)):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()


@router.get("/admin/settings")
def get_system_settings():
    return {
        "app_name": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "weather_cache_ttl_seconds": settings.WEATHER_CACHE_TTL_SECONDS,
        "sensor_simulation_interval_seconds": settings.SENSOR_SIMULATION_INTERVAL_SECONDS,
        "duplicate_alert_cooldown_minutes": settings.DUPLICATE_ALERT_COOLDOWN_MINUTES,
        "risk_thresholds": {
            "moderate": settings.RISK_MODERATE_THRESHOLD,
            "high": settings.RISK_HIGH_THRESHOLD,
            "critical": settings.RISK_CRITICAL_THRESHOLD,
        },
        "data_stale_minutes": settings.DATA_STALE_MINUTES,
        "mqtt_enabled": settings.MQTT_ENABLED,
        "smtp_configured": bool(settings.SMTP_HOST),
        "sms_configured": bool(settings.SMS_WEBHOOK_URL),
    }
