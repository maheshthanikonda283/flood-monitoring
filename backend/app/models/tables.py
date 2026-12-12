from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="operator", nullable=False)  # admin, operator, viewer
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class RiverBasin(Base):
    __tablename__ = "river_basins"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, nullable=False)
    river_name = Column(String(150), nullable=False)
    states_covered = Column(String(255), nullable=False)
    catchment_area_sq_km = Column(Float, nullable=True)
    vulnerability_tier = Column(String(30), default="HIGH", nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    locations = relationship("Location", back_populates="basin")


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(150), nullable=False)
    district = Column(String(120), nullable=False)
    state = Column(String(100), index=True, nullable=False)
    basin_id = Column(Integer, ForeignKey("river_basins.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    elevation_m = Column(Float, nullable=False)
    terrain_slope_deg = Column(Float, nullable=False)
    distance_from_river_km = Column(Float, nullable=False)
    drainage_index = Column(Float, default=0.5, nullable=False)
    vulnerability_score = Column(Float, default=0.5, nullable=False)
    population_at_risk = Column(Integer, default=0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    basin = relationship("RiverBasin", back_populates="locations")
    weather_observations = relationship("WeatherObservation", back_populates="location")
    sensor_stations = relationship("SensorStation", back_populates="location")
    predictions = relationship("FloodPrediction", back_populates="location")
    alerts = relationship("FloodAlert", back_populates="location")
    shelters = relationship("EmergencyShelter", back_populates="location")


class WeatherObservation(Base):
    __tablename__ = "weather_observations"
    __table_args__ = (
        Index("ix_weather_loc_time", "location_id", "observed_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    source = Column(String(100), nullable=False)  # open-meteo, unavailable-fallback
    data_type = Column(String(50), default="observed_and_forecast", nullable=False)
    data_quality_status = Column(String(30), default="VALID", nullable=False)  # VALID, STALE, UNAVAILABLE
    observed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    precipitation_mm = Column(Float, nullable=True)
    rain_1h_mm = Column(Float, nullable=True)
    rain_3h_mm = Column(Float, nullable=True)
    rain_6h_mm = Column(Float, nullable=True)
    rain_24h_mm = Column(Float, nullable=True)
    forecast_rain_3h_mm = Column(Float, nullable=True)
    forecast_rain_6h_mm = Column(Float, nullable=True)
    forecast_rain_12h_mm = Column(Float, nullable=True)
    forecast_rain_24h_mm = Column(Float, nullable=True)
    precipitation_probability = Column(Float, nullable=True)
    temperature_c = Column(Float, nullable=True)
    relative_humidity = Column(Float, nullable=True)
    wind_speed_kmh = Column(Float, nullable=True)
    soil_moisture = Column(Float, nullable=True)
    weather_code = Column(Integer, nullable=True)
    weather_condition = Column(String(100), nullable=True)
    raw_payload = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    location = relationship("Location", back_populates="weather_observations")


class SensorStation(Base):
    __tablename__ = "sensor_stations"

    id = Column(Integer, primary_key=True, index=True)
    station_code = Column(String(60), unique=True, index=True, nullable=False)
    name = Column(String(150), nullable=False)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    river_name = Column(String(120), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    baseline_level_m = Column(Float, nullable=False)
    warning_threshold_m = Column(Float, nullable=False)
    danger_threshold_m = Column(Float, nullable=False)
    sampling_interval_sec = Column(Integer, default=15, nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    status = Column(String(30), default="ONLINE", nullable=False)  # ONLINE, OFFLINE, DEGRADED, MAINTENANCE
    signal_strength_dbm = Column(Integer, default=-68, nullable=False)
    firmware_version = Column(String(50), default="SIM-ESP32-v1.2", nullable=False)
    mqtt_topic = Column(String(150), nullable=True)
    last_seen_at = Column(DateTime(timezone=True), default=utcnow, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    location = relationship("Location", back_populates="sensor_stations")
    readings = relationship("SensorReading", back_populates="station")


class SensorReading(Base):
    __tablename__ = "sensor_readings"
    __table_args__ = (
        Index("ix_sensor_station_time", "station_id", "recorded_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    station_id = Column(Integer, ForeignKey("sensor_stations.id"), nullable=False)
    source = Column(String(80), default="simulated_iot_sensor", nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    data_type = Column(String(50), default="river_telemetry", nullable=False)
    data_quality_status = Column(String(30), default="VALID", nullable=False)  # VALID, ANOMALY, MISSING, OFFLINE
    water_level_m = Column(Float, nullable=True)
    previous_water_level_m = Column(Float, nullable=True)
    rate_of_change_m_hr = Column(Float, nullable=True)
    rainfall_mm = Column(Float, nullable=True)
    soil_moisture = Column(Float, nullable=True)
    sensor_health = Column(String(30), default="HEALTHY", nullable=False)
    signal_status = Column(String(30), default="STRONG", nullable=False)
    anomaly_flag = Column(Boolean, default=False, nullable=False)
    anomaly_reason = Column(String(255), nullable=True)
    recorded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    station = relationship("SensorStation", back_populates="readings")


class FloodPrediction(Base):
    __tablename__ = "flood_predictions"
    __table_args__ = (
        Index("ix_pred_loc_time", "location_id", "predicted_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    model_name = Column(String(80), nullable=False)
    model_status = Column(String(50), default="experimental_historical_trained", nullable=False)
    forecast_horizon = Column(String(30), default="current", nullable=False)  # current, 3h, 6h, 12h, 24h
    flood_probability = Column(Float, nullable=False)
    risk_level = Column(String(20), nullable=False)  # LOW, MODERATE, HIGH, CRITICAL, UNKNOWN
    predicted_water_level_trend = Column(String(30), nullable=False)  # RISING, RAPIDLY_RISING, STABLE, FALLING
    model_confidence = Column(Float, nullable=False)
    data_quality_status = Column(String(30), default="VALID", nullable=False)
    contributing_factors = Column(JSON, nullable=False)
    feature_snapshot = Column(JSON, nullable=True)
    explanation = Column(Text, nullable=False)
    predicted_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    location = relationship("Location", back_populates="predictions")


class FloodAlert(Base):
    __tablename__ = "flood_alerts"
    __table_args__ = (
        Index("ix_alert_loc_status", "location_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    prediction_id = Column(Integer, ForeignKey("flood_predictions.id"), nullable=True)
    risk_level = Column(String(20), nullable=False)  # LOW, MODERATE, HIGH, CRITICAL
    status = Column(String(30), default="ACTIVE", nullable=False)  # ACTIVE, ACKNOWLEDGED, RESOLVED
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    current_rainfall_mm = Column(Float, nullable=True)
    river_level_status = Column(String(120), nullable=False)
    prediction_explanation = Column(Text, nullable=False)
    recommended_steps = Column(JSON, nullable=False)
    official_guidance = Column(
        String(300),
        default="Advisory only. Follow official IMD, CWC, NDMA, and local district administration instructions.",
        nullable=False,
    )
    channels_dispatched = Column(JSON, default=list, nullable=False)
    acknowledged_by = Column(String(150), nullable=True)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    location = relationship("Location", back_populates="alerts")


class HistoricalFloodEvent(Base):
    __tablename__ = "historical_flood_events"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    state = Column(String(100), index=True, nullable=False)
    basin_name = Column(String(150), nullable=False)
    event_name = Column(String(200), nullable=False)
    event_date = Column(DateTime(timezone=True), nullable=False)
    peak_rainfall_24h_mm = Column(Float, nullable=False)
    peak_water_level_m = Column(Float, nullable=True)
    severity = Column(String(30), nullable=False)
    affected_population = Column(Integer, nullable=True)
    source = Column(String(150), nullable=False)
    notes = Column(Text, nullable=True)


class ModelMetric(Base):
    __tablename__ = "model_metrics"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(80), nullable=False)
    version = Column(String(40), nullable=False)
    training_status = Column(String(60), default="experimental_historical_calibrated", nullable=False)
    dataset_description = Column(Text, nullable=False)
    train_samples = Column(Integer, nullable=False)
    test_samples = Column(Integer, nullable=False)
    precision = Column(Float, nullable=False)
    recall = Column(Float, nullable=False)
    f1_score = Column(Float, nullable=False)
    roc_auc = Column(Float, nullable=False)
    pr_auc = Column(Float, nullable=False)
    brier_score = Column(Float, nullable=False)
    false_alarm_rate = Column(Float, nullable=False)
    confusion_matrix = Column(JSON, nullable=False)
    calibration_curve = Column(JSON, nullable=True)
    feature_importances = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=False, nullable=False)
    evaluated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class EmergencyShelter(Base):
    __tablename__ = "emergency_shelters"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    name = Column(String(180), nullable=False)
    shelter_type = Column(String(60), default="Relief Camp / School", nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    capacity = Column(Integer, default=500, nullable=False)
    elevation_m = Column(Float, nullable=True)
    contact_number = Column(String(50), nullable=True)
    status = Column(String(30), default="STANDBY", nullable=False)

    location = relationship("Location", back_populates="shelters")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_email = Column(String(255), nullable=True)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(80), nullable=False)
    resource_id = Column(String(80), nullable=True)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
