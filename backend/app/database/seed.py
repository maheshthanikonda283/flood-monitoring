from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.tables import (
    EmergencyShelter,
    HistoricalFloodEvent,
    Location,
    RiverBasin,
    SensorStation,
    User,
)


BASINS_DATA = [
    {
        "name": "Brahmaputra Basin",
        "river_name": "Brahmaputra",
        "states_covered": "Assam, Arunachal Pradesh",
        "catchment_area_sq_km": 194413.0,
        "vulnerability_tier": "CRITICAL",
        "description": "High monsoon sediment load and braided river channels cause frequent annual inundation in Assam.",
    },
    {
        "name": "Kosi Basin",
        "river_name": "Kosi",
        "states_covered": "Bihar",
        "catchment_area_sq_km": 74500.0,
        "vulnerability_tier": "CRITICAL",
        "description": "Dynamic Himalayan river with steep upstream gradient entering flat North Bihar plains.",
    },
    {
        "name": "Ganga Basin",
        "river_name": "Ganga",
        "states_covered": "Uttar Pradesh, Bihar, West Bengal",
        "catchment_area_sq_km": 861452.0,
        "vulnerability_tier": "HIGH",
        "description": "India's largest river basin; monsoon tributary inflows drive sustained riverine flooding.",
    },
    {
        "name": "Damodar Basin",
        "river_name": "Damodar",
        "states_covered": "West Bengal, Jharkhand",
        "catchment_area_sq_km": 23370.0,
        "vulnerability_tier": "HIGH",
        "description": "Lower Damodar valley experiences rapid flood peaks during cyclonic depressions and dam releases.",
    },
    {
        "name": "Mahanadi Basin",
        "river_name": "Mahanadi",
        "states_covered": "Odisha, Chhattisgarh",
        "catchment_area_sq_km": 141589.0,
        "vulnerability_tier": "HIGH",
        "description": "Deltaic Odisha plains face combined riverine peaks and Bay of Bengal storm surges.",
    },
    {
        "name": "Periyar Basin",
        "river_name": "Periyar",
        "states_covered": "Kerala",
        "catchment_area_sq_km": 5398.0,
        "vulnerability_tier": "HIGH",
        "description": "Steep Western Ghats catchment with intense orographic monsoon rainfall and rapid runoff.",
    },
    {
        "name": "Godavari Basin",
        "river_name": "Godavari",
        "states_covered": "Maharashtra, Telangana, Andhra Pradesh",
        "catchment_area_sq_km": 312812.0,
        "vulnerability_tier": "HIGH",
        "description": "Peninsular India's largest river; heavy Vidarbha/Marathwada rains drive downstream surges at Bhadrachalam.",
    },
    {
        "name": "Krishna Basin",
        "river_name": "Krishna",
        "states_covered": "Maharashtra, Karnataka, Telangana, Andhra Pradesh",
        "catchment_area_sq_km": 258948.0,
        "vulnerability_tier": "MODERATE",
        "description": "Regulated by major reservoirs; extreme Western Ghats rainfall can trigger rapid downstream releases.",
    },
]

