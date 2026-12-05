
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from aegis.models import (
    Asset,
    ClientPolicy,
    Portfolio,
    Side,
    TradeProposal,
)
from aegis.compliance import ComplianceEngine
from aegis.portfolio import PortfolioBook
from aegis.asset_registry import (
    AssetMetadata,
    AssetRegistry,
)


def create_test_registry():
    """Create trusted metadata for compliance test assets."""
    registry = AssetRegistry()

    registry.register(
        AssetMetadata("ABC", "EQUITY", 2, "TECH")
    )
    registry.register(
        AssetMetadata("MEME", "EQUITY", 2, "SPECULATIVE")
    )
    registry.register(
        AssetMetadata("RISKY", "EQUITY", 5, "SPECULATIVE")
    )

    return registry


class ComplianceTests(unittest.TestCase):

    def setUp(self):
        self.policy = ClientPolicy(
            client_id="C001",
            risk_profile="MODERATE",
            max_asset_risk=3,
            max_single_asset_pct=D("0.40"),
            min_cash_pct=D("0.10"),
            allowed_asset_types=frozenset(
                {"EQUITY", "BOND", "ETF"}
            ),
            prohibited_symbols=frozenset({"MEME"}),
        )

        self.portfolio = Portfolio(
            "C001",
            D("10000"),
            {}
        )

        self.prices = {"ABC": D("100")}

        self.registry = create_test_registry()
        self.engine = ComplianceEngine(self.registry)

    def proposal(self, **kwargs):
        defaults = dict(
            transaction_id="T1",
            client_id="C001",
            asset=Asset("ABC", risk_level=2),
            side=Side.BUY,
            quantity=D("10"),
            price=D("100"),
        )

        defaults.update(kwargs)
        return TradeProposal(**defaults)

    def test_valid_trade_passes(self):
        result = self.engine.evaluate(
            self.proposal(),
            self.policy,
            self.portfolio,
            self.prices,
        )

        self.assertTrue(result.approved)

    def test_missing_price_for_existing_holding_is_rejected(self):
        portfolio = Portfolio(
            "C001",
            D("900"),
            {"ABC": D("100")},
        )

        proposal = self.proposal(
            quantity=D("1"),
            price=D("1"),
        )

        result = self.engine.evaluate(
            proposal,
            self.policy,
            portfolio,
            {},
        )

        self.assertFalse(result.approved)
        self.assertIn(
            "MISSING_VALUATION_PRICE",
            result.violations,
        )

    def test_prohibited_asset_is_rejected(self):
        p = self.proposal(
            asset=Asset("MEME", risk_level=2)
        )

        result = self.engine.evaluate(
            p,
            self.policy,
            self.portfolio,
            {"MEME": D("100")},
        )

        self.assertIn(
            "PROHIBITED_ASSET",
            result.violations,
        )

    def test_risk_profile_is_enforced(self):
        p = self.proposal(
            asset=Asset("RISKY", risk_level=1)
        )

        result = self.engine.evaluate(
            p,
            self.policy,
            self.portfolio,
            {"RISKY": D("100")},
        )

        self.assertIn(
            "ASSET_RISK_EXCEEDS_CLIENT_PROFILE",
            result.violations,
        )

    def test_concentration_limit_is_enforced(self):
        p = self.proposal(quantity=D("50"))

        result = self.engine.evaluate(
            p,
            self.policy,
            self.portfolio,
            self.prices,
        )

        self.assertIn(
            "SINGLE_ASSET_CONCENTRATION_LIMIT",
            result.violations,
        )

    def test_cash_reserve_is_enforced(self):
        p = self.proposal(quantity=D("91"))

        result = self.engine.evaluate(
            p,
            self.policy,
            self.portfolio,
            self.prices,
        )

        self.assertIn(
            "MINIMUM_CASH_RESERVE",
            result.violations,
        )

    def test_insufficient_cash_is_rejected(self):
        p = self.proposal(quantity=D("101"))

        result = self.engine.evaluate(
            p,
            self.policy,
            self.portfolio,
            self.prices,
        )

        self.assertIn(
            "INSUFFICIENT_CASH",
            result.violations,
        )

    def test_client_ownership_mismatch_is_rejected(self):
        p = self.proposal(client_id="C999")

        result = self.engine.evaluate(
            p,
            self.policy,
            self.portfolio,
            self.prices,
        )

        self.assertIn(
            "CLIENT_OWNERSHIP_MISMATCH",
            result.violations,
        )


    def test_zero_market_price_is_rejected(self):
        result = self.engine.evaluate(
            self.proposal(),
            self.policy,
            self.portfolio,
            {"ABC": D("0")},
        )

        self.assertFalse(result.approved)
        self.assertIn("INVALID_MARKET_PRICE", result.violations)

    def test_negative_market_price_is_rejected(self):
        result = self.engine.evaluate(
            self.proposal(),
            self.policy,
            self.portfolio,
            {"ABC": D("-100")},
        )

        self.assertFalse(result.approved)
        self.assertIn("INVALID_MARKET_PRICE", result.violations)

    def test_nan_market_price_is_rejected(self):
        result = self.engine.evaluate(
            self.proposal(),
            self.policy,
            self.portfolio,
            {"ABC": D("NaN")},
        )

        self.assertFalse(result.approved)
        self.assertIn("INVALID_MARKET_PRICE", result.violations)

    def test_infinite_market_price_is_rejected(self):
        result = self.engine.evaluate(
            self.proposal(),
            self.policy,
            self.portfolio,
            {"ABC": D("Infinity")},
        )

        self.assertFalse(result.approved)
        self.assertIn("INVALID_MARKET_PRICE", result.violations)



