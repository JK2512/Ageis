
import unittest
from decimal import Decimal

from aegis.models import Asset, ClientPolicy, Portfolio, Side, TradeProposal
from aegis.compliance import ComplianceEngine


class ComplianceRegistryTests(unittest.TestCase):

    def setUp(self):
        self.engine = ComplianceEngine()

        self.policy = ClientPolicy(
            client_id="CLIENT_1",
            risk_profile="AGGRESSIVE",
            max_asset_risk=5,
            max_single_asset_pct=Decimal("0.50"),
            min_cash_pct=Decimal("0.10"),
        )

        self.portfolio = Portfolio(
            client_id="CLIENT_1",
            cash=Decimal("10000"),
            holdings={},
        )

        self.prices = {
            "SIM_GROWTH": Decimal("100"),
            "SIM_BOND": Decimal("100"),
        }

    def make_proposal(self, asset):
        return TradeProposal(
            transaction_id="TX_1",
            client_id="CLIENT_1",
            asset=asset,
            side=Side.BUY,
            quantity=Decimal("1"),
            price=Decimal("100"),
        )

    def evaluate(self, proposal, policy=None):
        return self.engine.evaluate(
            proposal,
            policy or self.policy,
            self.portfolio,
            self.prices,
        )

    def test_spoofed_risk_level_is_rejected(self):
        asset = Asset("SIM_GROWTH", "ETF", 1)

        restrictive_policy = ClientPolicy(
            client_id="CLIENT_1",
            risk_profile="CONSERVATIVE",
            max_asset_risk=3,
            max_single_asset_pct=Decimal("0.50"),
            min_cash_pct=Decimal("0.10"),
        )

        result = self.evaluate(
            self.make_proposal(asset), restrictive_policy
        )

        self.assertFalse(result.approved)
        self.assertIn(
            "ASSET_RISK_EXCEEDS_CLIENT_PROFILE",
            result.violations,
        )

    def test_unknown_asset_is_rejected(self):
        asset = Asset("UNKNOWN", "ETF", 1)
        result = self.evaluate(self.make_proposal(asset))

        self.assertFalse(result.approved)
        self.assertIn("UNKNOWN_ASSET", result.violations)

    def test_spoofed_asset_type_is_rejected(self):
        # Registry says SIM_GROWTH is an ETF, not a BOND.
        asset = Asset("SIM_GROWTH", "BOND", 1)

        bond_only_policy = ClientPolicy(
            client_id="CLIENT_1",
            risk_profile="CONSERVATIVE",
            max_asset_risk=5,
            max_single_asset_pct=Decimal("0.50"),
            min_cash_pct=Decimal("0.10"),
            allowed_asset_types=frozenset({"BOND"}),
        )

        result = self.evaluate(
            self.make_proposal(asset), bond_only_policy
        )

        self.assertFalse(result.approved)
        self.assertIn(
            "ASSET_TYPE_NOT_ALLOWED",
            result.violations,
        )


if __name__ == "__main__":
    unittest.main()