LOCATIONS_DATA = [
    {
        "code": "AS-GUW-01",
        "name": "Guwahati (Pandu)",
        "district": "Kamrup Metropolitan",
        "state": "Assam",
        "basin": "Brahmaputra Basin",
        "latitude": 26.1714,
        "longitude": 91.6914,
        "elevation_m": 55.0,
        "terrain_slope_deg": 1.2,
        "distance_from_river_km": 0.4,
        "drainage_index": 0.35,
        "vulnerability_score": 0.88,
        "population_at_risk": 420000,
        "baseline_level_m": 46.2,
        "warning_threshold_m": 48.68,
        "danger_threshold_m": 49.68,
    },
    {
        "code": "AS-DIB-02",
        "name": "Dibrugarh",
        "district": "Dibrugarh",
        "state": "Assam",
        "basin": "Brahmaputra Basin",
        "latitude": 27.4728,
        "longitude": 94.9120,
        "elevation_m": 108.0,
        "terrain_slope_deg": 1.5,
        "distance_from_river_km": 0.8,
        "drainage_index": 0.38,
        "vulnerability_score": 0.85,
        "population_at_risk": 210000,
        "baseline_level_m": 102.5,
        "warning_threshold_m": 104.6,
        "danger_threshold_m": 105.7,
    },
    {
        "code": "BR-SUP-03",
        "name": "Supaul (Birpur)",
        "district": "Supaul",
        "state": "Bihar",
        "basin": "Kosi Basin",
        "latitude": 26.5227,
        "longitude": 87.0185,
        "elevation_m": 52.0,
        "terrain_slope_deg": 0.8,
        "distance_from_river_km": 0.6,
        "drainage_index": 0.30,
        "vulnerability_score": 0.90,
        "population_at_risk": 350000,
        "baseline_level_m": 44.0,
        "warning_threshold_m": 46.5,
        "danger_threshold_m": 47.7,
    },
    {
        "code": "BR-PAT-04",
        "name": "Patna (Gandhi Ghat)",
        "district": "Patna",
        "state": "Bihar",
        "basin": "Ganga Basin",
        "latitude": 25.6207,
        "longitude": 85.1715,
        "elevation_m": 53.0,
        "terrain_slope_deg": 0.7,
        "distance_from_river_km": 0.5,
        "drainage_index": 0.34,
        "vulnerability_score": 0.82,
        "population_at_risk": 580000,
        "baseline_level_m": 45.8,
        "warning_threshold_m": 47.6,
        "danger_threshold_m": 48.6,
    },
    {
        "code": "UP-VNS-05",
        "name": "Varanasi",
        "district": "Varanasi",
        "state": "Uttar Pradesh",
        "basin": "Ganga Basin",
        "latitude": 25.3176,
        "longitude": 83.0104,
        "elevation_m": 78.0,
        "terrain_slope_deg": 1.1,
        "distance_from_river_km": 0.7,
        "drainage_index": 0.42,
        "vulnerability_score": 0.74,
        "population_at_risk": 310000,
        "baseline_level_m": 67.5,
        "warning_threshold_m": 70.26,
        "danger_threshold_m": 71.26,
    },
    {
        "code": "UP-PRY-06",
        "name": "Prayagraj (Sangam)",
        "district": "Prayagraj",
        "state": "Uttar Pradesh",
        "basin": "Ganga Basin",
        "latitude": 25.4358,
        "longitude": 81.8463,
        "elevation_m": 98.0,
        "terrain_slope_deg": 1.3,
        "distance_from_river_km": 0.9,
        "drainage_index": 0.45,
        "vulnerability_score": 0.72,
        "population_at_risk": 290000,
        "baseline_level_m": 80.2,
        "warning_threshold_m": 83.73,
        "danger_threshold_m": 84.73,
    },
    {
        "code": "WB-DGP-07",
        "name": "Durgapur (Damodar)",
        "district": "Paschim Bardhaman",
        "state": "West Bengal",
        "basin": "Damodar Basin",
        "latitude": 23.5204,
        "longitude": 87.3119,
        "elevation_m": 65.0,
        "terrain_slope_deg": 1.8,
        "distance_from_river_km": 1.2,
        "drainage_index": 0.48,
        "vulnerability_score": 0.76,
        "population_at_risk": 240000,
        "baseline_level_m": 58.0,
        "warning_threshold_m": 61.2,
        "danger_threshold_m": 62.5,
    },
    {
        "code": "OD-CTC-08",
        "name": "Cuttack (Naraj)",
        "district": "Cuttack",
        "state": "Odisha",
        "basin": "Mahanadi Basin",
        "latitude": 20.4625,
        "longitude": 85.7745,
        "elevation_m": 28.0,
        "terrain_slope_deg": 0.9,
        "distance_from_river_km": 0.6,
        "drainage_index": 0.36,
        "vulnerability_score": 0.84,
        "population_at_risk": 390000,
        "baseline_level_m": 22.8,
        "warning_threshold_m": 25.41,
        "danger_threshold_m": 26.41,
    },
    {
        "code": "KL-ALV-09",
        "name": "Aluva (Periyar)",
        "district": "Ernakulam",
        "state": "Kerala",
        "basin": "Periyar Basin",
        "latitude": 10.1004,
        "longitude": 76.3570,
        "elevation_m": 11.0,
        "terrain_slope_deg": 2.4,
        "distance_from_river_km": 0.5,
        "drainage_index": 0.40,
        "vulnerability_score": 0.83,
        "population_at_risk": 275000,
        "baseline_level_m": 3.2,
        "warning_threshold_m": 5.5,
        "danger_threshold_m": 6.5,
    },
    {
        "code": "MH-NSK-10",
        "name": "Nashik (Ramkund)",
        "district": "Nashik",
        "state": "Maharashtra",
        "basin": "Godavari Basin",
        "latitude": 19.9975,
        "longitude": 73.7898,
        "elevation_m": 565.0,
        "terrain_slope_deg": 3.5,
        "distance_from_river_km": 0.4,
        "drainage_index": 0.60,
        "vulnerability_score": 0.58,
        "population_at_risk": 140000,
        "baseline_level_m": 556.0,
        "warning_threshold_m": 559.0,
        "danger_threshold_m": 560.2,
    },
    {
        "code": "TG-BHD-11",
        "name": "Bhadrachalam",
        "district": "Bhadradri Kothagudem",
        "state": "Telangana",
        "basin": "Godavari Basin",
        "latitude": 17.6688,
        "longitude": 80.8936,
        "elevation_m": 51.0,
        "terrain_slope_deg": 1.4,
        "distance_from_river_km": 0.6,
        "drainage_index": 0.41,
        "vulnerability_score": 0.81,
        "population_at_risk": 195000,
        "baseline_level_m": 39.5,
        "warning_threshold_m": 43.0,
        "danger_threshold_m": 45.3,
    },
    {
        "code": "TG-NGS-12",
        "name": "Nagarjuna Sagar (Krishna)",
        "district": "Nalgonda",
        "state": "Telangana",
        "basin": "Krishna Basin",
        "latitude": 16.5760,
        "longitude": 79.3125,
        "elevation_m": 150.0,
        "terrain_slope_deg": 2.9,
        "distance_from_river_km": 1.1,
        "drainage_index": 0.56,
        "vulnerability_score": 0.52,
        "population_at_risk": 95000,
        "baseline_level_m": 142.0,
        "warning_threshold_m": 145.5,
        "danger_threshold_m": 147.0,
    },
]

