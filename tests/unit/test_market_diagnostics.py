
import unittest
from decimal import Decimal

from aegis.market_diagnostics import MarketDiagnostics


class StaticPriceProvider:
    """Simple deterministic provider for diagnostics tests."""

    def __init__(self, prices_by_day):
        self.prices_by_day = prices_by_day

    def __call__(self, day):
        return self.prices_by_day[day]


class MarketDiagnosticsTests(unittest.TestCase):

    def setUp(self):
        self.provider = StaticPriceProvider([
            {
                "SIM_EQUITY": Decimal("100"),
                "SIM_BOND": Decimal("100"),
            },
            {
                "SIM_EQUITY": Decimal("110"),
                "SIM_BOND": Decimal("105"),
            },
            {
                "SIM_EQUITY": Decimal("121"),
                "SIM_BOND": Decimal("110"),
            },
        ])

    def test_calculates_asset_statistics(self):
        report = MarketDiagnostics.analyze(self.provider, 3)

        stats = report.asset_statistics["SIM_EQUITY"]

        self.assertEqual(stats.observations, 2)
        self.assertAlmostEqual(stats.mean_daily_return, 0.10)
        self.assertAlmostEqual(stats.minimum_return, 0.10)
        self.assertAlmostEqual(stats.maximum_return, 0.10)

    def test_calculates_annualized_volatility(self):
        provider = StaticPriceProvider([
            {"SIM_EQUITY": Decimal("100")},
            {"SIM_EQUITY": Decimal("110")},
            {"SIM_EQUITY": Decimal("99")},
        ])

        report = MarketDiagnostics.analyze(provider, 3)
        stats = report.asset_statistics["SIM_EQUITY"]

        self.assertGreater(stats.daily_volatility, 0)
        self.assertAlmostEqual(
            stats.annualized_volatility,
            stats.daily_volatility * (252 ** 0.5),
        )

    def test_calculates_maximum_drawdown(self):
        provider = StaticPriceProvider([
            {"SIM_EQUITY": Decimal("100")},
            {"SIM_EQUITY": Decimal("120")},
            {"SIM_EQUITY": Decimal("90")},
            {"SIM_EQUITY": Decimal("110")},
        ])

        report = MarketDiagnostics.analyze(provider, 4)

        self.assertAlmostEqual(
            report.asset_statistics["SIM_EQUITY"].maximum_drawdown,
            -0.25,
        )

    def test_calculates_correlations(self):
        provider = StaticPriceProvider([
            {
                "SIM_EQUITY": Decimal("100"),
                "SIM_BOND": Decimal("50"),
            },
            {
                "SIM_EQUITY": Decimal("110"),
                "SIM_BOND": Decimal("55"),
            },
            {
                "SIM_EQUITY": Decimal("99"),
                "SIM_BOND": Decimal("49.5"),
            },
            {
                "SIM_EQUITY": Decimal("108.9"),
                "SIM_BOND": Decimal("54.45"),
            },
        ])

        report = MarketDiagnostics.analyze(provider, 4)

        correlation = report.correlations[
            "SIM_EQUITY"
        ]["SIM_BOND"]

        self.assertIsNotNone(correlation)
        self.assertAlmostEqual(correlation, 1.0)
    def test_returns_none_for_insufficient_autocorrelation_data(self):
        report = MarketDiagnostics.analyze(self.provider, 3)

        self.assertIsNone(
            report.asset_statistics[
                "SIM_EQUITY"
            ].absolute_return_autocorrelation_lag1
        )

    def test_rejects_fewer_than_two_trading_days(self):
        with self.assertRaises(ValueError):
            MarketDiagnostics.analyze(self.provider, 1)

    def test_rejects_fractional_trading_days(self):
        with self.assertRaises(ValueError):
            MarketDiagnostics.analyze(self.provider, 2.5)

    def test_rejects_boolean_trading_days(self):
        with self.assertRaises(ValueError):
            MarketDiagnostics.analyze(self.provider, True)

    def test_rejects_empty_price_data(self):
        provider = StaticPriceProvider([{}])

        with self.assertRaises(ValueError):
            MarketDiagnostics.analyze(provider, 2)

    def test_rejects_non_decimal_prices(self):
        provider = StaticPriceProvider([
            {"SIM_EQUITY": Decimal("100")},
            {"SIM_EQUITY": 110},
        ])

        with self.assertRaises(TypeError):
            MarketDiagnostics.analyze(provider, 2)

    def test_rejects_non_finite_prices(self):
        provider = StaticPriceProvider([
            {"SIM_EQUITY": Decimal("100")},
            {"SIM_EQUITY": Decimal("NaN")},
        ])

        with self.assertRaises(ValueError):
            MarketDiagnostics.analyze(provider, 2)

    def test_rejects_non_positive_prices(self):
        provider = StaticPriceProvider([
            {"SIM_EQUITY": Decimal("100")},
            {"SIM_EQUITY": Decimal("0")},
        ])

        with self.assertRaises(ValueError):
            MarketDiagnostics.analyze(provider, 2)

    def test_rejects_changed_asset_universe(self):
        provider = StaticPriceProvider([
            {"SIM_EQUITY": Decimal("100")},
            {"SIM_BOND": Decimal("110")},
        ])

        with self.assertRaises(ValueError):
            MarketDiagnostics.analyze(provider, 2)

    def test_rejects_overflowing_daily_return(self):
        provider = StaticPriceProvider([
            {"SIM_EQUITY": Decimal("1E-999999")},
            {"SIM_EQUITY": Decimal("1E+999999")},
        ])

        with self.assertRaises(ValueError):
            MarketDiagnostics.analyze(provider, 2)


if __name__ == "__main__":
    unittest.main()
