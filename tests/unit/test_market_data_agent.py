
import unittest
from decimal import Decimal

from aegis.agents import MarketDataAgent


class MarketDataAgentTests(unittest.TestCase):

    def test_all_scenarios_generate_positive_finite_prices(self):
        for scenario in ("BASELINE", "CRASH", "VOLATILITY", "RECOVERY"):
            with self.subTest(scenario=scenario):
                agent = MarketDataAgent(scenario)
                prices = agent.prices_on_day(200)

                self.assertTrue(prices)

                for price in prices.values():
                    self.assertIsInstance(price, Decimal)
                    self.assertTrue(price.is_finite())
                    self.assertGreater(price, Decimal("0"))

    def test_generation_is_deterministic(self):
        first = MarketDataAgent("BASELINE").prices_on_day(100)
        second = MarketDataAgent("BASELINE").prices_on_day(100)

        self.assertEqual(first, second)

    def test_rejects_unknown_scenario(self):
        with self.assertRaises(ValueError):
            MarketDataAgent("UNKNOWN")

    def test_rejects_non_string_scenario(self):
        with self.assertRaises(ValueError):
            MarketDataAgent(None)

    def test_rejects_negative_day(self):
        with self.assertRaises(ValueError):
            MarketDataAgent().prices_on_day(-1)

    def test_rejects_boolean_day(self):
        with self.assertRaises(ValueError):
            MarketDataAgent().prices_on_day(True)

    def test_rejects_fractional_day(self):
        with self.assertRaises(ValueError):
            MarketDataAgent().prices_on_day(10.5)


if __name__ == "__main__":
    unittest.main()
