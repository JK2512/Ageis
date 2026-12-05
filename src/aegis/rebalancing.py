
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_DOWN
from typing import Dict, List

from .agents import ASSET_UNIVERSE
from .models import Portfolio, Side, TradeProposal
from .valuation import PortfolioValuator


class RebalancePlanner:
    """Converts target portfolio weights into ordered trade proposals."""

    QUANTITY_PRECISION = Decimal("0.000001")

    @staticmethod
    def _to_decimal(value, field_name: str) -> Decimal:
        """Convert a value to Decimal with consistent input validation."""
        if isinstance(value, bool):
            raise ValueError(f"{field_name} must be a valid number")

        try:
            return Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError, OverflowError):
            raise ValueError(
                f"{field_name} must be a valid number"
            ) from None

    def __init__(
        self,
        valuator: PortfolioValuator | None = None,
        minimum_trade_value: Decimal = Decimal("10"),
    ):
        self.valuator = valuator or PortfolioValuator()

        self.minimum_trade_value = self._to_decimal(
            minimum_trade_value,
            "minimum_trade_value",
        )

        if (
            not self.minimum_trade_value.is_finite()
            or self.minimum_trade_value < 0
        ):
            raise ValueError(
                "minimum_trade_value must be finite and non-negative"
            )

    def plan(
        self,
        portfolio: Portfolio,
        target_weights: Dict[str, Decimal],
        prices: Dict[str, Decimal],
        min_cash_pct: Decimal = Decimal("0"),
    ) -> List[TradeProposal]:
        """Generate sells first, then buys that preserve the cash reserve."""

        min_cash_pct = self._to_decimal(
            min_cash_pct,
            "min_cash_pct",
        )

        if (
            not min_cash_pct.is_finite()
            or min_cash_pct < 0
            or min_cash_pct >= 1
        ):
            raise ValueError("min_cash_pct must be between 0 and 1")

        normalized = {
            symbol: self._to_decimal(
                weight,
                f"target weight for {symbol}",
            )
            for symbol, weight in target_weights.items()
        }

        for symbol, weight in normalized.items():
            if symbol not in ASSET_UNIVERSE:
                raise ValueError(f"Unknown target asset: {symbol}")

            if not weight.is_finite() or weight < 0:
                raise ValueError(f"Invalid target weight: {symbol}")

            if symbol not in prices:
                raise ValueError(
                    f"Missing price for target asset: {symbol}"
                )

        for symbol in portfolio.holdings:
            if symbol not in ASSET_UNIVERSE:
                raise ValueError(
                    f"Unknown held asset cannot be rebalanced: {symbol}"
                )

        total_weight = sum(normalized.values(), Decimal("0"))

        if total_weight > Decimal("1"):
            raise ValueError("Target weights cannot exceed 100%")

        report = self.valuator.value(portfolio, prices)

        if report.total_value <= 0:
            raise ValueError("Cannot rebalance a zero-value portfolio")

        reserve_required = report.total_value * min_cash_pct
        available_cash = portfolio.cash

        symbols = sorted(set(normalized) | set(portfolio.holdings))

        sells: List[TradeProposal] = []
        buys: List[TradeProposal] = []

        for symbol in symbols:
            price = Decimal(str(prices.get(symbol, "NaN")))

            if not price.is_finite() or price <= 0:
                raise ValueError(f"Invalid or missing price: {symbol}")

            target_weight = normalized.get(
                symbol,
                Decimal("0"),
            )

            target_value = report.total_value * target_weight

            current_value = report.asset_values.get(
                symbol,
                Decimal("0"),
            )

            difference = target_value - current_value

            if abs(difference) < self.minimum_trade_value:
                continue

            quantity = (
                abs(difference) / price
            ).quantize(
                self.QUANTITY_PRECISION,
                rounding=ROUND_DOWN,
            )

            if quantity <= 0:
                continue

            side = Side.BUY if difference > 0 else Side.SELL

            proposal = TradeProposal(
                transaction_id=(
                    f"REBAL-{portfolio.client_id}-"
                    f"V{portfolio.version}-{symbol}-{side.value}"
                ),
                client_id=portfolio.client_id,
                asset=ASSET_UNIVERSE[symbol],
                side=side,
                quantity=quantity,
                price=price,
            )

            if side == Side.SELL:
                sells.append(proposal)
                available_cash += proposal.notional
            else:
                buys.append(proposal)

        # Only allow buys that preserve the required cash reserve.
        approved_buys: List[TradeProposal] = []

        for proposal in buys:
            if available_cash - proposal.notional >= reserve_required:
                approved_buys.append(proposal)
                available_cash -= proposal.notional

        # Sells are always returned before approved buys.
        return sells + approved_buys
