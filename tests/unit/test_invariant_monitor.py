
import unittest
from decimal import Decimal

from aegis.models import ClientPolicy, Portfolio
from aegis.invariant_monitor import InvariantMonitor


class InvariantMonitorTests(unittest.TestCase):

    def setUp(self):
        self.monitor = InvariantMonitor()

        self.policy = ClientPolicy(
            client_id="CLIENT_1",
            risk_profile="MODERATE",
            max_asset_risk=3,
            max_single_asset_pct=Decimal("0.50"),
            min_cash_pct=Decimal("0.10"),
            allowed_asset_types=frozenset({"BOND", "ETF"}),
        )

        self.prices = {
            "SIM_BOND": Decimal("100"),
            "SIM_EQUITY": Decimal("100"),
            "SIM_GROWTH": Decimal("100"),
        }

        self.valid_portfolio = Portfolio(
            client_id="CLIENT_1",
            cash=Decimal("800"),
            holdings={"SIM_EQUITY": Decimal("2")},
        )

    def test_valid_portfolio_passes(self):
        self.assertEqual(
            self.monitor.verify(
                self.valid_portfolio, self.policy, self.prices
            ),
            (),
        )

    def test_client_mismatch_is_detected(self):
        portfolio = Portfolio("CLIENT_2", Decimal("1000"))

        result = self.monitor.verify(
            portfolio, self.policy, self.prices
        )

        self.assertIn("CLIENT_OWNERSHIP_MISMATCH", result)

    def test_unknown_held_asset_is_detected(self):
        portfolio = Portfolio(
            "CLIENT_1",
            Decimal("900"),
            {"UNKNOWN": Decimal("1")},
        )

        result = self.monitor.verify(
            portfolio, self.policy, {"UNKNOWN": Decimal("100")}
        )

        self.assertIn("UNKNOWN_HELD_ASSET:UNKNOWN", result)

    def test_unsuitable_risk_is_detected(self):
        portfolio = Portfolio(
            "CLIENT_1",
            Decimal("900"),
            {"SIM_GROWTH": Decimal("1")},
        )

        result = self.monitor.verify(
            portfolio, self.policy, self.prices
        )

        self.assertIn("UNSUITABLE_ASSET_RISK:SIM_GROWTH", result)

    def test_prohibited_holding_is_detected(self):
        policy = ClientPolicy(
            client_id="CLIENT_1",
            risk_profile="MODERATE",
            max_asset_risk=3,
            max_single_asset_pct=Decimal("0.50"),
            min_cash_pct=Decimal("0.10"),
            prohibited_symbols=frozenset({"SIM_EQUITY"}),
        )

        result = self.monitor.verify(
            self.valid_portfolio, policy, self.prices
        )

        self.assertIn("PROHIBITED_HOLDING:SIM_EQUITY", result)

    def test_concentration_breach_is_detected(self):
        portfolio = Portfolio(
            "CLIENT_1",
            Decimal("100"),
            {"SIM_EQUITY": Decimal("9")},
        )

        result = self.monitor.verify(
            portfolio, self.policy, self.prices
        )

        self.assertIn("CONCENTRATION_LIMIT:SIM_EQUITY", result)

    def test_cash_reserve_breach_is_detected(self):
        portfolio = Portfolio(
            "CLIENT_1",
            Decimal("50"),
            {"SIM_EQUITY": Decimal("10")},
        )

        result = self.monitor.verify(
            portfolio, self.policy, self.prices
        )

        self.assertIn("MINIMUM_CASH_RESERVE", result)

    def test_missing_price_is_detected(self):
        portfolio = Portfolio(
            "CLIENT_1",
            Decimal("900"),
            {"SIM_EQUITY": Decimal("1")},
        )

        result = self.monitor.verify(
            portfolio, self.policy, {}
        )

        self.assertIn("MISSING_PRICE:SIM_EQUITY", result)

    def test_malformed_cash_is_reported_without_crashing(self):
        portfolio = Portfolio(
            "CLIENT_1",
            Decimal("800"),
            {"SIM_EQUITY": Decimal("2")},
        )
        portfolio.cash = None

        result = self.monitor.verify(
            portfolio, self.policy, self.prices
        )

        self.assertIn("INVALID_CASH", result)

    def test_malformed_holding_is_reported_without_crashing(self):
        portfolio = Portfolio(
            "CLIENT_1",
            Decimal("800"),
            {"SIM_EQUITY": Decimal("2")},
        )
        portfolio.holdings["SIM_EQUITY"] = None

        result = self.monitor.verify(
            portfolio, self.policy, self.prices
        )

        self.assertIn("INVALID_HOLDING:SIM_EQUITY", result)

    def test_malformed_price_is_reported_without_crashing(self):
        portfolio = Portfolio(
            "CLIENT_1",
            Decimal("800"),
            {"SIM_EQUITY": Decimal("2")},
        )
        prices = dict(self.prices)
        prices["SIM_EQUITY"] = None

        result = self.monitor.verify(
            portfolio, self.policy, prices
        )

        self.assertIn("INVALID_PRICE:SIM_EQUITY", result)

    def test_incomplete_valuation_skips_ratio_checks(self):
        portfolio = Portfolio(
            "CLIENT_1",
            Decimal("50"),
            {"SIM_EQUITY": Decimal("10")},
        )

        result = self.monitor.verify(
            portfolio,
            self.policy,
            {},
        )

        self.assertIn("MISSING_PRICE:SIM_EQUITY", result)
        self.assertNotIn("MINIMUM_CASH_RESERVE", result)
        self.assertNotIn("CONCENTRATION_LIMIT:SIM_EQUITY", result)


if __name__ == "__main__":
    unittest.main()
