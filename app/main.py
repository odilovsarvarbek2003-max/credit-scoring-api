"""FastAPI service exposing credit scoring, explanation, and a clean web UI."""

from __future__ import annotations

from typing import List, Literal

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from app.model import DEFAULT_THRESHOLD, score_application

app = FastAPI(
    title="Credit Scoring Decision API",
    description=(
        "Interpretable credit scoring service with per-feature log-odds "
        "explanations (SHAP-style attribution for linear models)."
    ),
    version="1.0.0",
)


class CreditApplication(BaseModel):
    duration_months: float = Field(..., gt=0, le=120, examples=[24])
    credit_amount: float = Field(..., gt=0, le=100000, examples=[3500])
    debt_to_income: float = Field(..., ge=0.0, le=1.5, examples=[0.28])
    age_years: float = Field(..., ge=18, le=100, examples=[32])
    existing_credits: float = Field(..., ge=0, le=20, examples=[1])
    prior_delinquency: int = Field(..., ge=0, le=1, examples=[0])
    threshold: float = Field(DEFAULT_THRESHOLD, gt=0.0, lt=1.0)


class FeatureExplanation(BaseModel):
    feature: str
    label: str
    value: float
    contribution: float
    direction: Literal["increases_risk", "reduces_risk"]


class ScoringResponse(BaseModel):
    probability_of_default: float
    credit_score: int
    risk_band: Literal["LOW", "MEDIUM", "HIGH"]
    decision: Literal["APPROVE", "REVIEW_OR_DECLINE"]
    threshold: float
    base_log_odds: float
    total_log_odds: float
    explanations: List[FeatureExplanation]


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "credit-scoring-api", "version": "1.0.0"}


@app.post("/api/v1/score", response_model=ScoringResponse)
def score(application: CreditApplication) -> ScoringResponse:
    result = score_application(
        payload={
            "duration_months": application.duration_months,
            "credit_amount": application.credit_amount,
            "debt_to_income": application.debt_to_income,
            "age_years": application.age_years,
            "existing_credits": application.existing_credits,
            "prior_delinquency": application.prior_delinquency,
        },
        threshold=application.threshold,
    )
    return ScoringResponse(**result)


UI_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Credit Scoring Decision API</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; max-width: 760px; margin: 32px auto; padding: 0 16px; color: #111827; background: #f9fafb; }
    .card { background: #fff; border: 1px solid #e5e7eb; border-radius: 10px; padding: 20px; margin-bottom: 18px; }
    h1 { font-size: 22px; margin: 0 0 6px; }
    p.sub { margin: 0 0 16px; color: #4b5563; font-size: 14px; }
    .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
    label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 4px; }
    input, select { width: 100%; box-sizing: border-box; padding: 8px 10px; border: 1px solid #d1d5db; border-radius: 6px; font-size: 14px; }
    button { margin-top: 14px; padding: 10px 18px; background: #111827; color: #fff; border: none; border-radius: 6px; font-size: 14px; cursor: pointer; }
    .kpi { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 14px; }
    .kpi-box { background: #f3f4f6; padding: 10px 14px; border-radius: 8px; min-width: 140px; }
    .kpi-val { font-size: 20px; font-weight: 700; }
    .bar-row { display: flex; align-items: center; gap: 10px; margin: 6px 0; font-size: 13px; }
    .bar-lbl { width: 210px; }
    .bar-track { flex: 1; height: 12px; background: #e5e7eb; border-radius: 6px; overflow: hidden; }
    .bar-fill-up { height: 100%; background: #dc2626; }
    .bar-fill-down { height: 100%; background: #16a34a; }
    .hidden { display: none; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Credit Scoring Decision API</h1>
    <p class="sub">Enter borrower parameters to compute PD, score, decision, and per-feature log-odds contributions.</p>
    <form id="form">
      <div class="grid">
        <div><label>Duration (months)</label><input id="duration_months" type="number" value="24" min="1" max="120" required /></div>
        <div><label>Credit amount</label><input id="credit_amount" type="number" value="3500" min="1" max="100000" required /></div>
        <div><label>Debt-to-income (0–1.5)</label><input id="debt_to_income" type="number" step="0.01" value="0.28" min="0" max="1.5" required /></div>
        <div><label>Age (years)</label><input id="age_years" type="number" value="32" min="18" max="100" required /></div>
        <div><label>Existing credits</label><input id="existing_credits" type="number" value="1" min="0" max="20" required /></div>
        <div><label>Prior delinquency</label><select id="prior_delinquency"><option value="0" selected>No (0)</option><option value="1">Yes (1)</option></select></div>
      </div>
      <button type="submit">Score Application</button>
    </form>
  </div>
  <div id="result" class="card hidden">
    <div class="kpi">
      <div class="kpi-box"><div>Decision</div><div id="r-decision" class="kpi-val"></div></div>
      <div class="kpi-box"><div>PD</div><div id="r-pd" class="kpi-val"></div></div>
      <div class="kpi-box"><div>Score (300–850)</div><div id="r-score" class="kpi-val"></div></div>
      <div class="kpi-box"><div>Risk Band</div><div id="r-band" class="kpi-val"></div></div>
    </div>
    <h3>Feature Contributions (log-odds)</h3>
    <div id="r-bars"></div>
  </div>
  <script>
    document.getElementById('form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const payload = {
        duration_months: Number(document.getElementById('duration_months').value),
        credit_amount: Number(document.getElementById('credit_amount').value),
        debt_to_income: Number(document.getElementById('debt_to_income').value),
        age_years: Number(document.getElementById('age_years').value),
        existing_credits: Number(document.getElementById('existing_credits').value),
        prior_delinquency: Number(document.getElementById('prior_delinquency').value),
      };
      const res = await fetch('/api/v1/score', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
      });
      const data = await res.json();
      document.getElementById('result').classList.remove('hidden');
      document.getElementById('r-decision').textContent = data.decision;
      document.getElementById('r-pd').textContent = (data.probability_of_default * 100).toFixed(2) + '%';
      document.getElementById('r-score').textContent = data.credit_score;
      document.getElementById('r-band').textContent = data.risk_band;
      const maxAbs = Math.max(...data.explanations.map(x => Math.abs(x.contribution)), 0.1);
      const bars = data.explanations.map(x => {
        const w = Math.min(100, Math.round((Math.abs(x.contribution) / maxAbs) * 100));
        const cls = x.contribution >= 0 ? 'bar-fill-up' : 'bar-fill-down';
        const sign = x.contribution >= 0 ? '+' : '';
        return `<div class="bar-row"><div class="bar-lbl">${x.label}</div><div class="bar-track"><div class="${cls}" style="width:${w}%"></div></div><div style="width:64px;text-align:right">${sign}${x.contribution.toFixed(3)}</div></div>`;
      }).join('');
      document.getElementById('r-bars').innerHTML = bars;
    });
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse(UI_HTML)
