
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List

from .models import ClientPolicy, Portfolio, Side, TradeProposal
from .asset_registry import AssetRegistry, create_default_registry


@dataclass(frozen=True)
class ComplianceResult:
    approved: bool
    violations: tuple[str, ...]
    projected_portfolio_value: Decimal
    projected_asset_weight: Decimal


class ComplianceEngine:
    """
    Deterministic pre-trade compliance engine.

    Asset metadata is always resolved through the trusted registry.
    AI agents cannot override compliance decisions.
    """

    def __init__(self, registry: AssetRegistry | None = None):
        self.registry = registry or create_default_registry()

    @staticmethod
    def _value(
        portfolio: Portfolio,
        prices: Dict[str, Decimal],
    ) -> Decimal:
        total = portfolio.cash

        for symbol, quantity in portfolio.holdings.items():
            if symbol not in prices:
                raise ValueError(
                    f"Missing valuation price for held asset: {symbol}"
                )

            total += quantity * Decimal(str(prices[symbol]))

        return total


    def evaluate(
        self,
        proposal: TradeProposal,
        policy: ClientPolicy,
        portfolio: Portfolio,
        prices: Dict[str, Decimal],
        enforce_cash_reserve: bool = True,
    ) -> ComplianceResult:

        violations: List[str] = []

        if (
            proposal.client_id != policy.client_id
            or proposal.client_id != portfolio.client_id
        ):
            violations.append("CLIENT_OWNERSHIP_MISMATCH")

        asset_symbol = proposal.asset.symbol

        try:
            trusted_asset = self.registry.resolve(asset_symbol)
        except ValueError:
            trusted_asset = None
            violations.append("UNKNOWN_ASSET")

        if trusted_asset is not None:
            if asset_symbol in policy.prohibited_symbols:
                violations.append("PROHIBITED_ASSET")

            if (
                policy.allowed_symbols
                and asset_symbol not in policy.allowed_symbols
            ):
                violations.append("ASSET_NOT_ON_ALLOWLIST")

            if trusted_asset.asset_type not in policy.allowed_asset_types:
                violations.append("ASSET_TYPE_NOT_ALLOWED")

            if trusted_asset.risk_level > policy.max_asset_risk:
                violations.append("ASSET_RISK_EXCEEDS_CLIENT_PROFILE")

        # Validate every supplied market price before valuation.
        current_prices = {}

        for symbol, price in prices.items():
            try:
                decimal_price = Decimal(str(price))
            except (ArithmeticError, TypeError, ValueError):
                violations.append("INVALID_MARKET_PRICE")
                continue

            if not decimal_price.is_finite() or decimal_price <= 0:
                violations.append("INVALID_MARKET_PRICE")
                continue

            current_prices[symbol] = decimal_price

        if "INVALID_MARKET_PRICE" in violations:
            return ComplianceResult(
                approved=False,
                violations=tuple(dict.fromkeys(violations)),
                projected_portfolio_value=Decimal("0"),
                projected_asset_weight=Decimal("0"),
            )



        try:
            current_value = self._value(portfolio, current_prices)
        except ValueError:
            return ComplianceResult(
                approved=False,
                violations=tuple(
                    dict.fromkeys(
                        violations + ["MISSING_VALUATION_PRICE"]
                    )
                ),
                projected_portfolio_value=Decimal("0"),
                projected_asset_weight=Decimal("0"),
            )

        if current_value <= 0:
            violations.append("INVALID_PORTFOLIO_VALUE")
            current_value = Decimal("0")

        current_qty = portfolio.holdings.get(
            asset_symbol,
            Decimal("0"),
        )

        projected_cash = portfolio.cash
        projected_qty = current_qty

        if proposal.side == Side.BUY:
            projected_cash -= proposal.notional
            projected_qty += proposal.quantity

            if projected_cash < 0:
                violations.append("INSUFFICIENT_CASH")

        elif proposal.side == Side.SELL:
            projected_qty -= proposal.quantity
            projected_cash += proposal.notional

            if projected_qty < 0:
                violations.append("INSUFFICIENT_HOLDINGS")

        else:
            violations.append("UNSUPPORTED_SIDE")

        projected_asset_value = (
            max(Decimal("0"), projected_qty) * proposal.price
        )

        projected_value = current_value

        weight = (
            projected_asset_value / projected_value
            if projected_value > 0
            else Decimal("1")
        )

        if weight > policy.max_single_asset_pct:
            violations.append("SINGLE_ASSET_CONCENTRATION_LIMIT")

        if enforce_cash_reserve:
            cash_weight = (
                projected_cash / projected_value
                if projected_value > 0
                else Decimal("-1")
            )

            if cash_weight < policy.min_cash_pct:
                violations.append("MINIMUM_CASH_RESERVE")

        return ComplianceResult(
            approved=not violations,
            violations=tuple(dict.fromkeys(violations)),
            projected_portfolio_value=projected_value,
            projected_asset_weight=weight,
        )
