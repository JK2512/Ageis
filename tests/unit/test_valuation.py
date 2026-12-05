
import unittest
from decimal import Decimal

from aegis.models import Portfolio
from aegis.valuation import PortfolioValuator


class PortfolioValuatorTests(unittest.TestCase):

    def setUp(self):
        self.valuator = PortfolioValuator()

        self.portfolio = Portfolio(
            client_id="CLIENT_1",
            cash=Decimal("2000"),
            holdings={
                "SIM_EQUITY": Decimal("10"),
                "SIM_BOND": Decimal("5"),
            },
        )

        self.prices = {
            "SIM_EQUITY": Decimal("100"),
            "SIM_BOND": Decimal("200"),
        }

    def test_calculates_total_portfolio_value(self):
        report = self.valuator.value(self.portfolio, self.prices)

        self.assertEqual(report.total_value, Decimal("4000"))

    def test_calculates_asset_market_values(self):
        report = self.valuator.value(self.portfolio, self.prices)

        self.assertEqual(
            report.asset_values["SIM_EQUITY"], Decimal("1000")
        )
        self.assertEqual(
            report.asset_values["SIM_BOND"], Decimal("1000")
        )

    def test_calculates_allocation_weights(self):
        report = self.valuator.value(self.portfolio, self.prices)

        self.assertEqual(report.cash_weight, Decimal("0.5"))
        self.assertEqual(
            report.asset_weights["SIM_EQUITY"], Decimal("0.25")
        )
        self.assertEqual(
            report.asset_weights["SIM_BOND"], Decimal("0.25")
        )

    def test_missing_price_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Missing price"):
            self.valuator.value(
                self.portfolio,
                {"SIM_EQUITY": Decimal("100")},
            )

    def test_zero_price_is_rejected(self):
        prices = dict(self.prices)
        prices["SIM_EQUITY"] = Decimal("0")

        with self.assertRaisesRegex(ValueError, "positive"):
            self.valuator.value(self.portfolio, prices)

    def test_negative_price_is_rejected(self):
        prices = dict(self.prices)
        prices["SIM_EQUITY"] = Decimal("-10")

        with self.assertRaisesRegex(ValueError, "positive"):
            self.valuator.value(self.portfolio, prices)

    def test_non_finite_price_is_rejected(self):
        prices = dict(self.prices)
        prices["SIM_EQUITY"] = Decimal("NaN")

        with self.assertRaisesRegex(ValueError, "finite"):
            self.valuator.value(self.portfolio, prices)


    def test_rejects_malformed_quantity(self):
        portfolio = Portfolio(
            client_id="CLIENT_1",
            cash=Decimal("1000"),
            holdings={"SIM_EQUITY": Decimal("1")},
        )
        portfolio.holdings["SIM_EQUITY"] = None

        with self.assertRaises(ValueError):
            self.valuator.value(portfolio, self.prices)

    def test_rejects_malformed_price(self):
        prices = dict(self.prices)
        prices["SIM_EQUITY"] = None

        with self.assertRaises(ValueError):
            self.valuator.value(self.portfolio, prices)

    def test_rejects_overflowing_market_value(self):
        portfolio = Portfolio(
            client_id="CLIENT_1",
            cash=Decimal("1"),
            holdings={"SIM_EQUITY": Decimal("1E+999999")},
        )
        prices = {
            "SIM_EQUITY": Decimal("1E+999999"),
        }

        with self.assertRaises(ValueError):
            self.valuator.value(portfolio, prices)

    def test_empty_portfolio_has_zero_value(self):
        empty = Portfolio(
            client_id="CLIENT_2",
            cash=Decimal("0"),
            holdings={},
        )

        report = self.valuator.value(empty, {})

        self.assertEqual(report.total_value, Decimal("0"))
        self.assertEqual(report.cash_weight, Decimal("0"))
        self.assertEqual(report.asset_weights, {})


if __name__ == "__main__":
    unittest.main()
