# 05 — AI Medicine Demand Forecasting & Medical Logistics

> **Strict Scope Boundary**
> The SOZO AI module is designed **exclusively for supply-chain logistics, demand forecasting, and inventory redistribution**. It does **not** perform medical diagnosis, clinical triage decisions, or drug prescription.

---

## 1. Forecasting Architecture

```mermaid
flowchart LR
    HIST["Historical Camp Consumption + Weather/Flood Logs"] --> FE["Feature Engineering"]
    SOS["Active SOS Counts & Catchment Severity"] --> FE
    FE --> SPLIT["Time-Based Train / Test Split"]
    SPLIT --> BASE["Moving-Average Baseline"]
    SPLIT --> RF["Scikit-learn Random Forest Regressor"]
    BASE --> EVAL["MAE & RMSE Evaluation"]
    RF --> EVAL
    EVAL --> PRED["24h–72h Medicine Demand Forecast"]
    PRED --> SHORT["Shortage Risk & Redistribution Engine"]
    SHORT --> API["FastAPI (/api/v1/forecast/demand)"]
```

---

## 2. Dataset Structure

Each row represents a `(camp_id, item_category, date)` observation:

| Column | Type | Description |
| :--- | :--- | :--- |
| `timestamp` | `datetime` | Daily or 6-hour aggregation bucket |
| `camp_id` | `string` | Relief camp identifier |
| `item_category` | `string` | `ors`, `antibiotics`, `first_aid`, `insulin`, `water_purification`, `antiseptic` |
| `camp_occupancy` | `int` | Current sheltered population at camp |
| `active_sos_count` | `int` | Active SOS requests within 10 km catchment |
| `avg_flood_depth_cm` | `float` | Mean reported flood depth in catchment |
| `rainfall_mm_24h` | `float` | 24-hour cumulative rainfall |
| `lag_demand_1d` | `float` | Previous day's consumption |
| `rolling_mean_3d` | `float` | 3-day rolling average consumption |
| `units_consumed` | `float` | **Target variable** (units dispensed) |

---

## 3. Feature Engineering & Model Pipeline

- **Temporal Features**: `day_of_disaster` (days since flood onset), `is_weekend`, cyclical hour/day encodings.
- **Lag & Rolling Features**: `lag_demand_1d`, `lag_demand_3d`, `rolling_mean_3d`, `rolling_std_3d` (computed strictly using past data to prevent leakage).
- **Disaster Context Features**: `sos_per_capita`, `flood_severity_index`, `waterborne_risk_flag` (high rainfall + flood depth > 50 cm).
- **Time-Based Train/Test Split**: Chronological split (e.g., first 80% of timeline for training, final 20% for testing)—**never random shuffle**, preserving temporal causality.
- **Baseline Comparison**: Every Random Forest model is benchmarked against a **3-day Moving-Average Baseline**.
- **Evaluation Metrics**:
  - **MAE (Mean Absolute Error)**: Average unit error per camp/item.
  - **RMSE (Root Mean Squared Error)**: Penalizes large under-predictions during demand spikes.

---

## 4. Shortage Prediction & Redistribution Recommendations

1. **Shortage Risk Classification**:
   - `safety_stock = predicted_demand * AI_SHORTAGE_SAFETY_BUFFER` (default `1.20`).
   - If `current_stock < predicted_demand` → `HIGH` shortage risk.
   - If `current_stock < safety_stock` → `MEDIUM` shortage risk.
   - Otherwise → `LOW`.
2. **Inventory Redistribution**:
   - Camps with `surplus = current_stock - (predicted_demand * 1.5)` are paired with deficit camps within the lowest PostGIS travel distance, generating actionable transfer manifests (`from_camp_id`, `to_camp_id`, `item_code`, `transfer_quantity`).

Reference implementation template: [`ai/src/forecasting_pipeline.py`](../ai/src/forecasting_pipeline.py).
