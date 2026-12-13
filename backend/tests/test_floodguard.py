import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database.seed import seed_database
from app.database.session import Base, get_db
from app.main import app
from app.ml.pipeline import train_and_evaluate_models
from app.models.tables import FloodAlert, Location, SensorStation, WeatherObservation
from app.sensors.simulator import detect_sensor_anomaly, generate_reading_for_station, set_station_override
from app.services.prediction_service import classify_risk, run_prediction_for_location
from app.services.weather_service import clear_weather_cache, sync_location_weather


TEST_DB_PATH = Path(__file__).resolve().parent / "test_floodguard.db"
TEST_ENGINE = create_engine(f"sqlite:///{TEST_DB_PATH.as_posix()}", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    Base.metadata.create_all(bind=TEST_ENGINE)
    db = TestingSessionLocal()
    seed_database(db)
    train_and_evaluate_models(db)
    db.close()

    def override_get_db():
        s = TestingSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    TEST_ENGINE.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


@pytest.fixture
def db_session():
    s = TestingSessionLocal()
    try:
        yield s
    finally:
        s.close()


client = TestClient(app)


def test_health_and_locations():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["locations_monitored"] >= 12
    assert data["sensor_stations"] >= 12

    locs = client.get("/api/locations")
    assert locs.status_code == 200
    assert len(locs.json()) >= 12


def test_auth_login_and_register():
    reg = client.post(
        "/api/auth/register",
        json={"email": "pytest_op@floodguard.in", "full_name": "Pytest Operator", "password": "Password123"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "pytest_op@floodguard.in"


def test_scenario_1_heavy_rainfall_and_rising_river(db_session):
    loc = db_session.query(Location).filter(Location.code == "AS-GUW-01").first()
    station = db_session.query(SensorStation).filter(SensorStation.location_id == loc.id).first()

    db_session.add(
        WeatherObservation(
            location_id=loc.id,
            source="open-meteo",
            data_quality_status="VALID",
            observed_at=datetime.now(timezone.utc),
            precipitation_mm=45.0,
            rain_1h_mm=45.0,
            rain_3h_mm=95.0,
            rain_6h_mm=140.0,
            rain_24h_mm=220.0,
            forecast_rain_6h_mm=65.0,
            temperature_c=26.0,
            relative_humidity=96.0,
            soil_moisture=0.82,
        )
    )
    db_session.commit()

    # Gradual 5-step hydrological surge (realistic rise without triggering hardware jump anomaly)
    for _ in range(5):
        set_station_override(station.station_code, inject_rainfall_mm=55.0, inject_water_level_spike_m=0.15)
        reading = generate_reading_for_station(db_session, station)
    assert reading.is_simulated is True
    assert reading.data_quality_status == "VALID"

    pred = run_prediction_for_location(db_session, loc, forecast_horizon="6h")
    assert pred.flood_probability >= 0.50
    assert pred.risk_level in ("HIGH", "CRITICAL")
    assert pred.model_confidence > 0.70


def test_scenario_2_normal_rainfall_and_stable_river(db_session):
    loc = db_session.query(Location).filter(Location.code == "TG-NGS-12").first()
    station = db_session.query(SensorStation).filter(SensorStation.location_id == loc.id).first()

    db_session.add(
        WeatherObservation(
            location_id=loc.id,
            source="open-meteo",
            data_quality_status="VALID",
            observed_at=datetime.now(timezone.utc),
            precipitation_mm=0.0,
            rain_1h_mm=0.0,
            rain_3h_mm=0.0,
            rain_6h_mm=0.5,
            rain_24h_mm=2.0,
            forecast_rain_6h_mm=1.0,
            temperature_c=31.0,
            relative_humidity=55.0,
            soil_moisture=0.22,
        )
    )
    db_session.commit()
    generate_reading_for_station(db_session, station)
    pred = run_prediction_for_location(db_session, loc, forecast_horizon="6h")
    assert pred.flood_probability < 0.25
    assert pred.risk_level == "LOW"


def test_scenario_3_weather_api_unavailable(db_session):
    import asyncio
    clear_weather_cache()
    loc = db_session.query(Location).filter(Location.code == "MH-NSK-10").first()
    with patch("app.services.weather_service.fetch_open_meteo_weather", new=AsyncMock(side_effect=RuntimeError("Network down"))):
        obs = asyncio.run(sync_location_weather(db_session, loc, force_refresh=True))
        assert obs.data_quality_status == "UNAVAILABLE"
        assert obs.source == "open-meteo-unavailable"


def test_scenario_4_and_5_sensor_offline_and_stale_weather(db_session):
    loc = db_session.query(Location).filter(Location.code == "OD-CTC-08").first()
    station = db_session.query(SensorStation).filter(SensorStation.location_id == loc.id).first()

    # Stale weather (>120 mins old)
    db_session.add(
        WeatherObservation(
            location_id=loc.id,
            source="open-meteo",
            data_quality_status="VALID",
            observed_at=datetime.now(timezone.utc) - timedelta(hours=5),
            rain_24h_mm=100.0,
        )
    )
    db_session.commit()

    set_station_override(station.station_code, simulate_failure=True)
    reading = generate_reading_for_station(db_session, station)
    assert reading.data_quality_status == "OFFLINE"

    pred = run_prediction_for_location(db_session, loc)
    assert pred.risk_level == "UNKNOWN"
    assert pred.model_confidence == 0.0
    assert pred.data_quality_status == "INVALID_OR_UNAVAILABLE"

    # Restore station
    station.status = "ONLINE"
    set_station_override(station.station_code, simulate_failure=False)
    db_session.commit()


def test_scenario_6_anomaly_detection():
    flagged, reason = detect_sensor_anomaly(water_level_m=62.0, previous_level_m=45.0, baseline_m=45.0, danger_m=49.0)
    assert flagged is True
    assert "jump" in reason.lower()


def test_scenario_7_and_8_risk_classification_alerts_and_websocket(db_session):
    assert classify_risk(0.10) == "LOW"
    assert classify_risk(0.35) == "MODERATE"
    assert classify_risk(0.60) == "HIGH"
    assert classify_risk(0.85) == "CRITICAL"

    # Alert creation + acknowledgement via API
    login_res = client.post("/api/auth/login", json={"email": "admin@floodguard.in", "password": "Admin@123"})
    token = login_res.json()["access_token"]
    loc = db_session.query(Location).first()

    create_res = client.post(
        "/api/alerts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "location_id": loc.id,
            "risk_level": "CRITICAL",
            "title": "Test Critical Advisory",
            "message": "Simulated critical surge test.",
        },
    )
    assert create_res.status_code == 200
    alert_id = create_res.json()["id"]

    ack_res = client.patch(f"/api/alerts/{alert_id}/acknowledge", headers={"Authorization": f"Bearer {token}"})
    assert ack_res.status_code == 200
    assert ack_res.json()["status"] == "ACKNOWLEDGED"

    # WebSocket connection test
    with client.websocket_connect("/ws/live") as ws:
        msg = ws.receive_json()
        assert msg["event"] == "connected"


def test_10_year_projections_2026_to_2036():
    base = client.get("/api/projections/10-year?scenario=baseline")
    mod = client.get("/api/projections/10-year?scenario=ssp2_45")
    high = client.get("/api/projections/10-year?scenario=ssp5_85")
    assert base.status_code == 200 and mod.status_code == 200 and high.status_code == 200

    b_json, m_json, h_json = base.json(), mod.json(), high.json()
    assert b_json["horizon"] == "2026-2036"
    assert len(b_json["aggregate_yearly"]) == 11
    assert b_json["aggregate_yearly"][0]["year"] == 2026
    assert b_json["aggregate_yearly"][-1]["year"] == 2036
    # Verify monotonic stress ordering by 2036
    assert b_json["aggregate_yearly"][-1]["avg_flood_probability"] < m_json["aggregate_yearly"][-1]["avg_flood_probability"]
    assert m_json["aggregate_yearly"][-1]["avg_flood_probability"] < h_json["aggregate_yearly"][-1]["avg_flood_probability"]

