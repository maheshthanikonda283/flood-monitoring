"""CLI script to run one simulation tick across all virtual river stations."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.database.seed import seed_database
from app.database.session import Base, SessionLocal, engine
from app.sensors.simulator import simulate_all_stations


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        readings = simulate_all_stations(db)
        print(f"Generated {len(readings)} simulated river sensor readings.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
