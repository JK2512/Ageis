
"""Auditable specialist agents for the Aegis simulation."""

from __future__ import annotations

from decimal import Decimal
from typing import Dict
import math

from .models import Asset, ClientPolicy


ASSET_UNIVERSE = {
    "SIM_BOND": Asset("SIM_BOND", "BOND", 1, "FIXED_INCOME"),
    "SIM_SHORT_TREASURY": Asset(
        "SIM_SHORT_TREASURY", "ETF", 1, "SHORT_TERM_GOVERNMENT"
    ),
    "SIM_TREASURY": Asset(
        "SIM_TREASURY", "ETF", 2, "INTERMEDIATE_GOVERNMENT"
    ),
    "SIM_TIPS": Asset(
        "SIM_TIPS", "ETF", 2, "INFLATION_PROTECTED_BONDS"
    ),
    "SIM_CORP_BOND": Asset(
        "SIM_CORP_BOND", "ETF", 2, "INVESTMENT_GRADE_CREDIT"
    ),
    "SIM_LONG_TREASURY": Asset(
        "SIM_LONG_TREASURY", "ETF", 3, "LONG_TERM_GOVERNMENT"
    ),
    "SIM_EQUITY": Asset("SIM_EQUITY", "ETF", 3, "BROAD_EQUITY"),
    "SIM_INTL": Asset("SIM_INTL", "ETF", 3, "INTERNATIONAL_EQUITY"),
    "SIM_EMERGING": Asset(
        "SIM_EMERGING", "ETF", 4, "EMERGING_MARKETS"
    ),
    "SIM_GROWTH": Asset("SIM_GROWTH", "ETF", 4, "GROWTH_EQUITY"),
}


class ClientProfileAgent:
    """Creates deterministic, client-specific investment mandates."""

    ARCHETYPE_LIMITS = {
        "CONSERVATIVE": (2, Decimal("0.15")),
        "MODERATE": (3, Decimal("0.10")),
        "GROWTH": (4, Decimal("0.10")),
    }

    @staticmethod
    def _client_index(client_id: str) -> int:
        digits = "".join(ch for ch in client_id if ch.isdigit())

        if digits:
            return int(digits)

        return sum(ord(ch) for ch in client_id)

    @staticmethod
    def _risk_preference(archetype: str, risk_level: int) -> Decimal:
        if archetype == "CONSERVATIVE":
            return (
                Decimal("1.40")
                if risk_level <= 2
                else Decimal("0.70")
            )

        if archetype == "MODERATE":
            return Decimal("0.85") + (
                Decimal(risk_level) * Decimal("0.08")
            )

        return (
            Decimal("0.70")
            if risk_level <= 2
            else Decimal("1.00")
            + Decimal(risk_level - 2) * Decimal("0.30")
        )

    @classmethod
    def _build_mandate(
        cls,
        index: int,
        archetype: str,
        max_risk: int,
        allowed_asset_types: frozenset,
    ) -> tuple:
        eligible_assets = [
            asset
            for asset in ASSET_UNIVERSE.values()
            if asset.risk_level <= max_risk
            and asset.asset_type in allowed_asset_types
        ]

        if not eligible_assets:
            raise ValueError("No eligible assets for client mandate")

        scores = {}

        for position, asset in enumerate(eligible_assets):
            variation = (
                index * (position + 5) * 11
                + position * 17
                + index * index * (position + 1)
            ) % 67

            base_score = Decimal(25 + variation)
            preference = cls._risk_preference(
                archetype,
                asset.risk_level,
            )

            scores[asset.symbol] = base_score * preference

        total_score = sum(scores.values(), Decimal("0"))

        allocations = []
        allocated = Decimal("0")
        symbols = list(scores)

        for symbol in symbols[:-1]:
            weight = (
                scores[symbol] / total_score
            ).quantize(Decimal("0.000001"))

            allocations.append((symbol, weight))
            allocated += weight

        last_symbol = symbols[-1]
        last_weight = Decimal("1") - allocated

        allocations.append((last_symbol, last_weight))

        return tuple(allocations)

    @classmethod
    def policy_for(
        cls,
        client_id: str,
        archetype: str,
    ) -> ClientPolicy:
        index = cls._client_index(client_id)

        if archetype not in cls.ARCHETYPE_LIMITS:
            raise ValueError(f"Unknown archetype: {archetype}")

        max_risk, archetype_cash = cls.ARCHETYPE_LIMITS[archetype]

        max_asset_pct = (
            Decimal("0.30")
            + Decimal(index % 11) * Decimal("0.01")
        )

        min_cash_pct = (
            archetype_cash
            + Decimal(index % 9) * Decimal("0.005")
        )

        allowed_asset_types = frozenset({"BOND", "ETF"})

        mandate = cls._build_mandate(
            index,
            archetype,
            max_risk,
            allowed_asset_types,
        )

        return ClientPolicy(
            client_id=client_id,
            risk_profile=archetype,
            max_asset_risk=max_risk,
            max_single_asset_pct=max_asset_pct,
            min_cash_pct=min_cash_pct,
            allowed_asset_types=allowed_asset_types,
            target_allocations=mandate,
        )


