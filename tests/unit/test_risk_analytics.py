
import unittest

from aegis.risk_analytics import RiskAnalytics


class RiskAnalyticsTests(unittest.TestCase):

    def setUp(self):
        self.analytics = RiskAnalytics()

    def test_calculates_positive_total_return(self):
        result = self.analytics.calculate([100, 110, 120])
        self.assertAlmostEqual(result.total_return, 0.20)

    def test_calculates_maximum_drawdown(self):
        result = self.analytics.calculate([100, 120, 90, 110])
        self.assertAlmostEqual(result.maximum_drawdown, -0.25)

    def test_calculates_zero_drawdown_for_rising_values(self):
        result = self.analytics.calculate([100, 110, 120])
        self.assertAlmostEqual(result.maximum_drawdown, 0.0)

    def test_constant_values_have_zero_volatility(self):
        result = self.analytics.calculate([100, 100, 100])
        self.assertAlmostEqual(result.annualized_volatility, 0.0)
        self.assertEqual(result.sharpe_ratio, 0.0)

    def test_rejects_single_observation(self):
        with self.assertRaises(ValueError):
            self.analytics.calculate([100])

    def test_rejects_non_positive_values(self):
        with self.assertRaises(ValueError):
            self.analytics.calculate([100, 0, 110])

    def test_rejects_non_finite_values(self):
        with self.assertRaises(ValueError):
            self.analytics.calculate([100, float("inf")])

    def test_rejects_invalid_risk_free_rate(self):
        with self.assertRaises(ValueError):
            RiskAnalytics(risk_free_rate=-1.0)

    def test_rejects_boolean_portfolio_values(self):
        with self.assertRaises(ValueError):
            self.analytics.calculate([100, True, 110])

    def test_rejects_none_portfolio_values(self):
        with self.assertRaises(ValueError):
            self.analytics.calculate([100, None, 110])

    def test_rejects_non_numeric_portfolio_values(self):
        with self.assertRaises(ValueError):
            self.analytics.calculate([100, "abc", 110])

    def test_rejects_boolean_risk_free_rate(self):
        with self.assertRaises(ValueError):
            RiskAnalytics(risk_free_rate=True)


if __name__ == "__main__":
    unittest.main()