HISTORICAL_EVENTS = [
    ("Assam", "Brahmaputra Basin", "2022 Assam & Silchar Monsoon Floods", "2022-06-18", 215.4, 50.85, "CRITICAL", 5400000, "NDMA / ASDMA Situation Reports"),
    ("Assam", "Brahmaputra Basin", "2020 Brahmaputra Peak Surge", "2020-07-14", 184.2, 50.42, "CRITICAL", 2800000, "CWC / ASDMA Flood Bulletin"),
    ("Bihar", "Kosi Basin", "2008 Kosi Embankment Breach Flood", "2008-08-18", 232.0, 49.10, "CRITICAL", 3300000, "NDMA Historical Compendium"),
    ("Bihar", "Ganga Basin", "2019 Patna Urban & Ganga Flood", "2019-09-29", 198.5, 49.85, "HIGH", 1900000, "IMD / Bihar WRD Archive"),
    ("Uttar Pradesh", "Ganga Basin", "2021 Varanasi & Prayagraj Monsoon Flood", "2021-08-11", 156.0, 72.10, "HIGH", 650000, "CWC Upper Ganga Division"),
    ("West Bengal", "Damodar Basin", "2021 Lower Damodar Post-Cyclone Flood", "2021-09-30", 174.8, 63.10, "HIGH", 480000, "WB Irrigation & Waterways Dept"),
    ("Odisha", "Mahanadi Basin", "2022 Mahanadi Delta Flood", "2022-08-16", 189.0, 27.05, "CRITICAL", 800000, "OSDMA / CWC Odisha"),
    ("Kerala", "Periyar Basin", "2018 Kerala Extreme Monsoon Flood", "2018-08-15", 310.2, 7.65, "CRITICAL", 5400000, "KSDMA / CWC Study Report"),
    ("Maharashtra", "Godavari Basin", "2019 Nashik Upper Godavari Flood", "2019-08-05", 168.4, 560.90, "HIGH", 180000, "Maharashtra WRD"),
    ("Telangana", "Godavari Basin", "2022 Bhadrachalam Godavari Third Warning Flood", "2022-07-15", 205.6, 46.80, "CRITICAL", 320000, "Telangana SDMA / CWC"),
]


