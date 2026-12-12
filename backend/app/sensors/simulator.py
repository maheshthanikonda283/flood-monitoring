import random
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.logging_config import logger
from app.models.tables import SensorReading, SensorStation, WeatherObservation


@dataclass
class ESP32TelemetryPayload:
    """Future hardware integration interface for ESP32 / MQTT river gauge nodes."""
    station_code: str
    water_level_m: float
    rainfall_mm: float
    soil_moisture: float
    signal_strength_dbm: int
    recorded_at: datetime
    firmware_version: str = "ESP32-WROOM-v1.0"


# Per-station runtime overrides for interactive simulation / testing
_station_overrides: Dict[str, Dict[str, Any]] = {}


def set_station_override(
    station_code: str,
    inject_rainfall_mm: Optional[float] = None,
    inject_water_level_spike_m: Optional[float] = None,
    simulate_failure: Optional[bool] = None,
    simulate_missing: Optional[bool] = None,
) -> Dict[str, Any]:
    ov = _station_overrides.setdefault(station_code, {})
    if inject_rainfall_mm is not None:
        ov["inject_rainfall_mm"] = inject_rainfall_mm
    if inject_water_level_spike_m is not None:
        ov["inject_water_level_spike_m"] = inject_water_level_spike_m
    if simulate_failure is not None:
        ov["simulate_failure"] = simulate_failure
    if simulate_missing is not None:
        ov["simulate_missing"] = simulate_missing
    return ov


def clear_station_override(station_code: str) -> None:
    _station_overrides.pop(station_code, None)


def detect_sensor_anomaly(
    water_level_m: Optional[float],
    previous_level_m: Optional[float],
    baseline_m: float,
    danger_m: float,
    elapsed_hours: float = 0.25,
) -> tuple[bool, Optional[str]]:
    if water_level_m is None:
        return True, "Missing water-level telemetry packet"
    if water_level_m < 0 or water_level_m > danger_m + 25.0:
        return True, f"Out-of-bounds reading ({water_level_m:.2f}m)"
    if previous_level_m is not None and elapsed_hours > 0:
        rate = abs(water_level_m - previous_level_m) / max(elapsed_hours, 0.05)
        if rate > 4.5:
            return True, f"Abrupt physical jump detected ({rate:.2f} m/hr)"
    if water_level_m < baseline_m - 6.0:
        return True, f"Implausibly low reading below riverbed baseline ({water_level_m:.2f}m)"
    return False, None


