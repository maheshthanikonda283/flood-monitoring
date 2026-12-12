import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier
from sqlalchemy.orm import Session

from app.core.config import ROOT_DIR
from app.core.logging_config import logger
from app.models.tables import ModelMetric

MODELS_DIR = ROOT_DIR / "models" / "trained"
DATA_SAMPLE_DIR = ROOT_DIR / "data" / "sample"
DATA_PROCESSED_DIR = ROOT_DIR / "data" / "processed"

FEATURE_COLUMNS = [
    "rain_1h_mm",
    "rain_3h_mm",
    "rain_6h_mm",
    "rain_24h_mm",
    "forecast_rain_mm",
    "water_level_ratio",
    "prev_water_level_ratio",
    "rate_of_change_m_hr",
    "soil_moisture",
    "temperature_c",
    "relative_humidity",
    "elevation_m",
    "terrain_slope_deg",
    "distance_from_river_km",
]

MODEL_STATUS_LABEL = "experimental_hydrological_benchmark"


def build_hydrological_benchmark_dataset(
    output_csv: Path = DATA_SAMPLE_DIR / "india_hydro_benchmark.csv",
    n_days: int = 180,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Constructs a chronological multi-basin hydrological benchmark dataset calibrated
    to Indian monsoon/non-monsoon physical thresholds (CWC danger-level exceedance).
    Explicitly labeled as an experimental benchmark until connected to live CWC gauge archives.
    """
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    start_dt = datetime(2024, 5, 1, 0, 0, tzinfo=timezone.utc)

    basins = [
        ("Brahmaputra", 55.0, 1.2, 0.4, 0.35),
        ("Kosi", 52.0, 0.8, 0.6, 0.30),
        ("Ganga", 65.0, 1.0, 0.7, 0.40),
        ("Mahanadi", 28.0, 0.9, 0.6, 0.36),
        ("Periyar", 11.0, 2.4, 0.5, 0.40),
        ("Godavari", 51.0, 1.4, 0.6, 0.41),
    ]

    rows: List[Dict[str, Any]] = []
    steps = n_days * 4  # 6-hour hydrological intervals
    for b_idx, (b_name, elev, slope, dist, _) in enumerate(basins):
        water_ratio = 0.20
        soil = 0.28
        for step in range(steps):
            ts = start_dt + timedelta(hours=6 * step)
            # Monsoon seasonality peak around July-August (days 45-120)
            day_of_series = step / 4.0
            monsoon_factor = np.exp(-((day_of_series - 80.0) ** 2) / (2 * 32.0 ** 2))
            storm = 1.0 if rng.random() < (0.04 + 0.14 * monsoon_factor) else 0.0

            rain_1h = float(max(0.0, rng.gamma(1.3, 4.0 * monsoon_factor + 18.0 * storm) - 1.0))
            rain_3h = float(max(rain_1h, rain_1h * rng.uniform(1.8, 2.7)))
            rain_6h = float(max(rain_3h, rain_3h * rng.uniform(1.4, 2.1)))
            rain_24h = float(max(rain_6h, rain_6h * rng.uniform(1.5, 2.8) + 15.0 * storm))
            forecast_rain = float(max(0.0, rain_6h * rng.uniform(0.6, 1.35) + rng.normal(0, 2.0)))

            soil = float(np.clip(0.92 * soil + 0.0028 * rain_6h + rng.normal(0, 0.01), 0.10, 0.95))
            prev_ratio = water_ratio
            runoff_drive = 0.0042 * rain_6h + 0.0018 * rain_24h + 0.18 * max(0.0, soil - 0.5)
            recession = 0.14 * (water_ratio - 0.20)
            water_ratio = float(np.clip(prev_ratio + runoff_drive - recession + rng.normal(0, 0.03), 0.05, 1.45))
            rate_m_hr = float(np.clip((water_ratio - prev_ratio) * 0.65, -1.5, 2.5))

            temp = float(np.clip(31.0 - 4.0 * monsoon_factor + rng.normal(0, 1.8), 18.0, 42.0))
            hum = float(np.clip(62.0 + 28.0 * monsoon_factor + 0.15 * rain_6h + rng.normal(0, 4.0), 35.0, 99.0))

            # Physical flood exceedance criterion: water_ratio >= 0.95 OR extreme combined runoff
            flood_score = (
                1.35 * water_ratio
                + 0.012 * rain_24h
                + 0.018 * rain_6h
                + 0.35 * max(0.0, rate_m_hr)
                + 0.40 * soil
                - 0.0015 * elev
                - 0.04 * dist
            )
            flood_label = int(water_ratio >= 0.95 or (flood_score > 1.72 and rain_24h > 65.0))

            rows.append(
                {
                    "timestamp": ts.isoformat(),
                    "basin": b_name,
                    "rain_1h_mm": round(rain_1h, 2),
                    "rain_3h_mm": round(rain_3h, 2),
                    "rain_6h_mm": round(rain_6h, 2),
                    "rain_24h_mm": round(rain_24h, 2),
                    "forecast_rain_mm": round(forecast_rain, 2),
                    "water_level_ratio": round(water_ratio, 4),
                    "prev_water_level_ratio": round(prev_ratio, 4),
                    "rate_of_change_m_hr": round(rate_m_hr, 4),
                    "soil_moisture": round(soil, 4),
                    "temperature_c": round(temp, 2),
                    "relative_humidity": round(hum, 2),
                    "elevation_m": elev,
                    "terrain_slope_deg": slope,
                    "distance_from_river_km": dist,
                    "flood_occurred": flood_label,
                }
            )

    df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
    df.to_csv(output_csv, index=False)
    return df


def _evaluate_binary_classifier(name: str, model: Any, X_test: np.ndarray, y_test: np.ndarray) -> Dict[str, Any]:
    probs = model.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.5).astype(int)
    cm = confusion_matrix(y_test, preds, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    far = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

    prob_true, prob_pred = calibration_curve(y_test, probs, n_bins=5, strategy="uniform")
    calibration = [
        {"mean_predicted": round(float(p), 4), "fraction_positive": round(float(t), 4)}
        for p, t in zip(prob_pred, prob_true)
    ]

    return {
        "model_name": name,
        "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, preds, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, probs)), 4) if len(np.unique(y_test)) > 1 else 0.5,
        "pr_auc": round(float(average_precision_score(y_test, probs)), 4) if len(np.unique(y_test)) > 1 else 0.0,
        "brier_score": round(float(brier_score_loss(y_test, probs)), 4),
        "false_alarm_rate": round(far, 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "calibration_curve": calibration,
    }


def train_and_evaluate_models(db: Session | None = None) -> List[Dict[str, Any]]:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    dataset_path = DATA_SAMPLE_DIR / "india_hydro_benchmark.csv"
    if not dataset_path.exists():
        df = build_hydrological_benchmark_dataset(dataset_path)
    else:
        df = pd.read_csv(dataset_path).sort_values("timestamp").reset_index(drop=True)

    # Time-aware chronological split (no future leakage)
    split_idx = int(len(df) * 0.75)
    train_df = df.iloc[:split_idx].copy()
    test_df = df.iloc[split_idx:].copy()

    train_df.to_csv(DATA_PROCESSED_DIR / "train_chronological.csv", index=False)
    test_df.to_csv(DATA_PROCESSED_DIR / "test_chronological.csv", index=False)

    X_train = train_df[FEATURE_COLUMNS].values
    y_train = train_df["flood_occurred"].values
    X_test = test_df[FEATURE_COLUMNS].values
    y_test = test_df["flood_occurred"].values

    pos_count = max(int(y_train.sum()), 1)
    neg_count = max(int((1 - y_train).sum()), 1)
    scale_pos = neg_count / pos_count

    candidates = {
        "logistic_regression": CalibratedClassifierCV(
            Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, class_weight="balanced"))]),
            method="sigmoid",
            cv=3,
        ),
        "random_forest": CalibratedClassifierCV(
            RandomForestClassifier(
                n_estimators=180,
                max_depth=10,
                min_samples_leaf=4,
                class_weight="balanced_subsample",
                random_state=42,
                n_jobs=-1,
            ),
            method="isotonic",
            cv=3,
        ),
        "xgboost": CalibratedClassifierCV(
            XGBClassifier(
                n_estimators=180,
                max_depth=5,
                learning_rate=0.06,
                subsample=0.85,
                colsample_bytree=0.85,
                scale_pos_weight=scale_pos,
                eval_metric="logloss",
                random_state=42,
            ),
            method="isotonic",
            cv=3,
        ),
    }

    results: List[Dict[str, Any]] = []
    best_model_name = None
    best_score = -1.0

    for name, clf in candidates.items():
        clf.fit(X_train, y_train)
        metrics = _evaluate_binary_classifier(name, clf, X_test, y_test)

        # Extract feature importances where supported
        feat_imp: Dict[str, float] = {}
        try:
            base_est = clf.calibrated_classifiers_[0].estimator
            if hasattr(base_est, "feature_importances_"):
                for col, imp in zip(FEATURE_COLUMNS, base_est.feature_importances_):
                    feat_imp[col] = round(float(imp), 4)
            elif hasattr(base_est, "named_steps") and hasattr(base_est.named_steps["clf"], "coef_"):
                coefs = np.abs(base_est.named_steps["clf"].coef_[0])
                coefs = coefs / max(coefs.sum(), 1e-9)
                for col, imp in zip(FEATURE_COLUMNS, coefs):
                    feat_imp[col] = round(float(imp), 4)
        except Exception:
            pass

        metrics["feature_importances"] = feat_imp
        metrics["train_samples"] = int(len(train_df))
        metrics["test_samples"] = int(len(test_df))
        metrics["training_status"] = MODEL_STATUS_LABEL
        metrics["version"] = "v1.0-calibrated"
        metrics["dataset_description"] = (
            "Chronological 75/25 split on multi-basin Indian hydrological benchmark (experimental, non-operational)."
        )

        joblib.dump(clf, MODELS_DIR / f"{name}.joblib")
        results.append(metrics)

        # Prioritize flood-event recall & PR-AUC
        composite = 0.55 * metrics["recall"] + 0.45 * metrics["pr_auc"]
        if composite > best_score:
            best_score = composite
            best_model_name = name

    for r in results:
        r["is_active"] = r["model_name"] == best_model_name

    with open(MODELS_DIR / "evaluation_summary.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    if db is not None:
        db.query(ModelMetric).update({"is_active": False})
        for r in results:
            db.add(
                ModelMetric(
                    model_name=r["model_name"],
                    version=r["version"],
                    training_status=r["training_status"],
                    dataset_description=r["dataset_description"],
                    train_samples=r["train_samples"],
                    test_samples=r["test_samples"],
                    precision=r["precision"],
                    recall=r["recall"],
                    f1_score=r["f1_score"],
                    roc_auc=r["roc_auc"],
                    pr_auc=r["pr_auc"],
                    brier_score=r["brier_score"],
                    false_alarm_rate=r["false_alarm_rate"],
                    confusion_matrix=r["confusion_matrix"],
                    calibration_curve=r["calibration_curve"],
                    feature_importances=r["feature_importances"],
                    is_active=r["is_active"],
                )
            )
        db.commit()

    logger.info(f"Trained & evaluated {len(results)} models. Active model: {best_model_name}")
    return results


def load_active_model(preferred_name: str | None = None) -> Tuple[str, Any]:
    if preferred_name:
        path = MODELS_DIR / f"{preferred_name}.joblib"
        if path.exists():
            return preferred_name, joblib.load(path)

    summary_path = MODELS_DIR / "evaluation_summary.json"
    if summary_path.exists():
        with open(summary_path, "r", encoding="utf-8") as f:
            summary = json.load(f)
        for item in summary:
            if item.get("is_active"):
                p = MODELS_DIR / f"{item['model_name']}.joblib"
                if p.exists():
                    return item["model_name"], joblib.load(p)

    for fallback in ("xgboost", "random_forest", "logistic_regression"):
        p = MODELS_DIR / f"{fallback}.joblib"
        if p.exists():
            return fallback, joblib.load(p)

    raise FileNotFoundError("No trained ML models found in models/trained/. Run training pipeline first.")
