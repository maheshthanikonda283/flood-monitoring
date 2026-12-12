import asyncio
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging_config import logger
from app.models.tables import Location, WeatherObservation

settings = get_settings()

WMO_WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}

# In-memory TTL cache: key = location_id -> (expires_at, payload_dict)
_weather_cache: Dict[int, Tuple[float, Dict[str, Any]]] = {}


def clear_weather_cache() -> None:
    _weather_cache.clear()


def _parse_iso_timestamp(ts_str: Optional[str]) -> Optional[datetime]:
    if not ts_str:
        return None
    try:
        dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


async def fetch_open_meteo_weather(lat: float, lon: float) -> Dict[str, Any]:
    url = f"{settings.OPEN_METEO_BASE_URL}/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
        "hourly": "precipitation,precipitation_probability,soil_moisture_0_to_7cm",
        "past_hours": 24,
        "forecast_hours": 24,
        "timezone": "UTC",
    }

    last_exc: Optional[Exception] = None
    for attempt in range(1, 4):
        try:
            async with httpx.AsyncClient(timeout=settings.REQUEST_TIMEOUT_SECONDS) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            last_exc = exc
            logger.warning(f"Open-Meteo fetch attempt {attempt}/3 failed for ({lat}, {lon}): {exc}")
            if attempt < 3:
                await asyncio.sleep(0.5 * attempt)

    raise RuntimeError(f"Open-Meteo API unavailable after 3 attempts: {last_exc}")


def _extract_weather_metrics(payload: Dict[str, Any]) -> Dict[str, Any]:
    current = payload.get("current", {})
    hourly = payload.get("hourly", {})
    times = hourly.get("time", [])
    precips = hourly.get("precipitation", [])
    probs = hourly.get("precipitation_probability", [])
    soils = hourly.get("soil_moisture_0_to_7cm", [])

    obs_time = _parse_iso_timestamp(current.get("time")) or datetime.now(timezone.utc)
    now_utc = datetime.now(timezone.utc)

    # Split hourly arrays into past 24h vs next 24h relative to current time
    past_vals = []
    future_vals = []
    future_probs = []
    latest_soil = None

    for i, t_str in enumerate(times):
        t_dt = _parse_iso_timestamp(t_str)
        p_val = precips[i] if i < len(precips) and precips[i] is not None else 0.0
        pr_val = probs[i] if i < len(probs) and probs[i] is not None else None
        s_val = soils[i] if i < len(soils) and soils[i] is not None else None
        if t_dt and t_dt <= now_utc:
            past_vals.append(float(p_val))
            if s_val is not None:
                latest_soil = float(s_val)
        else:
            future_vals.append(float(p_val))
            if pr_val is not None:
                future_probs.append(float(pr_val))

    rain_1h = past_vals[-1] if past_vals else float(current.get("precipitation") or 0.0)
    rain_3h = sum(past_vals[-3:]) if past_vals else rain_1h
    rain_6h = sum(past_vals[-6:]) if past_vals else rain_3h
    rain_24h = sum(past_vals[-24:]) if past_vals else rain_6h

    forecast_3h = sum(future_vals[:3]) if future_vals else 0.0
    forecast_6h = sum(future_vals[:6]) if future_vals else 0.0
    forecast_12h = sum(future_vals[:12]) if future_vals else 0.0
    forecast_24h = sum(future_vals[:24]) if future_vals else 0.0

    max_prob = max(future_probs[:6]) if future_probs else None
    w_code = current.get("weather_code")
    age_minutes = abs((now_utc - obs_time).total_seconds()) / 60.0
    quality = "VALID" if age_minutes <= settings.DATA_STALE_MINUTES else "STALE"

    return {
        "source": "open-meteo",
        "data_type": "observed_and_forecast",
        "data_quality_status": quality,
        "observed_at": obs_time,
        "precipitation_mm": float(current.get("precipitation") or 0.0),
        "rain_1h_mm": round(rain_1h, 2),
        "rain_3h_mm": round(rain_3h, 2),
        "rain_6h_mm": round(rain_6h, 2),
        "rain_24h_mm": round(rain_24h, 2),
        "forecast_rain_3h_mm": round(forecast_3h, 2),
        "forecast_rain_6h_mm": round(forecast_6h, 2),
        "forecast_rain_12h_mm": round(forecast_12h, 2),
        "forecast_rain_24h_mm": round(forecast_24h, 2),
        "precipitation_probability": max_prob,
        "temperature_c": current.get("temperature_2m"),
        "relative_humidity": current.get("relative_humidity_2m"),
        "wind_speed_kmh": current.get("wind_speed_10m"),
        "soil_moisture": round(latest_soil, 3) if latest_soil is not None else None,
        "weather_code": w_code,
        "weather_condition": WMO_WEATHER_CODES.get(w_code, "Unknown"),
        "raw_payload": {"current": current, "hourly_count": len(times)},
    }


async def sync_location_weather(db: Session, location: Location, force_refresh: bool = False) -> WeatherObservation:
    now_mono = time.monotonic()
    if not force_refresh and location.id in _weather_cache:
        expires_at, cached_metrics = _weather_cache[location.id]
        if now_mono < expires_at:
            obs = WeatherObservation(location_id=location.id, **cached_metrics)
            db.add(obs)
            db.commit()
            db.refresh(obs)
            return obs

    try:
        payload = await fetch_open_meteo_weather(location.latitude, location.longitude)
        metrics = _extract_weather_metrics(payload)
        _weather_cache[location.id] = (now_mono + settings.WEATHER_CACHE_TTL_SECONDS, metrics)
        obs = WeatherObservation(location_id=location.id, **metrics)
        db.add(obs)
        db.commit()
        db.refresh(obs)
        return obs
    except Exception as exc:
        logger.error(f"Weather unavailable for {location.name}: {exc}")
        # Honest fallback: record UNAVAILABLE status rather than fabricating fake weather
        obs = WeatherObservation(
            location_id=location.id,
            source="open-meteo-unavailable",
            data_type="unavailable_notice",
            data_quality_status="UNAVAILABLE",
            observed_at=datetime.now(timezone.utc),
            weather_condition=f"External weather API unavailable: {str(exc)[:120]}",
            raw_payload={"error": str(exc)},
        )
        db.add(obs)
        db.commit()
        db.refresh(obs)
        return obs


async def fetch_elevation(lat: float, lon: float) -> Optional[float]:
    try:
        async with httpx.AsyncClient(timeout=settings.REQUEST_TIMEOUT_SECONDS) as client:
            resp = await client.get(settings.OPEN_METEO_ELEVATION_URL, params={"latitude": lat, "longitude": lon})
            resp.raise_for_status()
            data = resp.json()
            elev = data.get("elevation")
            if isinstance(elev, list) and elev:
                return float(elev[0])
    except Exception as exc:
        logger.warning(f"Elevation lookup failed for ({lat}, {lon}): {exc}")
    return None