def seed_database(db: Session) -> None:
    if not db.query(User).filter(User.email == "admin@floodguard.in").first():
        db.add_all(
            [
                User(
                    email="admin@floodguard.in",
                    full_name="NDMA Command Admin",
                    hashed_password=hash_password("Admin@123"),
                    role="admin",
                ),
                User(
                    email="operator@floodguard.in",
                    full_name="State Control Operator",
                    hashed_password=hash_password("Operator@123"),
                    role="operator",
                ),
            ]
        )
        db.commit()

    basin_map = {}
    for b in BASINS_DATA:
        existing = db.query(RiverBasin).filter(RiverBasin.name == b["name"]).first()
        if not existing:
            existing = RiverBasin(**b)
            db.add(existing)
            db.commit()
            db.refresh(existing)
        basin_map[b["name"]] = existing

    loc_map = {}
    for item in LOCATIONS_DATA:
        existing = db.query(Location).filter(Location.code == item["code"]).first()
        if not existing:
            basin = basin_map[item["basin"]]
            existing = Location(
                code=item["code"],
                name=item["name"],
                district=item["district"],
                state=item["state"],
                basin_id=basin.id,
                latitude=item["latitude"],
                longitude=item["longitude"],
                elevation_m=item["elevation_m"],
                terrain_slope_deg=item["terrain_slope_deg"],
                distance_from_river_km=item["distance_from_river_km"],
                drainage_index=item["drainage_index"],
                vulnerability_score=item["vulnerability_score"],
                population_at_risk=item["population_at_risk"],
            )
            db.add(existing)
            db.commit()
            db.refresh(existing)
        loc_map[item["code"]] = existing

        station_code = f"STN-{item['code']}"
        if not db.query(SensorStation).filter(SensorStation.station_code == station_code).first():
            db.add(
                SensorStation(
                    station_code=station_code,
                    name=f"{item['name']} Virtual Gauge",
                    location_id=existing.id,
                    river_name=basin_map[item["basin"]].river_name,
                    latitude=item["latitude"] + 0.004,
                    longitude=item["longitude"] + 0.004,
                    baseline_level_m=item["baseline_level_m"],
                    warning_threshold_m=item["warning_threshold_m"],
                    danger_threshold_m=item["danger_threshold_m"],
                    sampling_interval_sec=15,
                    is_simulated=True,
                    status="ONLINE",
                    mqtt_topic=f"floodguard/sensors/{item['code'].lower()}/telemetry",
                )
            )
            db.commit()

        if not db.query(EmergencyShelter).filter(EmergencyShelter.location_id == existing.id).first():
            db.add(
                EmergencyShelter(
                    location_id=existing.id,
                    name=f"{item['name']} High-Ground Relief Center",
                    shelter_type="District Relief Camp",
                    latitude=item["latitude"] + 0.025,
                    longitude=item["longitude"] - 0.02,
                    capacity=1200,
                    elevation_m=item["elevation_m"] + 14.0,
                    contact_number="1070 / 112",
                    status="STANDBY",
                )
            )
            db.commit()

    if db.query(HistoricalFloodEvent).count() == 0:
        for state, basin_name, event_name, dt_str, rain, level, sev, pop, src in HISTORICAL_EVENTS:
            db.add(
                HistoricalFloodEvent(
                    state=state,
                    basin_name=basin_name,
                    event_name=event_name,
                    event_date=datetime.strptime(dt_str, "%Y-%m-%d").replace(tzinfo=timezone.utc),
                    peak_rainfall_24h_mm=rain,
                    peak_water_level_m=level,
                    severity=sev,
                    affected_population=pop,
                    source=src,
                    notes="Documented public flood event summary for historical benchmarking.",
                )
            )
        db.commit()
