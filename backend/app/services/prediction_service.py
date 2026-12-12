from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import numpy as np
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging_config import logger
from app.ml.pipeline import FEATURE_COLUMNS, MODEL_STATUS_LABEL, load_active_model, train_and_evaluate_models
from app.models.tables import (
    FloodPrediction,
    Location,
    SensorReading,
    SensorStation,
    WeatherObservation,
)

settings = get_settings()


def classify_risk(prob: float) -> str:
    if prob >= settings.RISK_CRITICAL_THRESHOLD:
        return "CRITICAL"
    if prob >= settings.RISK_HIGH_THRESHOLD:
        return "HIGH"
    if prob >= settings.RISK_MODERATE_THRESHOLD:
        return "MODERATE"
    return "LOW"


def _compute_contributing_factors(features: Dict[str, float], station: Optional[SensorStation], raw_level: Optional[float]) -> List[Dict[str, Any]]:
    factors = []
    if features["water_level_ratio"] >= 0.85:
        factors.append({
            "factor": "River Water Level Near/Above Danger",
            "value": f"{raw_level:.2f}m (ratio {features['water_level_ratio']:.2f})" if raw_level else f"ratio {features['water_level_ratio']:.2f}",
            "impact": "HIGH",
        })
    elif features["water_level_ratio"] >= 0.55:
        factors.append({
            "factor": "Elevated River Water Level",
            "value": f"{raw_level:.2f}m" if raw_level else f"ratio {features['water_level_ratio']:.2f}",
            "impact": "MODERATE",
        })

    if features["rate_of_change_m_hr"] >= 0.35:
        factors.append({
            "factor": "Rapid River Level Rise",
            "value": f"+{features['rate_of_change_m_hr']:.2f} m/hr",
            "impact": "HIGH",
        })

    if features["rain_24h_mm"] >= 80.0 or features["rain_6h_mm"] >= 35.0:
        factors.append({
            "factor": "Heavy Accumulated Rainfall",
            "value": f"6h: {features['rain_6h_mm']:.1f}mm | 24h: {features['rain_24h_mm']:.1f}mm",
            "impact": "HIGH",
        })
    elif features["rain_24h_mm"] >= 30.0:
        factors.append({
            "factor": "Moderate Accumulated Rainfall",
            "value": f"24h: {features['rain_24h_mm']:.1f}mm",
            "impact": "MODERATE",
        })

    if features["forecast_rain_mm"] >= 25.0:
        factors.append({
            "factor": "Significant Forecasted Precipitation",
            "value": f"{features['forecast_rain_mm']:.1f}mm expected",
            "impact": "MODERATE",
        })

    if features["soil_moisture"] >= 0.60:
        factors.append({
            "factor": "High Soil Saturation",
            "value": f"{features['soil_moisture']:.2f} m3/m3",
            "impact": "MODERATE",
        })

    if features["elevation_m"] <= 60.0 and features["distance_from_river_km"] <= 1.0:
        factors.append({
            "factor": "Low-Lying Floodplain Terrain",
            "value": f"Elev {features['elevation_m']:.0f}m, {features['distance_from_river_km']:.1f}km from river",
            "impact": "MODERATE",
        })

    if not factors:
        factors.append({
            "factor": "Normal Hydrological Conditions",
            "value": "Rainfall and river levels within baseline range",
            "impact": "LOW",
        })
    return factors


