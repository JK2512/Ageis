
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, DecimalException, InvalidOperation
from typing import Dict

from .models import Portfolio


@dataclass(frozen=True)
class ValuationReport:
    client_id: str
    total_value: Decimal
    cash_value: Decimal
    cash_weight: Decimal
    asset_values: Dict[str, Decimal]
    asset_weights: Dict[str, Decimal]


class PortfolioValuator:
    """Calculates portfolio market value and allocation using Decimal."""

    @staticmethod
    def _decimal(value, label: str) -> Decimal:
        """Convert input to a finite Decimal with controlled errors."""
        if isinstance(value, bool):
            raise ValueError(f"Invalid {label}: Boolean values are not allowed")

        try:
            result = Decimal(str(value))
        except (
            InvalidOperation,
            TypeError,
            ValueError,
            OverflowError,
        ):
            raise ValueError(f"Invalid {label}") from None

        if not result.is_finite():
            raise ValueError(f"{label} must be finite")

        return result

    @staticmethod
    def _calculate(operation, label: str) -> Decimal:
        """Perform Decimal arithmetic and reject invalid results."""
        try:
            result = operation()
        except DecimalException:
            raise ValueError(
                f"Invalid or overflowing {label}"
            ) from None

        if not result.is_finite():
            raise ValueError(
                f"Invalid or non-finite {label}"
            )

        return result

    def value(
        self,
        portfolio: Portfolio,
        prices: Dict[str, Decimal],
    ) -> ValuationReport:

        cash = self._decimal(portfolio.cash, "cash")

        if cash < 0:
            raise ValueError("Cash cannot be negative")

        asset_values: Dict[str, Decimal] = {}
        total = cash

        for symbol, raw_quantity in portfolio.holdings.items():
            quantity = self._decimal(
                raw_quantity,
                f"quantity for {symbol}",
            )

            if quantity < 0:
                raise ValueError(
                    f"Negative holding quantity: {symbol}"
                )

            if symbol not in prices:
                raise ValueError(
                    f"Missing price for held asset: {symbol}"
                )

            price = self._decimal(
                prices[symbol],
                f"price for {symbol}",
            )

            if price <= 0:
                raise ValueError(
                    f"Price must be positive: {symbol}"
                )

            market_value = self._calculate(
                lambda: quantity * price,
                f"market value for {symbol}",
            )

            asset_values[symbol] = market_value

            total = self._calculate(
                lambda: total + market_value,
                "total portfolio value",
            )

        if total < 0:
            raise ValueError("Portfolio value cannot be negative")

        if total == 0:
            cash_weight = Decimal("0")
            asset_weights = {
                symbol: Decimal("0")
                for symbol in asset_values
            }
        else:
            cash_weight = self._calculate(
                lambda: cash / total,
                "cash allocation weight",
            )

            asset_weights = {
                symbol: self._calculate(
                    lambda value=value: value / total,
                    f"allocation weight for {symbol}",
                )
                for symbol, value in asset_values.items()
            }

        return ValuationReport(
            client_id=portfolio.client_id,
            total_value=total,
            cash_value=cash,
            cash_weight=cash_weight,
            asset_values=asset_values,
            asset_weights=asset_weights,
        )