def generate_reading_for_station(db: Session, station: SensorStation) -> SensorReading:
    now = datetime.now(timezone.utc)
    ov = _station_overrides.get(station.station_code, {})

    # Check offline / failure simulation
    if station.status == "OFFLINE" or ov.get("simulate_failure"):
        station.status = "OFFLINE"
        reading = SensorReading(
            station_id=station.id,
            source="simulated_iot_sensor",
            is_simulated=True,
            data_type="river_telemetry",
            data_quality_status="OFFLINE",
            water_level_m=None,
            previous_water_level_m=None,
            rate_of_change_m_hr=None,
            rainfall_mm=None,
            soil_moisture=None,
            sensor_health="OFFLINE",
            signal_status="NO_SIGNAL",
            anomaly_flag=True,
            anomaly_reason="Station offline or hardware failure simulated",
            recorded_at=now,
        )
        db.add(reading)
        db.commit()
        db.refresh(reading)
        return reading

    # Check missing packet simulation
    if ov.pop("simulate_missing", False):
        reading = SensorReading(
            station_id=station.id,
            source="simulated_iot_sensor",
            is_simulated=True,
            data_type="river_telemetry",
            data_quality_status="MISSING",
            water_level_m=None,
            previous_water_level_m=None,
            rate_of_change_m_hr=None,
            rainfall_mm=None,
            soil_moisture=None,
            sensor_health="DEGRADED",
            signal_status="WEAK",
            anomaly_flag=True,
            anomaly_reason="Simulated missing telemetry packet",
            recorded_at=now,
        )
        db.add(reading)
        db.commit()
        db.refresh(reading)
        return reading

    # Fetch previous reading and latest weather observation for rainfall coupling
    prev = (
        db.query(SensorReading)
        .filter(SensorReading.station_id == station.id, SensorReading.water_level_m.isnot(None))
        .order_by(SensorReading.recorded_at.desc())
        .first()
    )
    latest_weather = (
        db.query(WeatherObservation)
        .filter(WeatherObservation.location_id == station.location_id, WeatherObservation.data_quality_status == "VALID")
        .order_by(WeatherObservation.observed_at.desc())
        .first()
    )

    prev_level = prev.water_level_m if prev else station.baseline_level_m
    weather_rain_1h = float(latest_weather.rain_1h_mm or 0.0) if latest_weather else 0.0
    weather_soil = float(latest_weather.soil_moisture or 0.32) if latest_weather else 0.32

    injected_rain = ov.pop("inject_rainfall_mm", None)
    rain_mm = float(injected_rain) if injected_rain is not None else max(0.0, weather_rain_1h + random.uniform(-0.2, 0.4))

    # Realistic hydrological response: rainfall raises level; dry periods slowly recede toward baseline
    rainfall_rise = 0.015 * rain_mm
    recession = -0.02 * (prev_level - station.baseline_level_m)
    noise = random.gauss(0.0, 0.03)
    spike = float(ov.pop("inject_water_level_spike_m", 0.0))

    new_level = round(max(0.2, prev_level + rainfall_rise + recession + noise + spike), 3)
    rate_m_hr = round((new_level - prev_level) * 4.0, 3)  # assuming ~15-min hydrological step

    anomaly_flag, anomaly_reason = detect_sensor_anomaly(
        new_level, prev_level, station.baseline_level_m, station.danger_threshold_m, elapsed_hours=0.25
    )
    quality = "ANOMALY" if anomaly_flag else "VALID"
    soil_m = round(min(0.95, max(0.08, weather_soil + 0.002 * rain_mm + random.gauss(0.0, 0.01))), 3)

    station.signal_strength_dbm = random.randint(-78, -56)
    station.last_seen_at = now
    station.status = "DEGRADED" if anomaly_flag else "ONLINE"

    reading = SensorReading(
        station_id=station.id,
        source="simulated_iot_sensor",
        is_simulated=True,
        data_type="river_telemetry",
        data_quality_status=quality,
        water_level_m=new_level,
        previous_water_level_m=prev_level,
        rate_of_change_m_hr=rate_m_hr,
        rainfall_mm=round(rain_mm, 2),
        soil_moisture=soil_m,
        sensor_health="DEGRADED" if anomaly_flag else "HEALTHY",
        signal_status="STRONG" if station.signal_strength_dbm > -75 else "MODERATE",
        anomaly_flag=anomaly_flag,
        anomaly_reason=anomaly_reason,
        recorded_at=now,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading


def simulate_all_stations(db: Session) -> List[SensorReading]:
    stations = db.query(SensorStation).all()
    results = []
    for st in stations:
        results.append(generate_reading_for_station(db, st))
    logger.info(f"Simulated readings generated for {len(results)} virtual river stations.")
    return results


def ingest_external_telemetry(db: Session, payload: ESP32TelemetryPayload) -> SensorReading:
    """Sanctioned ingestion path for future physical ESP32/MQTT river gauge hardware."""
    station = db.query(SensorStation).filter(SensorStation.station_code == payload.station_code).first()
    if not station:
        raise ValueError(f"Unknown station_code: {payload.station_code}")

    prev = (
        db.query(SensorReading)
        .filter(SensorReading.station_id == station.id, SensorReading.water_level_m.isnot(None))
        .order_by(SensorReading.recorded_at.desc())
        .first()
    )
    prev_level = prev.water_level_m if prev else station.baseline_level_m
    rate_m_hr = round((payload.water_level_m - prev_level) * 4.0, 3)
    anomaly_flag, anomaly_reason = detect_sensor_anomaly(
        payload.water_level_m, prev_level, station.baseline_level_m, station.danger_threshold_m
    )

    station.is_simulated = False
    station.firmware_version = payload.firmware_version
    station.signal_strength_dbm = payload.signal_strength_dbm
    station.last_seen_at = payload.recorded_at
    station.status = "DEGRADED" if anomaly_flag else "ONLINE"

    reading = SensorReading(
        station_id=station.id,
        source="esp32_mqtt_hardware",
        is_simulated=False,
        data_type="river_telemetry",
        data_quality_status="ANOMALY" if anomaly_flag else "VALID",
        water_level_m=payload.water_level_m,
        previous_water_level_m=prev_level,
        rate_of_change_m_hr=rate_m_hr,
        rainfall_mm=payload.rainfall_mm,
        soil_moisture=payload.soil_moisture,
        sensor_health="DEGRADED" if anomaly_flag else "HEALTHY",
        signal_status="STRONG" if payload.signal_strength_dbm > -75 else "WEAK",
        anomaly_flag=anomaly_flag,
        anomaly_reason=anomaly_reason,
        recorded_at=payload.recorded_at,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading
