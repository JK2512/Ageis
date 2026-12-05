
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Dict, FrozenSet, Tuple


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"



@dataclass(frozen=True)
class Asset:
    symbol: str
    asset_type: str = "EQUITY"
    risk_level: int = 3
    sector: str = "UNKNOWN"

    def __post_init__(self) -> None:
        for field_name, value in (
            ("symbol", self.symbol),
            ("asset_type", self.asset_type),
            ("sector", self.sector),
        ):
            if (
                not isinstance(value, str)
                or not value
                or value.strip() != value
            ):
                raise ValueError(
                    f"{field_name} must be a non-empty, trimmed string"
                )

        if (
            isinstance(self.risk_level, bool)
            or not isinstance(self.risk_level, int)
            or not 1 <= self.risk_level <= 5
        ):
            raise ValueError(
                "risk_level must be an integer between 1 and 5"
            )




@dataclass(frozen=True)
class ClientPolicy:
    client_id: str
    risk_profile: str
    max_asset_risk: int
    max_single_asset_pct: Decimal = Decimal("0.25")
    min_cash_pct: Decimal = Decimal("0.05")
    allowed_asset_types: FrozenSet[str] = frozenset({"EQUITY", "BOND", "ETF"})
    prohibited_symbols: FrozenSet[str] = frozenset()
    allowed_symbols: FrozenSet[str] = frozenset()
    target_allocations: Tuple[Tuple[str, Decimal], ...] = ()

    def __post_init__(self) -> None:
        if not self.client_id:
            raise ValueError("client_id is required")

        if not 1 <= self.max_asset_risk <= 5:
            raise ValueError("max_asset_risk must be between 1 and 5")

        # Normalize percentage limits.
        try:
            max_asset_pct = Decimal(str(self.max_single_asset_pct))
            cash_pct = Decimal(str(self.min_cash_pct))
        except (ArithmeticError, TypeError, ValueError):
            raise ValueError("policy percentages must be valid decimals")

        # Check finiteness before performing comparisons.
        if not max_asset_pct.is_finite():
            raise ValueError("max_single_asset_pct must be finite")

        if not cash_pct.is_finite():
            raise ValueError("min_cash_pct must be finite")

        if not Decimal("0") <= max_asset_pct <= Decimal("1"):
            raise ValueError("max_single_asset_pct must be between 0 and 1")

        if not Decimal("0") <= cash_pct < Decimal("1"):
            raise ValueError("min_cash_pct must be between 0 and 1")

        object.__setattr__(
            self, "max_single_asset_pct", max_asset_pct
        )
        object.__setattr__(
            self, "min_cash_pct", cash_pct
        )

        if self.allowed_symbols and self.prohibited_symbols.intersection(
            self.allowed_symbols
        ):
            raise ValueError(
                "a symbol cannot be both allowed and prohibited"
            )

        seen_symbols = set()
        normalized_allocations = []

        for symbol, raw_weight in self.target_allocations:
            if not symbol or symbol.strip() != symbol:
                raise ValueError(
                    "allocation symbols must be non-empty and trimmed"
                )

            if symbol in seen_symbols:
                raise ValueError(f"duplicate allocation symbol: {symbol}")

            try:
                weight = Decimal(str(raw_weight))
            except (ArithmeticError, TypeError, ValueError):
                raise ValueError("allocation weights must be valid decimals")

            if not weight.is_finite() or weight <= 0:
                raise ValueError(
                    "allocation weights must be finite and positive"
                )

            seen_symbols.add(symbol)
            normalized_allocations.append((symbol, weight))

        allocation_total = sum(
            (weight for _, weight in normalized_allocations),
            Decimal("0"),
        )

        if allocation_total > Decimal("1"):
            raise ValueError("target allocations cannot exceed 100%")

        object.__setattr__(
            self,
            "target_allocations",
            tuple(normalized_allocations),
        )



@dataclass
class Portfolio:
    client_id: str
    cash: Decimal
    holdings: Dict[str, Decimal] = field(default_factory=dict)
    version: int = 0

    def __post_init__(self) -> None:
        try:
            normalized_cash = Decimal(str(self.cash))

            normalized_holdings = {
                key: Decimal(str(value))
                for key, value in self.holdings.items()
            }
        except (ArithmeticError, TypeError, ValueError):
            raise ValueError("portfolio values must be valid decimals")

        if not normalized_cash.is_finite():
            raise ValueError("cash must be finite")

        if normalized_cash < 0:
            raise ValueError("cash cannot be negative")

        for symbol, quantity in normalized_holdings.items():
            if not quantity.is_finite():
                raise ValueError(
                    f"holding quantity for {symbol} must be finite"
                )

            if quantity < 0:
                raise ValueError(
                    "long-only portfolio quantities cannot be negative"
                )

        self.cash = normalized_cash
        self.holdings = normalized_holdings



@dataclass(frozen=True)
class TradeProposal:
    transaction_id: str
    client_id: str
    asset: Asset
    side: Side
    quantity: Decimal
    price: Decimal

    def __post_init__(self) -> None:
        for field_name, value in (
            ("transaction_id", self.transaction_id),
            ("client_id", self.client_id),
        ):
            if (
                not isinstance(value, str)
                or not value
                or value.strip() != value
            ):
                raise ValueError(
                    f"{field_name} must be a non-empty, trimmed string"
                )

        if not isinstance(self.asset, Asset):
            raise ValueError("asset must be an Asset instance")

        if not isinstance(self.side, Side):
            raise ValueError("side must be a valid Side enum")

        if isinstance(self.quantity, bool) or isinstance(self.price, bool):
            raise ValueError("quantity and price must be valid decimals")

        try:
            quantity = Decimal(str(self.quantity))
            price = Decimal(str(self.price))
        except (ArithmeticError, TypeError, ValueError):
            raise ValueError(
                "quantity and price must be valid decimals"
            ) from None

        if not quantity.is_finite() or quantity <= 0:
            raise ValueError("quantity must be finite and positive")

        if not price.is_finite() or price <= 0:
            raise ValueError("price must be finite and positive")

        object.__setattr__(self, "quantity", quantity)
        object.__setattr__(self, "price", price)

    @property
    def notional(self) -> Decimal:
        return self.quantity * self.price
