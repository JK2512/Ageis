
import sys
import unittest
import math
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from aegis.simulation import PortfolioSimulation


class SimulationTests(unittest.TestCase):

    def test_fifty_clients_two_years_complete_without_compliance_breaches(self):
        result = PortfolioSimulation(
            clients=50,
            trading_days=504,
        ).run()

        self.assertEqual(result.clients, 50)
        self.assertEqual(result.trading_days, 504)
        self.assertEqual(result.years, 2)

        self.assertGreater(result.executed_trades, 0)
        self.assertEqual(result.rejected_trades, 0)
        self.assertEqual(result.compliance_breaches, 0)

        self.assertEqual(result.initial_assets, Decimal("5000000"))
        self.assertGreater(result.final_assets, 0)

        self.assertEqual(result.invariant_checks, 1200)
        self.assertEqual(result.invariant_failures, 0)

    def test_analytics_are_connected_to_simulation(self):
        result = PortfolioSimulation(
            clients=50,
            trading_days=504,
        ).run()

        metrics = result.aggregate_metrics

        self.assertIsNotNone(metrics)
        self.assertEqual(metrics.observations, 505)
        self.assertEqual(len(result.client_metrics), 50)

        self.assertTrue(math.isfinite(metrics.total_return))
        self.assertTrue(math.isfinite(metrics.cagr))
        self.assertTrue(math.isfinite(metrics.annualized_volatility))
        self.assertTrue(math.isfinite(metrics.maximum_drawdown))
        self.assertTrue(math.isfinite(metrics.sharpe_ratio))

        self.assertLessEqual(metrics.maximum_drawdown, 0)

        for client_id, client_metric in result.client_metrics:
            self.assertTrue(client_id.startswith("CLIENT-"))
            self.assertEqual(client_metric.observations, 505)

    def test_all_stress_scenarios_preserve_invariants(self):
        scenarios = (
            "BASELINE",
            "CRASH",
            "VOLATILITY",
            "RECOVERY",
        )

        for scenario in scenarios:
            with self.subTest(scenario=scenario):
                result = PortfolioSimulation(
                    clients=5,
                    trading_days=252,
                    scenario=scenario,
                ).run()

                self.assertEqual(result.scenario, scenario)
                self.assertEqual(result.compliance_breaches, 0)
                self.assertEqual(result.invariant_failures, 0)
                self.assertIsNotNone(result.aggregate_metrics)

    def test_small_run_is_deterministic(self):
        a = PortfolioSimulation(
            clients=3,
            trading_days=42,
        ).run()

        b = PortfolioSimulation(
            clients=3,
            trading_days=42,
        ).run()

        self.assertEqual(a, b)

    def test_final_assets_preserve_decimal_precision(self):
        simulation = PortfolioSimulation(
            clients=1,
            trading_days=2,
            initial_cash=Decimal("100000000000000.01"),
        )

        exact_values = []
        original_value = simulation.valuator.value

        def capture_exact_value(*args, **kwargs):
            report = original_value(*args, **kwargs)
            exact_values.append(report.total_value)
            return report

        simulation.valuator.value = capture_exact_value

        result = simulation.run()

        # The final valuation calls are the last one per client.
        final_values = exact_values[-simulation.clients:]

        exact_final_value = sum(
            final_values,
            Decimal("0"),
        ).quantize(Decimal("0.01"))

        self.assertEqual(result.final_assets, exact_final_value)


    def test_rejects_boolean_client_count(self):
        with self.assertRaises(ValueError):
            PortfolioSimulation(clients=True)

    def test_rejects_fractional_client_count(self):
        with self.assertRaises(ValueError):
            PortfolioSimulation(clients=1.5)

    def test_rejects_boolean_trading_days(self):
        with self.assertRaises(ValueError):
            PortfolioSimulation(trading_days=True)

    def test_rejects_fractional_trading_days(self):
        with self.assertRaises(ValueError):
            PortfolioSimulation(trading_days=2.5)

    def test_rejects_non_string_scenario(self):
        with self.assertRaises(ValueError):
            PortfolioSimulation(scenario=None)

    def test_rejects_malformed_initial_cash(self):
        with self.assertRaises(ValueError):
            PortfolioSimulation(initial_cash=None)

    def test_rejects_one_day_simulation(self):
        with self.assertRaisesRegex(ValueError, "at least 2"):
            PortfolioSimulation(
                clients=1,
                trading_days=1,
            )

if __name__ == "__main__":
    unittest.main()
