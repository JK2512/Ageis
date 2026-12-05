
import unittest
from decimal import Decimal

from aegis.models import Asset, ClientPolicy, Portfolio, Side, TradeProposal
from aegis.portfolio import PortfolioBook


D = Decimal


class PortfolioExecutionTests(unittest.TestCase):

    def setUp(self):
        self.asset = Asset("SIM_BOND", "BOND", 1)

        self.policy = ClientPolicy(
            client_id="CLIENT_1",
            risk_profile="CONSERVATIVE",
            max_asset_risk=2,
            max_single_asset_pct=D("0.50"),
            min_cash_pct=D("0.10"),
        )

        self.portfolio = Portfolio(
            client_id="CLIENT_1",
            cash=D("10000"),
            holdings={},
        )

        self.book = PortfolioBook(self.portfolio, self.policy)

        self.prices = {
            "SIM_BOND": D("100"),
        }

    def proposal(
        self,
        transaction_id="TX_1",
        client_id="CLIENT_1",
        quantity="10",
        price="100",
        side=Side.BUY,
    ):
        return TradeProposal(
            transaction_id=transaction_id,
            client_id=client_id,
            asset=self.asset,
            side=side,
            quantity=D(quantity),
            price=D(price),
        )

    def snapshot(self):
        return (
            self.portfolio.cash,
            dict(self.portfolio.holdings),
            self.portfolio.version,
        )

    def test_successful_single_execution(self):
        result = self.book.execute(
            self.proposal(),
            self.prices,
        )

        self.assertTrue(result.executed)
        self.assertEqual(self.portfolio.cash, D("9000"))
        self.assertEqual(self.portfolio.holdings["SIM_BOND"], D("10"))
        self.assertEqual(self.portfolio.version, 1)

    def test_rejected_single_trade_preserves_state(self):
        before = self.snapshot()

        result = self.book.execute(
            self.proposal(quantity="1000"),
            self.prices,
        )

        self.assertFalse(result.executed)
        self.assertEqual(self.snapshot(), before)

    def test_duplicate_transaction_is_rejected(self):
        proposal = self.proposal()

        first = self.book.execute(proposal, self.prices)
        after_first = self.snapshot()

        second = self.book.execute(proposal, self.prices)

        self.assertTrue(first.executed)
        self.assertFalse(second.executed)
        self.assertEqual(second.reason, "DUPLICATE_TRANSACTION")
        self.assertEqual(self.snapshot(), after_first)

    def test_successful_batch_execution(self):
        proposals = (
            self.proposal("TX_1", quantity="10"),
            self.proposal("TX_2", quantity="10"),
        )

        result = self.book.execute_batch(proposals, self.prices)

        self.assertTrue(result.executed)
        self.assertEqual(self.portfolio.cash, D("8000"))
        self.assertEqual(self.portfolio.holdings["SIM_BOND"], D("20"))
        self.assertEqual(self.portfolio.version, 2)

    def test_invalid_batch_preserves_state(self):
        before = self.snapshot()

        proposals = (
            self.proposal("TX_1", quantity="10"),
            self.proposal("TX_2", quantity="1000"),
        )

        result = self.book.execute_batch(proposals, self.prices)

        self.assertFalse(result.executed)
        self.assertEqual(self.snapshot(), before)

    def test_duplicate_transaction_inside_batch_is_rejected(self):
        before = self.snapshot()

        proposals = (
            self.proposal("TX_DUP"),
            self.proposal("TX_DUP"),
        )

        result = self.book.execute_batch(proposals, self.prices)

        self.assertFalse(result.executed)
        self.assertEqual(
            result.reason,
            "DUPLICATE_TRANSACTION_IN_BATCH",
        )
        self.assertEqual(self.snapshot(), before)

    def test_missing_valuation_price_preserves_state(self):
        self.portfolio.holdings["SIM_GROWTH"] = D("5")
        before = self.snapshot()

        result = self.book.execute_batch(
            (self.proposal(),),
            self.prices,
        )

        self.assertFalse(result.executed)
        self.assertEqual(self.snapshot(), before)

    def test_client_ownership_mismatch_is_rejected(self):
        before = self.snapshot()

        result = self.book.execute(
            self.proposal(client_id="CLIENT_2"),
            self.prices,
        )

        self.assertFalse(result.executed)
        self.assertIn(
            "CLIENT_OWNERSHIP_MISMATCH",
            result.compliance.violations,
        )
        self.assertEqual(self.snapshot(), before)

    def test_rejection_does_not_affect_another_client(self):
        other_policy = ClientPolicy(
            client_id="CLIENT_2",
            risk_profile="CONSERVATIVE",
            max_asset_risk=2,
            max_single_asset_pct=D("0.50"),
            min_cash_pct=D("0.10"),
        )

        other_portfolio = Portfolio(
            client_id="CLIENT_2",
            cash=D("5000"),
            holdings={},
        )

        other_book = PortfolioBook(
            other_portfolio,
            other_policy,
        )

        other_before = (
            other_portfolio.cash,
            dict(other_portfolio.holdings),
            other_portfolio.version,
        )

        rejected = self.book.execute(
            self.proposal(quantity="1000"),
            self.prices,
        )

        self.assertFalse(rejected.executed)

        other_after = (
            other_portfolio.cash,
            dict(other_portfolio.holdings),
            other_portfolio.version,
        )

        self.assertEqual(other_after, other_before)


if __name__ == "__main__":
    unittest.main()