class AllocationAgent:
    """Produces policy-aware target weights; it cannot execute transactions."""

    TARGETS = {
        "CONSERVATIVE": {
            "SIM_BOND": Decimal("0.50"),
            "SIM_EQUITY": Decimal("0.20"),
            "SIM_INTL": Decimal("0.15"),
        },
        "MODERATE": {
            "SIM_BOND": Decimal("0.25"),
            "SIM_EQUITY": Decimal("0.30"),
            "SIM_INTL": Decimal("0.20"),
            "SIM_GROWTH": Decimal("0.15"),
        },
        "GROWTH": {
            "SIM_BOND": Decimal("0.15"),
            "SIM_EQUITY": Decimal("0.30"),
            "SIM_INTL": Decimal("0.25"),
            "SIM_GROWTH": Decimal("0.20"),
        },
    }

    def target_weights(self, policy: ClientPolicy) -> Dict[str, Decimal]:
        if policy.risk_profile not in self.TARGETS:
            raise ValueError(
                f"unknown risk profile: {policy.risk_profile}"
            )

        if policy.target_allocations:
            proposed = dict(policy.target_allocations)
        else:
            proposed = self.TARGETS[policy.risk_profile]

        unknown_symbols = set(proposed) - set(ASSET_UNIVERSE)

        if unknown_symbols:
            raise ValueError(
                f"unknown assets in client mandate: {sorted(unknown_symbols)}"
            )

        eligible = {
            symbol: weight
            for symbol, weight in proposed.items()
            if ASSET_UNIVERSE[symbol].risk_level <= policy.max_asset_risk
            and ASSET_UNIVERSE[symbol].asset_type
            in policy.allowed_asset_types
            and symbol not in policy.prohibited_symbols
            and (
                not policy.allowed_symbols
                or symbol in policy.allowed_symbols
            )
        }

        if not eligible:
            raise ValueError(
                f"no eligible assets for client {policy.client_id}"
            )

        buffer = Decimal("0.005")
        total_limit = Decimal("1") - policy.min_cash_pct - buffer

        asset_cap = max(
            Decimal("0"),
            policy.max_single_asset_pct - buffer,
        )

        total = sum(eligible.values(), Decimal("0"))

        if total > total_limit:
            scale = total_limit / total
            eligible = {
                symbol: weight * scale
                for symbol, weight in eligible.items()
            }

        capped = {
            symbol: Decimal("0")
            for symbol in eligible
        }

        remaining = dict(eligible)

        budget_left = min(
            total_limit,
            sum(eligible.values(), Decimal("0")),
        )

        while remaining and budget_left > Decimal("0.00000001"):
            raw_total = sum(
                remaining.values(),
                Decimal("0"),
            )

            if raw_total <= 0:
                break

            capped_any = False

            for symbol, raw_weight in list(remaining.items()):
                share = budget_left * raw_weight / raw_total
                capacity = asset_cap - capped[symbol]

                if share >= capacity:
                    capped[symbol] += capacity
                    budget_left -= capacity
                    del remaining[symbol]
                    capped_any = True

            if not capped_any:
                raw_total = sum(
                    remaining.values(),
                    Decimal("0"),
                )

                for symbol, raw_weight in remaining.items():
                    capped[symbol] += (
                        budget_left * raw_weight / raw_total
                    )

                budget_left = Decimal("0")

        return {
            symbol: weight
            for symbol, weight in capped.items()
            if weight > 0
        }


