
import unittest
from decimal import Decimal

from aegis.models import Asset, Side, TradeProposal

from aegis.models import Portfolio, ClientPolicy


D = Decimal


class PortfolioValidationTests(unittest.TestCase):

    def test_nan_cash_is_rejected(self):
        with self.assertRaises(ValueError):
            Portfolio("CLIENT-001", D("NaN"), {})

    def test_infinite_cash_is_rejected(self):
        with self.assertRaises(ValueError):
            Portfolio("CLIENT-001", D("Infinity"), {})

    def test_negative_infinite_cash_is_rejected(self):
        with self.assertRaises(ValueError):
            Portfolio("CLIENT-001", D("-Infinity"), {})

    def test_nan_holding_quantity_is_rejected(self):
        with self.assertRaises(ValueError):
            Portfolio(
                "CLIENT-001", D("10000"), {"SIM_BOND": D("NaN")}
            )

    def test_infinite_holding_quantity_is_rejected(self):
        with self.assertRaises(ValueError):
            Portfolio(
                "CLIENT-001", D("10000"), {"SIM_BOND": D("Infinity")}
            )

    def test_negative_holding_quantity_is_rejected(self):
        with self.assertRaises(ValueError):
            Portfolio(
                "CLIENT-001", D("10000"), {"SIM_BOND": D("-5")}
            )

    def test_valid_portfolio_is_accepted(self):
        portfolio = Portfolio(
            "CLIENT-001",
            D("10000"),
            {"SIM_BOND": D("5")},
        )

        self.assertEqual(portfolio.cash, D("10000"))
        self.assertEqual(portfolio.holdings["SIM_BOND"], D("5"))


class ClientPolicyValidationTests(unittest.TestCase):

    def create_policy(self, **overrides):
        values = {
            "client_id": "CLIENT-001",
            "risk_profile": "MODERATE",
            "max_asset_risk": 3,
            "max_single_asset_pct": D("0.40"),
            "min_cash_pct": D("0.10"),
        }
        values.update(overrides)
        return ClientPolicy(**values)

    def test_nan_max_asset_percentage_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_policy(max_single_asset_pct=D("NaN"))

    def test_infinite_max_asset_percentage_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_policy(max_single_asset_pct=D("Infinity"))

    def test_nan_minimum_cash_percentage_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_policy(min_cash_pct=D("NaN"))

    def test_infinite_minimum_cash_percentage_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_policy(min_cash_pct=D("Infinity"))

    def test_invalid_risk_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_policy(max_asset_risk=6)

    def test_empty_client_id_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_policy(client_id="")

class AssetModelHardeningTests(unittest.TestCase):

    def test_non_string_symbol_is_rejected(self):
        with self.assertRaises(ValueError):
            Asset(123)

    def test_boolean_risk_level_is_rejected(self):
        with self.assertRaises(ValueError):
            Asset("TEST", risk_level=True)

    def test_float_risk_level_is_rejected(self):
        with self.assertRaises(ValueError):
            Asset("TEST", risk_level=2.5)

    def test_empty_asset_type_is_rejected(self):
        with self.assertRaises(ValueError):
            Asset("TEST", asset_type="")

    def test_empty_sector_is_rejected(self):
        with self.assertRaises(ValueError):
            Asset("TEST", sector="")


class TradeProposalHardeningTests(unittest.TestCase):

    def setUp(self):
        self.asset = Asset("TEST")

    def make_proposal(self, **overrides):
        values = {
            "transaction_id": "TX001",
            "client_id": "CLIENT001",
            "asset": self.asset,
            "side": Side.BUY,
            "quantity": Decimal("2"),
            "price": Decimal("10"),
        }
        values.update(overrides)
        return TradeProposal(**values)

    def test_invalid_asset_object_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_proposal(asset="TEST")

    def test_invalid_side_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_proposal(side="BUY")

    def test_empty_transaction_id_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_proposal(transaction_id="")

    def test_whitespace_client_id_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_proposal(client_id="   ")

    def test_invalid_quantity_conversion_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_proposal(quantity="not-a-number")

    def test_invalid_price_conversion_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_proposal(price="not-a-number")

    def test_boolean_quantity_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_proposal(quantity=True)

    def test_boolean_price_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_proposal(price=True)

    def test_valid_notional_is_calculated(self):
        proposal = self.make_proposal(
            quantity=Decimal("2.5"),
            price=Decimal("10"),
        )
        self.assertEqual(proposal.notional, Decimal("25.0"))


if __name__ == "__main__":
    unittest.main()
