
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from aegis.api import app


class APITests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "healthy")
        self.assertEqual(response.json()["application"], "AEGIS")

    def test_rejects_one_trading_day(self):
        response = self.client.post(
            "/api/simulations/run",
            json={"clients": 1, "trading_days": 1},
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_zero_clients(self):
        response = self.client.post(
            "/api/simulations/run",
            json={"clients": 0, "trading_days": 2},
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_too_many_clients(self):
        response = self.client.post(
            "/api/simulations/run",
            json={"clients": 501, "trading_days": 2},
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_too_many_trading_days(self):
        response = self.client.post(
            "/api/simulations/run",
            json={"clients": 1, "trading_days": 5001},
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_boolean_client_count(self):
        response = self.client.post(
            "/api/simulations/run",
            json={"clients": True, "trading_days": 2},
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_boolean_trading_days(self):
        response = self.client.post(
            "/api/simulations/run",
            json={"clients": 1, "trading_days": True},
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_fractional_client_count(self):
        response = self.client.post(
            "/api/simulations/run",
            json={"clients": 1.5, "trading_days": 2},
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_fractional_trading_days(self):
        response = self.client.post(
            "/api/simulations/run",
            json={"clients": 1, "trading_days": 2.5},
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_invalid_scenario(self):
        response = self.client.post(
            "/api/simulations/run",
            json={
                "clients": 1,
                "trading_days": 2,
                "scenario": "UNKNOWN",
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_zero_initial_cash(self):
        response = self.client.post(
            "/api/simulations/run",
            json={
                "clients": 1,
                "trading_days": 2,
                "initial_cash": "0",
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_negative_initial_cash(self):
        response = self.client.post(
            "/api/simulations/run",
            json={
                "clients": 1,
                "trading_days": 2,
                "initial_cash": "-100",
            },
        )

        self.assertEqual(response.status_code, 422)

    @patch("aegis.api.PortfolioSimulation")
    def test_successful_simulation_response(self, simulation_mock):
        result = SimpleNamespace(
            clients=1,
            trading_days=2,
            years=0,
            scenario="BASELINE",
            executed_trades=2,
            rejected_trades=0,
            compliance_breaches=0,
            initial_assets=100000,
            final_assets=101000,
            invariant_checks=1,
            invariant_failures=0,
            rejection_reasons=(),
            aggregate_metrics=None,
            client_metrics=(),
        )

        simulation_mock.return_value.run.return_value = result

        response = self.client.post(
            "/api/simulations/run",
            json={"clients": 1, "trading_days": 2},
        )

        self.assertEqual(response.status_code, 200)

        body = response.json()

        self.assertEqual(body["status"], "completed")
        self.assertEqual(body["summary"]["clients"], 1)
        self.assertEqual(body["summary"]["trading_days"], 2)
        self.assertEqual(body["summary"]["scenario"], "BASELINE")
        self.assertEqual(body["summary"]["compliance_breaches"], 0)
        self.assertEqual(body["aggregate_metrics"], None)
        self.assertEqual(body["client_metrics"], {})

    @patch("aegis.api.PortfolioSimulation")
    def test_unexpected_simulation_error_returns_safe_500(
        self,
        simulation_mock,
    ):
        simulation_mock.return_value.run.side_effect = RuntimeError(
            "Internal diagnostic information"
        )

        response = self.client.post(
            "/api/simulations/run",
            json={"clients": 1, "trading_days": 2},
        )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json()["detail"],
            "Simulation failed unexpectedly.",
        )
        self.assertNotIn(
            "Internal diagnostic information",
            response.text,
        )


if __name__ == "__main__":
    unittest.main()
