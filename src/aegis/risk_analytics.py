
"""Quantitative portfolio performance and risk analytics."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import math
import statistics
from typing import Sequence


TRADING_DAYS_PER_YEAR = 252


@dataclass(frozen=True)
class PerformanceMetrics:
    observations: int
    total_return: float
    cagr: float
    annualized_volatility: float
    maximum_drawdown: float
    sharpe_ratio: float


class RiskAnalytics:
    """Calculates performance metrics from a daily portfolio value series."""

    def __init__(self, risk_free_rate: float = 0.0):
        if isinstance(risk_free_rate, bool) or not isinstance(
            risk_free_rate, (int, float, Decimal)
        ):
            raise ValueError("risk_free_rate must be a valid numeric value")

        try:
            normalized_rate = float(risk_free_rate)
        except (ValueError, TypeError, OverflowError):
            raise ValueError(
                "risk_free_rate must be a valid numeric value"
            ) from None

        if not math.isfinite(normalized_rate) or normalized_rate <= -1:
            raise ValueError(
                "risk_free_rate must be finite and greater than -1"
            )

        self.risk_free_rate = normalized_rate

    @staticmethod
    def _validate_values(values: Sequence[float]) -> list[float]:
        if len(values) < 2:
            raise ValueError("At least two portfolio values are required")

        normalized = []

        for value in values:
            if isinstance(value, bool) or not isinstance(
                value, (int, float, Decimal)
            ):
                raise ValueError(
                    "Portfolio values must be valid numeric values"
                )

            try:
                number = float(value)
            except (ValueError, TypeError, OverflowError):
                raise ValueError(
                    "Portfolio values must be valid numeric values"
                ) from None

            if not math.isfinite(number) or number <= 0:
                raise ValueError(
                    "Portfolio values must be finite and positive"
                )

            normalized.append(number)

        return normalized

    def calculate(
        self,
        portfolio_values: Sequence[float],
    ) -> PerformanceMetrics:
        values = self._validate_values(portfolio_values)

        daily_returns = [
            (values[i] / values[i - 1]) - 1.0
            for i in range(1, len(values))
        ]

        total_return = (values[-1] / values[0]) - 1.0

        periods = len(daily_returns)
        cagr = (values[-1] / values[0]) ** (
            TRADING_DAYS_PER_YEAR / periods
        ) - 1.0

        peak = values[0]
        maximum_drawdown = 0.0

        for value in values:
            peak = max(peak, value)
            drawdown = (value / peak) - 1.0
            maximum_drawdown = min(maximum_drawdown, drawdown)

        daily_volatility = statistics.stdev(daily_returns)
        annualized_volatility = (
            daily_volatility * math.sqrt(TRADING_DAYS_PER_YEAR)
        )

        daily_risk_free_rate = (
            (1.0 + self.risk_free_rate)
            ** (1.0 / TRADING_DAYS_PER_YEAR)
        ) - 1.0

        excess_returns = [
            daily_return - daily_risk_free_rate
            for daily_return in daily_returns
        ]

        if daily_volatility == 0:
            sharpe_ratio = 0.0
        else:
            sharpe_ratio = (
                statistics.mean(excess_returns)
                / daily_volatility
            ) * math.sqrt(TRADING_DAYS_PER_YEAR)

        return PerformanceMetrics(
            observations=len(values),
            total_return=total_return,
            cagr=cagr,
            annualized_volatility=annualized_volatility,
            maximum_drawdown=maximum_drawdown,
            sharpe_ratio=sharpe_ratio,
        )