class MarketDataAgent:
    """Deterministic synthetic market data and stress scenarios."""

    BASE = {
        "SIM_BOND": Decimal("100"),
        "SIM_SHORT_TREASURY": Decimal("100"),
        "SIM_TREASURY": Decimal("100"),
        "SIM_TIPS": Decimal("100"),
        "SIM_CORP_BOND": Decimal("100"),
        "SIM_LONG_TREASURY": Decimal("100"),
        "SIM_EQUITY": Decimal("100"),
        "SIM_INTL": Decimal("80"),
        "SIM_EMERGING": Decimal("100"),
        "SIM_GROWTH": Decimal("120"),
    }

    SCENARIOS = {
        "BASELINE",
        "CRASH",
        "VOLATILITY",
        "RECOVERY",
    }

    DRIFT = {
        "SIM_BOND": 0.00008,
        "SIM_SHORT_TREASURY": 0.00006,
        "SIM_TREASURY": 0.00007,
        "SIM_TIPS": 0.00008,
        "SIM_CORP_BOND": 0.00009,
        "SIM_LONG_TREASURY": 0.00006,
        "SIM_EQUITY": 0.00025,
        "SIM_INTL": 0.00020,
        "SIM_EMERGING": 0.00023,
        "SIM_GROWTH": 0.00032,
    }

    AMPLITUDE = {
        "SIM_BOND": 0.003,
        "SIM_SHORT_TREASURY": 0.0015,
        "SIM_TREASURY": 0.0025,
        "SIM_TIPS": 0.004,
        "SIM_CORP_BOND": 0.0045,
        "SIM_LONG_TREASURY": 0.006,
        "SIM_EQUITY": 0.012,
        "SIM_INTL": 0.010,
        "SIM_EMERGING": 0.016,
        "SIM_GROWTH": 0.018,
    }

    CRASH_SHOCKS = {
        "SIM_BOND": 0.95,
        "SIM_SHORT_TREASURY": 0.995,
        "SIM_TREASURY": 0.98,
        "SIM_TIPS": 0.97,
        "SIM_CORP_BOND": 0.90,
        "SIM_LONG_TREASURY": 1.03,
        "SIM_EQUITY": 0.70,
        "SIM_INTL": 0.72,
        "SIM_EMERGING": 0.65,
        "SIM_GROWTH": 0.60,
    }

    def __init__(self, scenario: str = "BASELINE"):
        if not isinstance(scenario, str):
            raise ValueError("scenario must be a string")

        scenario = scenario.strip().upper()

        if scenario not in self.SCENARIOS:
            raise ValueError(f"Unknown market scenario: {scenario}")

        self.scenario = scenario

    def prices_on_day(self, day: int) -> Dict[str, Decimal]:
        if isinstance(day, bool) or not isinstance(day, int):
            raise ValueError("day must be a non-negative integer")

        if day < 0:
            raise ValueError("day must be a non-negative integer")

        result = {}

        for i, (symbol, base) in enumerate(
            self.BASE.items(),
            start=1,
        ):
            drift = self.DRIFT[symbol]
            amplitude = self.AMPLITUDE[symbol]

            if self.scenario == "VOLATILITY":
                amplitude *= 3.0

            growth = math.exp(
                drift * day
                + amplitude * math.sin(day / (7 + i * 2))
                + amplitude * 0.35 * math.sin(day / (19 + i * 3))
            )

            if self.scenario in {"CRASH", "RECOVERY"} and day >= 126:
                shock = self.CRASH_SHOCKS[symbol]

                if self.scenario == "CRASH":
                    growth *= shock

                else:
                    recovery_days = max(0, day - 126)
                    recovery_rate = 0.0008

                    growth *= shock * math.exp(
                        recovery_rate * recovery_days
                    )

            price = base * Decimal(str(growth))
            result[symbol] = price.quantize(
                Decimal("0.000001")
            )

            if not result[symbol].is_finite() or result[symbol] <= 0:
                raise ValueError(
                    f"Invalid generated price for {symbol}"
                )

        return result