class PortfolioBookTests(unittest.TestCase):

    def setUp(self):
        self.policy = ClientPolicy(
            "C001",
            "MODERATE",
            3,
            D("0.40"),
            D("0.10"),
        )

        self.portfolio = Portfolio(
            "C001",
            D("10000"),
            {},
        )

        self.registry = create_test_registry()
        self.engine = ComplianceEngine(self.registry)

        self.book = PortfolioBook(
            self.portfolio,
            self.policy,
            self.engine,
        )

        self.asset = Asset("ABC", risk_level=2)

    def test_approved_trade_updates_portfolio_atomically(self):
        p = TradeProposal(
            "T1",
            "C001",
            self.asset,
            Side.BUY,
            D("10"),
            D("100"),
        )

        result = self.book.execute(
            p,
            {"ABC": D("100")},
        )

        self.assertTrue(result.executed)
        self.assertEqual(self.portfolio.cash, D("9000"))
        self.assertEqual(
            self.portfolio.holdings["ABC"],
            D("10"),
        )
        self.assertEqual(self.portfolio.version, 1)

    def test_duplicate_transaction_cannot_execute_twice(self):
        p = TradeProposal(
            "T1",
            "C001",
            self.asset,
            Side.BUY,
            D("10"),
            D("100"),
        )

        first = self.book.execute(
            p,
            {"ABC": D("100")},
        )

        self.assertTrue(first.executed)

        second = self.book.execute(
            p,
            {"ABC": D("100")},
        )

        self.assertFalse(second.executed)
        self.assertEqual(
            second.reason,
            "DUPLICATE_TRANSACTION",
        )
        self.assertEqual(self.portfolio.cash, D("9000"))

    def test_concurrent_duplicate_submission_executes_once(self):
        p = TradeProposal(
            "T-CONCURRENT",
            "C001",
            self.asset,
            Side.BUY,
            D("10"),
            D("100"),
        )

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(
                pool.map(
                    lambda _: self.book.execute(
                        p,
                        {"ABC": D("100")},
                    ),
                    range(8),
                )
            )

        self.assertEqual(
            sum(1 for result in results if result.executed),
            1,
        )

        self.assertEqual(self.portfolio.cash, D("9000"))
        self.assertEqual(self.portfolio.version, 1)

    def test_audit_log_records_execution_and_rejection(self):
        good = TradeProposal(
            "T-GOOD",
            "C001",
            self.asset,
            Side.BUY,
            D("10"),
            D("100"),
        )

        self.book.execute(
            good,
            {"ABC": D("100")},
        )

        bad = TradeProposal(
            "T-BAD",
            "C001",
            Asset("RISKY", risk_level=1),
            Side.BUY,
            D("1"),
            D("100"),
        )

        self.book.execute(
            bad,
            {
                "ABC": D("100"),
                "RISKY": D("100"),
            },
        )

        self.assertEqual(
            [r.outcome for r in self.book.audit_log],
            ["EXECUTED", "COMPLIANCE_REJECTED"],
        )

    def test_rejected_trade_does_not_mutate_state(self):
        p = TradeProposal(
            "T1",
            "C001",
            Asset("RISKY", risk_level=1),
            Side.BUY,
            D("10"),
            D("100"),
        )

        before = (
            self.portfolio.cash,
            dict(self.portfolio.holdings),
            self.portfolio.version,
        )

        result = self.book.execute(
            p,
            {"RISKY": D("100")},
        )

        self.assertFalse(result.executed)

        self.assertEqual(
            before,
            (
                self.portfolio.cash,
                self.portfolio.holdings,
                self.portfolio.version,
            ),
        )


    def test_batch_executes_multiple_trades_atomically(self):
        self.portfolio.holdings = {"ABC": D("10")}
        self.portfolio.cash = D("9000")

        sell = TradeProposal(
            "BATCH-SELL",
            "C001",
            self.asset,
            Side.SELL,
            D("5"),
            D("100"),
        )

        buy = TradeProposal(
            "BATCH-BUY",
            "C001",
            self.asset,
            Side.BUY,
            D("5"),
            D("100"),
        )

        result = self.book.execute_batch(
            [sell, buy],
            {"ABC": D("100")},
        )

        self.assertTrue(result.executed)
        self.assertEqual(self.portfolio.cash, D("9000"))
        self.assertEqual(self.portfolio.holdings["ABC"], D("10"))
        self.assertEqual(self.portfolio.version, 2)

    def test_rejected_batch_does_not_mutate_portfolio(self):
        good = TradeProposal(
            "BATCH-GOOD",
            "C001",
            self.asset,
            Side.BUY,
            D("10"),
            D("100"),
        )

        bad = TradeProposal(
            "BATCH-BAD",
            "C001",
            Asset("RISKY", risk_level=1),
            Side.BUY,
            D("1"),
            D("100"),
        )

        before = (
            self.portfolio.cash,
            dict(self.portfolio.holdings),
            self.portfolio.version,
        )

        result = self.book.execute_batch(
            [good, bad],
            {
                "ABC": D("100"),
                "RISKY": D("100"),
            },
        )

        self.assertFalse(result.executed)
        self.assertEqual(
            before,
            (
                self.portfolio.cash,
                self.portfolio.holdings,
                self.portfolio.version,
            ),
        )

    def test_batch_rejects_duplicate_ids_inside_batch(self):
        first = TradeProposal(
            "SAME-ID",
            "C001",
            self.asset,
            Side.BUY,
            D("1"),
            D("100"),
        )

        second = TradeProposal(
            "SAME-ID",
            "C001",
            self.asset,
            Side.BUY,
            D("1"),
            D("100"),
        )

        result = self.book.execute_batch(
            [first, second],
            {"ABC": D("100")},
        )

        self.assertFalse(result.executed)
        self.assertEqual(
            result.reason,
            "DUPLICATE_TRANSACTION_IN_BATCH",
        )
        self.assertEqual(self.portfolio.cash, D("10000"))
        self.assertEqual(self.portfolio.version, 0)

    def test_successful_batch_cannot_execute_twice(self):
        proposal = TradeProposal(
            "BATCH-ONCE",
            "C001",
            self.asset,
            Side.BUY,
            D("10"),
            D("100"),
        )

        first = self.book.execute_batch(
            [proposal],
            {"ABC": D("100")},
        )

        second = self.book.execute_batch(
            [proposal],
            {"ABC": D("100")},
        )

        self.assertTrue(first.executed)
        self.assertFalse(second.executed)
        self.assertEqual(
            second.reason,
            "DUPLICATE_TRANSACTION",
        )
        self.assertEqual(self.portfolio.cash, D("9000"))
        self.assertEqual(self.portfolio.version, 1)

    def test_concurrent_duplicate_batches_execute_once(self):
        proposal = TradeProposal(
            "BATCH-CONCURRENT",
            "C001",
            self.asset,
            Side.BUY,
            D("10"),
            D("100"),
        )

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(
                pool.map(
                    lambda _: self.book.execute_batch(
                        [proposal],
                        {"ABC": D("100")},
                    ),
                    range(8),
                )
            )

        self.assertEqual(
            sum(1 for result in results if result.executed),
            1,
        )
        self.assertEqual(self.portfolio.cash, D("9000"))
        self.assertEqual(self.portfolio.version, 1)

    def test_batch_allows_temporary_reserve_shortfall(self):
        policy = ClientPolicy(
            "C001",
            "MODERATE",
            3,
            D("0.95"),
            D("0.10"),
        )

        portfolio = Portfolio(
            "C001",
            D("500"),
            {"ABC": D("100")},
        )

        book = PortfolioBook(
            portfolio,
            policy,
            self.engine,
        )

        first_sell = TradeProposal(
            "RESERVE-SELL-1",
            "C001",
            self.asset,
            Side.SELL,
            D("3"),
            D("100"),
        )

        second_sell = TradeProposal(
            "RESERVE-SELL-2",
            "C001",
            self.asset,
            Side.SELL,
            D("3"),
            D("100"),
        )

        result = book.execute_batch(
            [first_sell, second_sell],
            {"ABC": D("100")},
        )

        self.assertTrue(result.executed)
        self.assertEqual(portfolio.cash, D("1100"))
        self.assertEqual(portfolio.holdings["ABC"], D("94"))
        self.assertEqual(portfolio.version, 2)

        final_value = (
            portfolio.cash
            + portfolio.holdings["ABC"] * D("100")
        )

        self.assertGreaterEqual(
            portfolio.cash / final_value,
            policy.min_cash_pct,
        )

    def test_batch_rejects_insufficient_final_cash_reserve(self):
        policy = ClientPolicy(
            "C001",
            "MODERATE",
            3,
            D("0.95"),
            D("0.10"),
        )

        portfolio = Portfolio(
            "C001",
            D("500"),
            {"ABC": D("100")},
        )

        book = PortfolioBook(
            portfolio,
            policy,
            self.engine,
        )

        first_sell = TradeProposal(
            "INSUFFICIENT-SELL-1",
            "C001",
            self.asset,
            Side.SELL,
            D("2"),
            D("100"),
        )

        second_sell = TradeProposal(
            "INSUFFICIENT-SELL-2",
            "C001",
            self.asset,
            Side.SELL,
            D("2"),
            D("100"),
        )

        before = (
            portfolio.cash,
            dict(portfolio.holdings),
            portfolio.version,
        )

        result = book.execute_batch(
            [first_sell, second_sell],
            {"ABC": D("100")},
        )

        self.assertFalse(result.executed)
        self.assertEqual(
            result.reason,
            "BATCH_COMPLIANCE_REJECTED",
        )

        self.assertEqual(
            before,
            (
                portfolio.cash,
                portfolio.holdings,
                portfolio.version,
            ),
        )

        self.assertIn(
            "MINIMUM_CASH_RESERVE",
            result.results[-1].compliance.violations,
        )



if __name__ == "__main__":
    unittest.main()
