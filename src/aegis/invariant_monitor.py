
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Dict, List

from .asset_registry import AssetRegistry, create_default_registry
from .models import ClientPolicy, Portfolio


class InvariantMonitor:
    """Independently verifies the actual state of a client portfolio."""

    def __init__(self, registry: AssetRegistry | None = None):
        self.registry = registry or create_default_registry()

    @staticmethod
    def _to_decimal(value, field_name: str) -> Decimal:
        """Safely convert numeric input into Decimal."""
        if isinstance(value, bool):
            raise ValueError(f"{field_name} must be numeric")

        try:
            return Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError, OverflowError):
            raise ValueError(f"{field_name} must be numeric") from None

    def verify(
        self,
        portfolio: Portfolio,
        policy: ClientPolicy,
        prices: Dict[str, Decimal],
    ) -> tuple[str, ...]:

        violations: List[str] = []

        if portfolio.client_id != policy.client_id:
            violations.append("CLIENT_OWNERSHIP_MISMATCH")

        # Validate cash before attempting portfolio valuation.
        try:
            cash = self._to_decimal(portfolio.cash, "cash")
        except ValueError:
            violations.append("INVALID_CASH")
            return tuple(dict.fromkeys(violations))

        if not cash.is_finite():
            violations.append("NON_FINITE_CASH")
            return tuple(dict.fromkeys(violations))

        if cash < 0:
            violations.append("NEGATIVE_CASH")

        total_value = cash
        asset_values: Dict[str, Decimal] = {}

        # Any incomplete holding valuation prevents ratio checks.
        valuation_complete = True

        for symbol, raw_quantity in portfolio.holdings.items():

            try:
                quantity = self._to_decimal(
                    raw_quantity,
                    f"holding quantity for {symbol}",
                )
            except ValueError:
                violations.append(f"INVALID_HOLDING:{symbol}")
                valuation_complete = False
                continue

            if not quantity.is_finite():
                violations.append(f"NON_FINITE_HOLDING:{symbol}")
                valuation_complete = False
                continue

            if quantity < 0:
                violations.append(f"NEGATIVE_HOLDING:{symbol}")
                valuation_complete = False
                continue

            try:
                metadata = self.registry.resolve(symbol)
            except ValueError:
                violations.append(f"UNKNOWN_HELD_ASSET:{symbol}")
                valuation_complete = False
                continue

            if symbol in policy.prohibited_symbols:
                violations.append(f"PROHIBITED_HOLDING:{symbol}")

            if (
                policy.allowed_symbols
                and symbol not in policy.allowed_symbols
            ):
                violations.append(f"ASSET_NOT_ALLOWLISTED:{symbol}")

            if metadata.asset_type not in policy.allowed_asset_types:
                violations.append(f"UNSUITABLE_ASSET_TYPE:{symbol}")

            if metadata.risk_level > policy.max_asset_risk:
                violations.append(f"UNSUITABLE_ASSET_RISK:{symbol}")

            if symbol not in prices:
                violations.append(f"MISSING_PRICE:{symbol}")
                valuation_complete = False
                continue

            try:
                price = self._to_decimal(
                    prices[symbol],
                    f"price for {symbol}",
                )
            except ValueError:
                violations.append(f"INVALID_PRICE:{symbol}")
                valuation_complete = False
                continue

            if not price.is_finite() or price <= 0:
                violations.append(f"INVALID_PRICE:{symbol}")
                valuation_complete = False
                continue

            market_value = quantity * price

            if not market_value.is_finite():
                violations.append(f"INVALID_MARKET_VALUE:{symbol}")
                valuation_complete = False
                continue

            asset_values[symbol] = market_value
            total_value += market_value

        # Never calculate ratios from incomplete portfolio valuations.
        if not valuation_complete:
            return tuple(dict.fromkeys(violations))

        if not total_value.is_finite() or total_value <= 0:
            violations.append("INVALID_PORTFOLIO_VALUE")
            return tuple(dict.fromkeys(violations))

        # Check individual asset concentration.
        for symbol, market_value in asset_values.items():
            weight = market_value / total_value

            if weight > policy.max_single_asset_pct:
                violations.append(f"CONCENTRATION_LIMIT:{symbol}")

        # Check minimum cash reserve.
        cash_weight = cash / total_value

        if cash_weight < policy.min_cash_pct:
            violations.append("MINIMUM_CASH_RESERVE")

        # Remove duplicate violations while preserving order.
        return tuple(dict.fromkeys(violations))
