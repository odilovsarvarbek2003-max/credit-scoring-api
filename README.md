> **Updated Flagship Version / Обновлённая единая версия:** This prototype has been upgraded and unified into **[CreditPulse Desktop v2.2.0 — Pro Edition](https://github.com/odilovsarvarbek2003-max/creditpulse-desktop)** — offline Windows `.exe`, **ROC-AUC = 0.8803**, SHAP explainability, DuckDB SQL reconciliation, 10,000-scenario Monte Carlo stress test, Excel export, PDF Memo, and UZ/RU/EN interface.

# Credit Scoring Decision API

Lightweight, interpretable **FastAPI** credit-scoring service with a built-in web UI and exact per-feature log-odds explanations (linear SHAP-style attribution). Built as the productionized extension of my credit-scoring prototype (`ROC-AUC = 0.8040` on German Credit).

## Features
- `POST /api/v1/score` — Pydantic-validated scoring returning `probability_of_default`, `credit_score` (`300–850`), `risk_band`, `decision`, and sorted feature contributions.
- `GET /` — clean zero-build interactive web UI to score applications and inspect risk drivers.
- `GET /health` — service health check.
- `unittest` suite (`tests/test_api.py`) + GitHub Actions CI workflow.

## Run Locally
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000` (UI) or `http://127.0.0.1:8000/docs` (Swagger UI).

## Run Tests
```bash
python3 -m unittest discover -s tests -v
```

## Example Request
```bash
curl -X POST http://127.0.0.1:8000/api/v1/score \
  -H "Content-Type: application/json" \
  -d '{"duration_months":24,"credit_amount":3500,"debt_to_income":0.28,"age_years":32,"existing_credits":1,"prior_delinquency":0}'
```

## Note on Coefficients
The bundled linear weights are transparent baseline coefficients calibrated for interpretable demonstration and decision-support architecture; replace `FEATURE_SPECS` / `INTERCEPT` with fitted artifacts from your training pipeline for production use.
