
import unittest
from decimal import Decimal

from aegis.models import Portfolio, Side
from aegis.rebalancing import RebalancePlanner


class RebalancePlannerTests(unittest.TestCase):


    def test_sells_asset_removed_from_target_allocation(self):
        proposals = self.planner.plan(
            self.portfolio,
            {"SIM_EQUITY": Decimal("0.30")},
            self.prices,
        )

        bond_sells = [
            proposal for proposal in proposals
            if proposal.asset.symbol == "SIM_BOND"
            and proposal.side == Side.SELL
        ]

        self.assertEqual(len(bond_sells), 1)
        self.assertEqual(
            bond_sells[0].quantity,
            Decimal("50"),
        )


    def setUp(self):
        self.planner = RebalancePlanner()

        self.portfolio = Portfolio(
            client_id="CLIENT_1",
            cash=Decimal("4000"),
            holdings={
                "SIM_EQUITY": Decimal("10"),
                "SIM_BOND": Decimal("50"),
            },
        )

        self.prices = {
            "SIM_EQUITY": Decimal("100"),
            "SIM_BOND": Decimal("100"),
        }

        self.targets = {
            "SIM_EQUITY": Decimal("0.30"),
            "SIM_BOND": Decimal("0.20"),
        }

    def test_generates_buy_and_sell_proposals(self):
        proposals = self.planner.plan(
            self.portfolio, self.targets, self.prices
        )

        self.assertEqual(len(proposals), 2)
        self.assertEqual(proposals[0].side, Side.SELL)
        self.assertEqual(proposals[1].side, Side.BUY)

    def test_sell_quantity_is_correct(self):
        proposals = self.planner.plan(
            self.portfolio, self.targets, self.prices
        )

        sell = proposals[0]
        self.assertEqual(sell.asset.symbol, "SIM_BOND")
        self.assertEqual(sell.quantity, Decimal("30"))

    def test_buy_quantity_is_correct(self):
        proposals = self.planner.plan(
            self.portfolio, self.targets, self.prices
        )

        buy = proposals[1]
        self.assertEqual(buy.asset.symbol, "SIM_EQUITY")
        self.assertEqual(buy.quantity, Decimal("20"))

    def test_sell_proposals_come_before_buys(self):
        proposals = self.planner.plan(
            self.portfolio, self.targets, self.prices
        )

        sides = [proposal.side for proposal in proposals]
        first_buy = sides.index(Side.BUY) if Side.BUY in sides else len(sides)

        self.assertTrue(
            all(side == Side.SELL for side in sides[:first_buy])
        )

    def test_ignores_small_trades(self):
        planner = RebalancePlanner(
            minimum_trade_value=Decimal("100")
        )

        proposals = planner.plan(
            self.portfolio,
            {
                "SIM_EQUITY": Decimal("0.101"),
                "SIM_BOND": Decimal("0.50"),
            },
            self.prices,
        )

        self.assertEqual(proposals, [])

    def test_rejects_weights_above_100_percent(self):
        with self.assertRaisesRegex(ValueError, "100%"):
            self.planner.plan(
                self.portfolio,
                {
                    "SIM_EQUITY": Decimal("0.70"),
                    "SIM_BOND": Decimal("0.40"),
                },
                self.prices,
            )

    def test_rejects_unknown_assets(self):
        with self.assertRaisesRegex(ValueError, "Unknown target asset"):
            self.planner.plan(
                self.portfolio,
                {"UNKNOWN": Decimal("0.20")},
                self.prices,
            )

    def test_rejects_missing_prices(self):
        with self.assertRaisesRegex(ValueError, "Missing price"):
            self.planner.plan(
                self.portfolio,
                {"SIM_GROWTH": Decimal("0.20")},
                self.prices,
            )

    def test_rejects_negative_weights(self):
        with self.assertRaisesRegex(ValueError, "Invalid target weight"):
            self.planner.plan(
                self.portfolio,
                {"SIM_EQUITY": Decimal("-0.10")},
                self.prices,
            )

    def test_generates_deterministic_transaction_ids(self):
        first = self.planner.plan(
            self.portfolio, self.targets, self.prices
        )
        second = self.planner.plan(
            self.portfolio, self.targets, self.prices
        )

        self.assertEqual(
            [p.transaction_id for p in first],
            [p.transaction_id for p in second],
        )



    def test_buy_preserves_minimum_cash_reserve(self):
        proposals = self.planner.plan(
            self.portfolio,
            {
                "SIM_EQUITY": Decimal("0.70"),
                "SIM_BOND": Decimal("0.20"),
            },
            self.prices,
            min_cash_pct=Decimal("0.10"),
        )

        cash_after = self.portfolio.cash

        for proposal in proposals:
            if proposal.side == Side.SELL:
                cash_after += proposal.notional
            else:
                cash_after -= proposal.notional

            self.assertGreaterEqual(
                cash_after,
                Decimal("1000"),
            )

    def test_skips_buy_that_would_breach_cash_reserve(self):
        proposals = self.planner.plan(
            self.portfolio,
            {
                "SIM_EQUITY": Decimal("0.80"),
                "SIM_BOND": Decimal("0.20"),
            },
            self.prices,
            min_cash_pct=Decimal("0.30"),
        )

        buys = [
            proposal for proposal in proposals
            if proposal.side == Side.BUY
        ]

        cash_after = self.portfolio.cash + sum(
            (
                proposal.notional
                if proposal.side == Side.SELL
                else -proposal.notional
            )
            for proposal in proposals
        )

        self.assertEqual(buys, [])
        self.assertGreaterEqual(cash_after, Decimal("3000"))

    def test_rejects_invalid_cash_reserve(self):
        for invalid_reserve in (
            Decimal("-0.01"),
            Decimal("1"),
            Decimal("1.5"),
        ):
            with self.subTest(reserve=invalid_reserve):
                with self.assertRaisesRegex(
                    ValueError,
                    "min_cash_pct",
                ):
                    self.planner.plan(
                        self.portfolio,
                        self.targets,
                        self.prices,
                        min_cash_pct=invalid_reserve,
                    )


    def test_rejects_malformed_target_weight(self):
        with self.assertRaises(ValueError):
            self.planner.plan(
                self.portfolio,
                {"SIM_EQUITY": None},
                self.prices,
            )

    def test_rejects_malformed_cash_reserve(self):
        with self.assertRaises(ValueError):
            self.planner.plan(
                self.portfolio,
                self.targets,
                self.prices,
                min_cash_pct=None,
            )



if __name__ == "__main__":
    unittest.main()
