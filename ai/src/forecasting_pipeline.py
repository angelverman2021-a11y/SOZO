"""
SOZO AI Medicine Demand Forecasting Pipeline (Random Forest Regressor).

Supports supply-chain logistics and inventory redistribution only.
Does NOT perform medical diagnosis or clinical prescription.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error


FEATURE_COLUMNS = [
    "camp_occupancy",
    "active_sos_count",
    "avg_flood_depth_cm",
    "rainfall_mm_24h",
    "lag_demand_1d",
    "rolling_mean_3d",
    "day_of_disaster",
]
TARGET_COLUMN = "units_consumed"


@dataclass(frozen=True)
class EvaluationReport:
    rf_mae: float
    rf_rmse: float
    baseline_mae: float
    baseline_rmse: float


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Sort chronologically per camp/item and compute lag & rolling features without leakage."""
    out = df.sort_values(["camp_id", "item_category", "timestamp"]).copy()
    grouped = out.groupby(["camp_id", "item_category"])[TARGET_COLUMN]
    out["lag_demand_1d"] = grouped.shift(1)
    out["rolling_mean_3d"] = grouped.transform(lambda s: s.shift(1).rolling(3, min_periods=1).mean())
    return out.dropna(subset=FEATURE_COLUMNS + [TARGET_COLUMN])


def time_based_split(df: pd.DataFrame, train_ratio: float = 0.8) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chronological train/test split to preserve temporal causality."""
    ordered = df.sort_values("timestamp")
    split_idx = int(len(ordered) * train_ratio)
    return ordered.iloc[:split_idx], ordered.iloc[split_idx:]


def train_and_evaluate(df: pd.DataFrame) -> tuple[RandomForestRegressor, EvaluationReport]:
    """Train Random Forest Regressor and compare against 3-day moving-average baseline."""
    featured = engineer_features(df)
    train_df, test_df = time_based_split(featured, train_ratio=0.8)

    X_train, y_train = train_df[FEATURE_COLUMNS], train_df[TARGET_COLUMN]
    X_test, y_test = test_df[FEATURE_COLUMNS], test_df[TARGET_COLUMN]

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=10,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    rf_preds = np.clip(model.predict(X_test), 0.0, None)
    baseline_preds = test_df["rolling_mean_3d"].to_numpy()

    report = EvaluationReport(
        rf_mae=float(mean_absolute_error(y_test, rf_preds)),
        rf_rmse=float(root_mean_squared_error(y_test, rf_preds)),
        baseline_mae=float(mean_absolute_error(y_test, baseline_preds)),
        baseline_rmse=float(root_mean_squared_error(y_test, baseline_preds)),
    )
    return model, report


def assess_shortage_and_redistribution(
    camp_stocks: list[dict[str, Any]],
    safety_buffer: float = 1.20,
) -> dict[str, Any]:
    """
    Evaluate shortage risk per camp and propose surplus-to-deficit transfers.
    Each entry in camp_stocks expects: camp_id, item_code, current_stock, predicted_demand.
    """
    alerts = []
    surpluses = []
    deficits = []

    for row in camp_stocks:
        pred = float(row["predicted_demand"])
        stock = int(row["current_stock"])
        safety_target = pred * safety_buffer

        if stock < pred:
            risk = "HIGH"
        elif stock < safety_target:
            risk = "MEDIUM"
        else:
            risk = "LOW"

        alerts.append({
            "camp_id": row["camp_id"],
            "item_code": row["item_code"],
            "current_stock": stock,
            "predicted_demand": round(pred, 1),
            "shortage_risk": risk,
            "recommended_restock": max(0, int(np.ceil(safety_target - stock))),
        })

        if stock < safety_target:
            deficits.append({**row, "need": int(np.ceil(safety_target - stock))})
        elif stock > pred * 1.5:
            surpluses.append({**row, "excess": int(np.floor(stock - pred * 1.5))})

    transfers = []
    for d in deficits:
        for s in surpluses:
            if d["item_code"] == s["item_code"] and d["need"] > 0 and s["excess"] > 0:
                qty = min(d["need"], s["excess"])
                transfers.append({
                    "from_camp_id": s["camp_id"],
                    "to_camp_id": d["camp_id"],
                    "item_code": d["item_code"],
                    "transfer_quantity": qty,
                })
                d["need"] -= qty
                s["excess"] -= qty

    return {"alerts": alerts, "redistribution_suggestions": transfers}