def run_prediction_for_location(
    db: Session,
    location: Location,
    forecast_horizon: str = "6h",
    preferred_model: Optional[str] = None,
) -> FloodPrediction:
    now = datetime.now(timezone.utc)
    weather = (
        db.query(WeatherObservation)
        .filter(WeatherObservation.location_id == location.id)
        .order_by(WeatherObservation.observed_at.desc())
        .first()
    )
    station = db.query(SensorStation).filter(SensorStation.location_id == location.id).first()
    reading = None
    if station:
        reading = (
            db.query(SensorReading)
            .filter(SensorReading.station_id == station.id)
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )

    # Validate data quality & freshness
    weather_valid = weather is not None and weather.data_quality_status == "VALID"
    sensor_valid = reading is not None and reading.data_quality_status == "VALID" and reading.water_level_m is not None

    if weather_valid and weather.observed_at:
        obs_dt = weather.observed_at
        if obs_dt.tzinfo is None:
            obs_dt = obs_dt.replace(tzinfo=timezone.utc)
        if (now - obs_dt).total_seconds() / 60.0 > settings.DATA_STALE_MINUTES:
            weather_valid = False

    if not weather_valid and not sensor_valid:
        pred = FloodPrediction(
            location_id=location.id,
            model_name=preferred_model or "none",
            model_status=MODEL_STATUS_LABEL,
            forecast_horizon=forecast_horizon,
            flood_probability=0.0,
            risk_level="UNKNOWN",
            predicted_water_level_trend="UNKNOWN",
            model_confidence=0.0,
            data_quality_status="INVALID_OR_UNAVAILABLE",
            contributing_factors=[
                {
                    "factor": "Insufficient Valid Telemetry",
                    "value": "Both weather API and river sensor data are unavailable or stale",
                    "impact": "CRITICAL_DATA_GAP",
                }
            ],
            feature_snapshot={},
            explanation="Prediction withheld: valid real-time weather and river sensor readings are unavailable.",
            predicted_at=now,
        )
        db.add(pred)
        db.commit()
        db.refresh(pred)
        return pred

    # Map forecast horizon
    horizon_map = {
        "current": 0.0,
        "3h": float(weather.forecast_rain_3h_mm or 0.0) if weather_valid else 0.0,
        "6h": float(weather.forecast_rain_6h_mm or 0.0) if weather_valid else 0.0,
        "12h": float(weather.forecast_rain_12h_mm or 0.0) if weather_valid else 0.0,
        "24h": float(weather.forecast_rain_24h_mm or 0.0) if weather_valid else 0.0,
    }
    if forecast_horizon not in horizon_map:
        forecast_horizon = "6h"

    span = max((station.danger_threshold_m - station.baseline_level_m) if station else 3.0, 0.5)
    raw_level = reading.water_level_m if sensor_valid else (station.baseline_level_m if station else 10.0)
    prev_level = reading.previous_water_level_m if (sensor_valid and reading.previous_water_level_m is not None) else raw_level

    water_ratio = (raw_level - (station.baseline_level_m if station else 10.0)) / span
    prev_ratio = (prev_level - (station.baseline_level_m if station else 10.0)) / span
    rate_m_hr = float(reading.rate_of_change_m_hr or 0.0) if sensor_valid else 0.0

    features = {
        "rain_1h_mm": float(weather.rain_1h_mm or 0.0) if weather_valid else float(reading.rainfall_mm or 0.0),
        "rain_3h_mm": float(weather.rain_3h_mm or 0.0) if weather_valid else float(reading.rainfall_mm or 0.0) * 2.0,
        "rain_6h_mm": float(weather.rain_6h_mm or 0.0) if weather_valid else float(reading.rainfall_mm or 0.0) * 3.0,
        "rain_24h_mm": float(weather.rain_24h_mm or 0.0) if weather_valid else float(reading.rainfall_mm or 0.0) * 6.0,
        "forecast_rain_mm": horizon_map[forecast_horizon],
        "water_level_ratio": round(float(water_ratio), 4),
        "prev_water_level_ratio": round(float(prev_ratio), 4),
        "rate_of_change_m_hr": round(rate_m_hr, 4),
        "soil_moisture": float(weather.soil_moisture or (reading.soil_moisture if reading else 0.35) or 0.35) if weather_valid else float((reading.soil_moisture if reading else 0.35) or 0.35),
        "temperature_c": float(weather.temperature_c or 28.0) if weather_valid else 28.0,
        "relative_humidity": float(weather.relative_humidity or 75.0) if weather_valid else 75.0,
        "elevation_m": float(location.elevation_m),
        "terrain_slope_deg": float(location.terrain_slope_deg),
        "distance_from_river_km": float(location.distance_from_river_km),
    }

    try:
        model_name, model = load_active_model(preferred_model)
    except FileNotFoundError:
        train_and_evaluate_models(db)
        model_name, model = load_active_model(preferred_model)

    X = np.array([[features[col] for col in FEATURE_COLUMNS]], dtype=float)
    prob = float(model.predict_proba(X)[0, 1])
    prob = round(min(max(prob, 0.0), 1.0), 4)

    # Strict rule: never produce high confidence from degraded/partial/stale data
    if weather_valid and sensor_valid:
        data_quality = "VALID"
        confidence = round(0.75 + 0.22 * abs(prob - 0.5) * 2.0, 3)
    else:
        data_quality = "DEGRADED_PARTIAL_DATA"
        confidence = round(min(0.35, 0.25 + 0.10 * abs(prob - 0.5)), 3)

    risk_level = classify_risk(prob)
    if rate_m_hr >= 0.4:
        trend = "RAPIDLY_RISING"
    elif rate_m_hr >= 0.08:
        trend = "RISING"
    elif rate_m_hr <= -0.08:
        trend = "FALLING"
    else:
        trend = "STABLE"

    factors = _compute_contributing_factors(features, station, raw_level if sensor_valid else None)
    factor_summary = "; ".join(f"{f['factor']} ({f['value']})" for f in factors[:3])

    quality_note = ""
    if not weather_valid:
        quality_note = " [Warning: External weather data unavailable/stale; confidence reduced]"
    elif not sensor_valid:
        quality_note = " [Warning: River sensor offline/anomalous; confidence reduced]"

    explanation = (
        f"Experimental {model_name} forecast ({forecast_horizon} horizon) estimates {prob*100:.1f}% "
        f"flood probability ({risk_level}). Key drivers: {factor_summary}.{quality_note}"
    )

    pred = FloodPrediction(
        location_id=location.id,
        model_name=model_name,
        model_status=MODEL_STATUS_LABEL,
        forecast_horizon=forecast_horizon,
        flood_probability=prob,
        risk_level=risk_level,
        predicted_water_level_trend=trend,
        model_confidence=confidence,
        data_quality_status=data_quality,
        contributing_factors=factors,
        feature_snapshot=features,
        explanation=explanation,
        predicted_at=now,
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return pred
