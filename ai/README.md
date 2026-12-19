# SOZO AI Medical Logistics (`ai/`)

Scikit-learn **Random Forest Regressor** pipeline for medicine demand forecasting, shortage prediction, and inter-camp inventory redistribution.

> **Scope**: Supply-chain logistics and planning only. Does **not** perform medical diagnosis or prescription.

## Contents
- `src/forecasting_pipeline.py` — Feature engineering, chronological train/test split, Moving-Average baseline comparison, MAE/RMSE evaluation, shortage alerting, and redistribution recommendations.
- `requirements.txt` — Python ML dependencies (`scikit-learn`, `pandas`, `numpy`, `joblib`).

## Status
- **Template Implemented**: Pipeline logic and evaluation harness in `src/forecasting_pipeline.py`.
- **Planned**: Training on historical disaster relief datasets and FastAPI `/api/v1/forecast/demand` model serving.
