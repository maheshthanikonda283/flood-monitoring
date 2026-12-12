import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "FloodGuard AI")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "floodguard-dev-secret-key-change-in-production")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(ROOT_DIR / 'backend' / 'floodguard.db').as_posix()}",
    )

    OPEN_METEO_BASE_URL: str = os.getenv("OPEN_METEO_BASE_URL", "https://api.open-meteo.com/v1")
    OPEN_METEO_FLOOD_URL: str = os.getenv("OPEN_METEO_FLOOD_URL", "https://flood-api.open-meteo.com/v1")
    OPEN_METEO_ELEVATION_URL: str = os.getenv("OPEN_METEO_ELEVATION_URL", "https://api.open-meteo.com/v1/elevation")
    WEATHER_CACHE_TTL_SECONDS: int = int(os.getenv("WEATHER_CACHE_TTL_SECONDS", "600"))
    REQUEST_TIMEOUT_SECONDS: int = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "10"))

    SENSOR_SIMULATION_INTERVAL_SECONDS: int = int(os.getenv("SENSOR_SIMULATION_INTERVAL_SECONDS", "15"))
    MQTT_ENABLED: bool = os.getenv("MQTT_ENABLED", "false").lower() == "true"
    MQTT_BROKER_HOST: str = os.getenv("MQTT_BROKER_HOST", "localhost")
    MQTT_BROKER_PORT: int = int(os.getenv("MQTT_BROKER_PORT", "1883"))

    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    ALERT_EMAIL_FROM: str = os.getenv("ALERT_EMAIL_FROM", "alerts@floodguard.local")
    SMS_WEBHOOK_URL: str = os.getenv("SMS_WEBHOOK_URL", "")
    SMS_API_KEY: str = os.getenv("SMS_API_KEY", "")
    DUPLICATE_ALERT_COOLDOWN_MINUTES: int = int(os.getenv("DUPLICATE_ALERT_COOLDOWN_MINUTES", "30"))

    RISK_MODERATE_THRESHOLD: float = float(os.getenv("RISK_MODERATE_THRESHOLD", "0.25"))
    RISK_HIGH_THRESHOLD: float = float(os.getenv("RISK_HIGH_THRESHOLD", "0.50"))
    RISK_CRITICAL_THRESHOLD: float = float(os.getenv("RISK_CRITICAL_THRESHOLD", "0.75"))

    DATA_STALE_MINUTES: int = int(os.getenv("DATA_STALE_MINUTES", "120"))


@lru_cache
def get_settings() -> Settings:
    return Settings()
