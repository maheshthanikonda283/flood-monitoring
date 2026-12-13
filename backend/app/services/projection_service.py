from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.tables import FloodPrediction, Location

START_YEAR = 2026
END_YEAR = 2036

SCENARIOS: Dict[str, Dict[str, Any]] = {
    "baseline": {
        "label": "Historical Trend (Baseline)",
        "description": "Continues recent decade Indian monsoon variability (~1.0%/yr extreme rainfall trend).",
        "annual_rain_intensification": 0.010,
        "annual_exposure_growth": 0.010,
        "sea_river_level_trend_factor": 0.006,
    },
    "ssp2_45": {
        "label": "Moderate Warming (SSP2-4.5)",
        "description": "Middle-of-the-road climate scenario with intensifying peak monsoon events (~2.4%/yr).",
        "annual_rain_intensification": 0.024,
        "annual_exposure_growth": 0.013,
        "sea_river_level_trend_factor": 0.014,
    },
    "ssp5_85": {
        "label": "High Emissions (SSP5-8.5)",
        "description": "Upper-bound stress test with severe extreme precipitation growth (~4.2%/yr).",
        "annual_rain_intensification": 0.042,
        "annual_exposure_growth": 0.016,
        "sea_river_level_trend_factor": 0.025,
    },
}


def _classify_annual_risk(prob: float) -> str:
    if prob >= 0.75:
        return "CRITICAL"
    if prob >= 0.50:
        return "HIGH"
    if prob >= 0.25:
        return "MODERATE"
    return "LOW"


def _adaptation_steps(risk_level: str, year: int) -> List[str]:
    if risk_level == "CRITICAL":
        return [
            f"Prioritize embankment strengthening and floodwall upgrades before {year}.",
            "Expand high-ground relief shelter capacity and telemetry redundancy.",
            "Integrate CWC/NDMA reservoir-release coordination and urban drainage retrofits.",
        ]
    if risk_level == "HIGH":
        return [
            "Upgrade stormwater drainage capacity and permeable floodplain buffers.",
            "Maintain automated water-level gauges and community SMS warning drills.",
        ]
    if risk_level == "MODERATE":
        return [
            "Enforce riverbank zoning and periodic culvert/drain desilting.",
            "Continue real-time weather and soil-moisture monitoring.",
        ]
    return ["Maintain baseline hydrological monitoring and annual preparedness checks."]


def generate_10_year_projections(
    db: Session,
    scenario: str = "ssp2_45",
    location_id: Optional[int] = None,
) -> Dict[str, Any]:
    scenario_key = scenario if scenario in SCENARIOS else "ssp2_45"
    cfg = SCENARIOS[scenario_key]

    q = db.query(Location).filter(Location.is_active.is_(True))
    if location_id is not None:
        q = q.filter(Location.id == location_id)
    locations = q.order_by(Location.state, Location.name).all()

    years = list(range(START_YEAR, END_YEAR + 1))
    aggregate_yearly: List[Dict[str, Any]] = []
    location_summaries: List[Dict[str, Any]] = []

    per_year_probs: Dict[int, List[float]] = {y: [] for y in years}
    per_year_rain_idx: Dict[int, List[float]] = {y: [] for y in years}
    per_year_pop: Dict[int, int] = {y: 0 for y in years}

    for loc in locations:
        latest_pred = (
            db.query(FloodPrediction)
            .filter(FloodPrediction.location_id == loc.id)
            .order_by(FloodPrediction.predicted_at.desc())
            .first()
        )
        # Anchor 2026 baseline probability to basin vulnerability blended with live risk when valid
        base_prob = 0.42 * loc.vulnerability_score
        if latest_pred and latest_pred.data_quality_status == "VALID":
            base_prob = 0.70 * base_prob + 0.30 * max(0.05, float(latest_pred.flood_probability))
        base_prob = min(max(base_prob, 0.08), 0.72)

        series = []
        for idx, year in enumerate(years):
            # Compound climate intensification & drainage/exposure factor
            rain_multiplier = (1.0 + cfg["annual_rain_intensification"]) ** idx
            level_factor = 1.0 + cfg["sea_river_level_trend_factor"] * idx
            drainage_penalty = 1.0 + 0.15 * (1.0 - loc.drainage_index)

            proj_prob = min(0.97, base_prob * (0.65 + 0.35 * rain_multiplier) * level_factor * (0.92 + 0.08 * drainage_penalty))
            proj_prob = round(proj_prob, 4)
            rain_index = round(100.0 * rain_multiplier, 1)
            pop_exposed = int(round(loc.population_at_risk * ((1.0 + cfg["annual_exposure_growth"]) ** idx)))
            r_level = _classify_annual_risk(proj_prob)

            per_year_probs[year].append(proj_prob)
            per_year_rain_idx[year].append(rain_index)
            per_year_pop[year] += pop_exposed

            series.append(
                {
                    "year": year,
                    "projected_flood_probability": proj_prob,
                    "extreme_rainfall_index": rain_index,
                    "projected_population_at_risk": pop_exposed,
                    "projected_risk_level": r_level,
                }
            )

        prob_2026 = series[0]["projected_flood_probability"]
        prob_2036 = series[-1]["projected_flood_probability"]
        final_risk = series[-1]["projected_risk_level"]

        location_summaries.append(
            {
                "location_id": loc.id,
                "name": loc.name,
                "state": loc.state,
                "basin_name": loc.basin.name if loc.basin else "",
                "vulnerability_score": loc.vulnerability_score,
                "prob_2026": prob_2026,
                "prob_2031": series[5]["projected_flood_probability"],
                "prob_2036": prob_2036,
                "risk_2026": series[0]["projected_risk_level"],
                "risk_2036": final_risk,
                "delta_pct_points": round((prob_2036 - prob_2026) * 100.0, 1),
                "population_2026": series[0]["projected_population_at_risk"],
                "population_2036": series[-1]["projected_population_at_risk"],
                "adaptation_steps": _adaptation_steps(final_risk, 2036),
                "yearly_series": series,
            }
        )

    for year in years:
        probs = per_year_probs[year]
        rains = per_year_rain_idx[year]
        avg_prob = round(sum(probs) / len(probs), 4) if probs else 0.0
        avg_rain_idx = round(sum(rains) / len(rains), 1) if rains else 100.0
        aggregate_yearly.append(
            {
                "year": year,
                "avg_flood_probability": avg_prob,
                "avg_extreme_rainfall_index": avg_rain_idx,
                "total_population_at_risk": per_year_pop[year],
                "projected_risk_level": _classify_annual_risk(avg_prob),
            }
        )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "horizon": f"{START_YEAR}-{END_YEAR}",
        "scenario": scenario_key,
        "scenario_meta": cfg,
        "available_scenarios": {k: {"label": v["label"], "description": v["description"]} for k, v in SCENARIOS.items()},
        "methodology": "scenario_based_climate_projection_not_deterministic_forecast",
        "disclaimer": (
            "10-year (2026-2036) projections reflect climate-scenario stress modeling for planning and resilience. "
            "They are not deterministic weather forecasts for specific future dates. Always follow official IMD, CWC, and NDMA advisories."
        ),
        "aggregate_yearly": aggregate_yearly,
        "locations": location_summaries,
    }
