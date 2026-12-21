import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.model import score_application


class TestCreditScoringAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_health_endpoint(self) -> None:
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

    def test_low_risk_approval(self) -> None:
        payload = {
            "duration_months": 12,
            "credit_amount": 1500,
            "debt_to_income": 0.15,
            "age_years": 40,
            "existing_credits": 1,
            "prior_delinquency": 0,
        }
        resp = self.client.post("/api/v1/score", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["decision"], "APPROVE")
        self.assertEqual(data["risk_band"], "LOW")
        self.assertEqual(len(data["explanations"]), 6)

    def test_high_risk_delinquency(self) -> None:
        payload = {
            "duration_months": 60,
            "credit_amount": 15000,
            "debt_to_income": 0.72,
            "age_years": 22,
            "existing_credits": 3,
            "prior_delinquency": 1,
        }
        resp = self.client.post("/api/v1/score", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["decision"], "REVIEW_OR_DECLINE")
        self.assertEqual(data["risk_band"], "HIGH")
        self.assertGreater(data["probability_of_default"], 0.70)

    def test_log_odds_additivity(self) -> None:
        res = score_application(
            {
                "duration_months": 24,
                "credit_amount": 3500,
                "debt_to_income": 0.30,
                "age_years": 35,
                "existing_credits": 1,
                "prior_delinquency": 0,
            }
        )
        contrib_sum = sum(x["contribution"] for x in res["explanations"])
        self.assertAlmostEqual(
            res["base_log_odds"] + contrib_sum, res["total_log_odds"], places=3
        )

    def test_validation_rejects_invalid_age(self) -> None:
        resp = self.client.post(
            "/api/v1/score",
            json={
                "duration_months": 12,
                "credit_amount": 1500,
                "debt_to_income": 0.2,
                "age_years": 15,
                "existing_credits": 0,
                "prior_delinquency": 0,
            },
        )
        self.assertEqual(resp.status_code, 422)


if __name__ == "__main__":
    unittest.main()
