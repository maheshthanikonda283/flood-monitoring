from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import smtplib
from typing import List, Optional
import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging_config import logger
from app.models.tables import FloodAlert, FloodPrediction, Location, SensorReading, SensorStation, WeatherObservation

settings = get_settings()

RECOMMENDED_STEPS_BY_RISK = {
    "LOW": [
        "Continue routine hydrological and weather monitoring.",
        "Verify sensor station telemetry health.",
    ],
    "MODERATE": [
        "Increase river gauge and rainfall monitoring frequency.",
        "Review drainage readiness and local emergency shelter capacity.",
        "Monitor official IMD rainfall bulletins.",
    ],
    "HIGH": [
        "Issue preparedness advisory to district disaster response teams.",
        "Pre-position rescue boats and emergency supplies in low-lying wards.",
        "Advise residents near riverbanks to monitor official CWC and NDMA updates.",
    ],
    "CRITICAL": [
        "Follow official emergency instructions from NDMA, SDMA, CWC, and District Magistrate.",
        "Contact State Emergency Operations Center (1070) or National Emergency (112).",
        "Activate designated high-ground relief shelters and standby medical teams.",
    ],
}


def _dispatch_email(alert: FloodAlert, location: Location) -> bool:
    if not settings.SMTP_HOST or not settings.SMTP_USER:
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = f"[FloodGuard AI - {alert.risk_level}] {location.name}, {location.state}"
        msg["From"] = settings.ALERT_EMAIL_FROM
        msg["To"] = settings.SMTP_USER
        msg.set_content(f"{alert.title}\n\n{alert.message}\n\n{alert.official_guidance}")
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=5) as server:
            server.starttls()
            if settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning(f"SMTP dispatch skipped/failed: {exc}")
        return False


def _dispatch_sms_webhook(alert: FloodAlert, location: Location) -> bool:
    if not settings.SMS_WEBHOOK_URL:
        return False
    try:
        resp = httpx.post(
            settings.SMS_WEBHOOK_URL,
            json={
                "location": location.name,
                "state": location.state,
                "risk_level": alert.risk_level,
                "message": alert.title,
            },
            headers={"Authorization": f"Bearer {settings.SMS_API_KEY}"} if settings.SMS_API_KEY else {},
            timeout=5,
        )
        return resp.status_code < 400
    except Exception as exc:
        logger.warning(f"SMS webhook dispatch failed: {exc}")
        return False


def evaluate_and_create_alert(db: Session, prediction: FloodPrediction, location: Location) -> Optional[FloodAlert]:
    """
    Evaluates a FloodPrediction and creates an early warning alert when risk is MODERATE/HIGH/CRITICAL,
    with duplicate-alert suppression within DUPLICATE_ALERT_COOLDOWN_MINUTES.
    """
    if prediction.risk_level not in ("MODERATE", "HIGH", "CRITICAL"):
        return None

    # Do not trigger automated alerts from invalid/unavailable data
    if prediction.data_quality_status == "INVALID_OR_UNAVAILABLE":
        return None

    cooldown_cutoff = datetime.now(timezone.utc) - timedelta(minutes=settings.DUPLICATE_ALERT_COOLDOWN_MINUTES)
    existing = (
        db.query(FloodAlert)
        .filter(
            FloodAlert.location_id == location.id,
            FloodAlert.risk_level == prediction.risk_level,
            FloodAlert.status.in_(["ACTIVE", "ACKNOWLEDGED"]),
            FloodAlert.created_at >= cooldown_cutoff,
        )
        .first()
    )
    if existing:
        return None

    weather = (
        db.query(WeatherObservation)
        .filter(WeatherObservation.location_id == location.id)
        .order_by(WeatherObservation.observed_at.desc())
        .first()
    )
    station = db.query(SensorStation).filter(SensorStation.location_id == location.id).first()
    reading = (
        db.query(SensorReading)
        .filter(SensorReading.station_id == station.id)
        .order_by(SensorReading.recorded_at.desc())
        .first()
        if station
        else None
    )

    rain_now = weather.rain_1h_mm if weather and weather.rain_1h_mm is not None else 0.0
    if reading and reading.water_level_m is not None and station:
        river_status = (
            f"{reading.water_level_m:.2f}m "
            f"(Warning: {station.warning_threshold_m:.2f}m, Danger: {station.danger_threshold_m:.2f}m) [Simulated Gauge]"
        )
    else:
        river_status = "Sensor telemetry unavailable"

    channels: List[str] = ["in_app_dashboard"]
    alert = FloodAlert(
        location_id=location.id,
        prediction_id=prediction.id,
        risk_level=prediction.risk_level,
        status="ACTIVE",
        title=f"{prediction.risk_level} Flood Risk Advisory — {location.name} ({location.state})",
        message=(
            f"Flood probability estimated at {prediction.flood_probability*100:.1f}% "
            f"over {prediction.forecast_horizon} horizon. Trend: {prediction.predicted_water_level_trend}."
        ),
        current_rainfall_mm=rain_now,
        river_level_status=river_status,
        prediction_explanation=prediction.explanation,
        recommended_steps=RECOMMENDED_STEPS_BY_RISK.get(prediction.risk_level, []),
        channels_dispatched=channels,
    )

    if prediction.risk_level in ("HIGH", "CRITICAL"):
        if _dispatch_email(alert, location):
            channels.append("email")
        if _dispatch_sms_webhook(alert, location):
            channels.append("sms")
        alert.channels_dispatched = channels

    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert
