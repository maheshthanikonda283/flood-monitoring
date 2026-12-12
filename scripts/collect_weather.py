"""CLI script to collect live Open-Meteo weather data for all monitored Indian locations."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.database.seed import seed_database
from app.database.session import Base, SessionLocal, engine
from app.models.tables import Location
from app.services.weather_service import sync_location_weather


async def run():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        locs = db.query(Location).all()
        for loc in locs:
            obs = await sync_location_weather(db, loc, force_refresh=True)
            print(f"{loc.name:24s} | {obs.data_quality_status:12s} | Rain 1h={obs.rain_1h_mm}mm | Temp={obs.temperature_c}C")
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(run())
