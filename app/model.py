"""Transparent credit-scoring engine with exact linear log-odds contributions."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class FeatureSpec:
    mean: float
    std: float
    weight: float  # positive weight increases default risk (PD)
    label: str


# Baseline interpretable logistic-regression coefficients calibrated on
# typical retail/SME credit risk factors (higher log-odds => higher default risk).
FEATURE_SPECS: Dict[str, FeatureSpec] = {
    "duration_months": FeatureSpec(mean=21.0, std=12.0, weight=0.45, label="Loan duration (months)"),
    "credit_amount": FeatureSpec(mean=3270.0, std=2800.0, weight=0.38, label="Credit amount"),
    "debt_to_income": FeatureSpec(mean=0.32, std=0.14, weight=0.62, label="Debt-to-income ratio"),
    "age_years": FeatureSpec(mean=35.5, std=11.3, weight=-0.22, label="Applicant age (years)"),
    "existing_credits": FeatureSpec(mean=1.4, std=0.6, weight=0.25, label="Existing credits count"),
    "prior_delinquency": FeatureSpec(mean=0.18, std=0.38, weight=0.85, label="Prior delinquency (0/1)"),
}

INTERCEPT = -1.25  # baseline log-odds (~22.3% PD at mean feature values)
DEFAULT_THRESHOLD = 0.35


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def score_application(payload: Dict[str, float], threshold: float = DEFAULT_THRESHOLD) -> Dict:
    """Compute probability of default (PD), decision, risk band, and feature contributions."""
    if not (0.0 < threshold < 1.0):
        raise ValueError("threshold must be strictly between 0 and 1")

    logit = INTERCEPT
    contributions: List[Dict] = []

    for key, spec in FEATURE_SPECS.items():
        if key not in payload:
            raise KeyError(f"Missing required feature: {key}")
        raw_value = float(payload[key])
        z_score = (raw_value - spec.mean) / spec.std
        contrib = spec.weight * z_score
        logit += contrib
        contributions.append(
            {
                "feature": key,
                "label": spec.label,
                "value": round(raw_value, 4),
                "contribution": round(contrib, 4),
                "direction": "increases_risk" if contrib > 0 else "reduces_risk",
            }
        )

    pd = _sigmoid(logit)
    credit_score = int(round(max(300, min(850, 850 - pd * 550))))

    if pd < 0.20:
        risk_band = "LOW"
    elif pd < threshold:
        risk_band = "MEDIUM"
    else:
        risk_band = "HIGH"

    decision = "APPROVE" if pd < threshold else "REVIEW_OR_DECLINE"
    contributions.sort(key=lambda item: abs(item["contribution"]), reverse=True)

    return {
        "probability_of_default": round(pd, 4),
        "credit_score": credit_score,
        "risk_band": risk_band,
        "decision": decision,
        "threshold": threshold,
        "base_log_odds": INTERCEPT,
        "total_log_odds": round(logit, 4),
        "explanations": contributions,
    }
