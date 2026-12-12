from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class UserCreate(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="operator")


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class RiverBasinOut(BaseModel):
    id: int
    name: str
    river_name: str
    states_covered: str
    catchment_area_sq_km: Optional[float]
    vulnerability_tier: str
    description: Optional[str]

    class Config:
        from_attributes = True


class LocationOut(BaseModel):
    id: int
    code: str
    name: str
    district: str
    state: str
    basin_id: int
    basin_name: Optional[str] = None
    river_name: Optional[str] = None
    latitude: float
    longitude: float
    elevation_m: float
    terrain_slope_deg: float
    distance_from_river_km: float
    drainage_index: float
    vulnerability_score: float
    population_at_risk: int
    is_active: bool

    class Config:
        from_attributes = True


class WeatherOut(BaseModel):
    id: int
    location_id: int
    source: str
    data_type: str
    data_quality_status: str
    observed_at: datetime
    precipitation_mm: Optional[float]
    rain_1h_mm: Optional[float]
    rain_3h_mm: Optional[float]
    rain_6h_mm: Optional[float]
    rain_24h_mm: Optional[float]
    forecast_rain_3h_mm: Optional[float]
    forecast_rain_6h_mm: Optional[float]
    forecast_rain_12h_mm: Optional[float]
    forecast_rain_24h_mm: Optional[float]
    precipitation_probability: Optional[float]
    temperature_c: Optional[float]
    relative_humidity: Optional[float]
    wind_speed_kmh: Optional[float]
    soil_moisture: Optional[float]
    weather_condition: Optional[str]

    class Config:
        from_attributes = True


class SensorStationOut(BaseModel):
    id: int
    station_code: str
    name: str
    location_id: int
    river_name: str
    latitude: float
    longitude: float
    baseline_level_m: float
    warning_threshold_m: float
    danger_threshold_m: float
    sampling_interval_sec: int
    is_simulated: bool
    status: str
    signal_strength_dbm: int
    firmware_version: str
    mqtt_topic: Optional[str]
    last_seen_at: Optional[datetime]
    latest_reading: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class SensorControlRequest(BaseModel):
    status: Optional[str] = None
    sampling_interval_sec: Optional[int] = Field(default=None, ge=5, le=3600)
    inject_rainfall_mm: Optional[float] = Field(default=None, ge=0.0, le=500.0)
    inject_water_level_spike_m: Optional[float] = Field(default=None, ge=-5.0, le=15.0)
    simulate_failure: Optional[bool] = None
    simulate_missing: Optional[bool] = None


class PredictionRunRequest(BaseModel):
    location_id: Optional[int] = None
    forecast_horizon: str = Field(default="6h")
    model_name: Optional[str] = None


class PredictionOut(BaseModel):
    id: int
    location_id: int
    location_name: Optional[str] = None
    state: Optional[str] = None
    model_name: str
    model_status: str
    forecast_horizon: str
    flood_probability: float
    risk_level: str
    predicted_water_level_trend: str
    model_confidence: float
    data_quality_status: str
    contributing_factors: List[Dict[str, Any]]
    explanation: str
    predicted_at: datetime

    class Config:
        from_attributes = True


class AlertCreateRequest(BaseModel):
    location_id: int
    risk_level: str = Field(default="HIGH")
    title: str
    message: str
    river_level_status: str = Field(default="Elevated")
    recommended_steps: List[str] = Field(default_factory=list)


class AlertOut(BaseModel):
    id: int
    location_id: int
    location_name: Optional[str] = None
    state: Optional[str] = None
    prediction_id: Optional[int]
    risk_level: str
    status: str
    title: str
    message: str
    current_rainfall_mm: Optional[float]
    river_level_status: str
    prediction_explanation: str
    recommended_steps: List[str]
    official_guidance: str
    channels_dispatched: List[str]
    acknowledged_by: Optional[str]
    acknowledged_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True
