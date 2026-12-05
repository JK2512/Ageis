
"""Market diagnostics for historical and synthetic price series."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, DecimalException
from math import isfinite, sqrt
from typing import Callable, Dict, List, Optional, Sequence


PriceProvider = Callable[[int], Dict[str, Decimal]]


@dataclass(frozen=True)
class ReturnStatistics:
    observations: int
    mean_daily_return: float
    daily_volatility: float
    annualized_volatility: float
    minimum_return: float
    maximum_return: float
    percentile_01: float
    percentile_99: float
    maximum_drawdown: float
    absolute_return_autocorrelation_lag1: Optional[float]


@dataclass(frozen=True)
class MarketDiagnosticReport:
    trading_days: int
    asset_statistics: Dict[str, ReturnStatistics]
    correlations: Dict[str, Dict[str, Optional[float]]]


class MarketDiagnostics:
    """Calculates comparable statistics from any indexed price provider."""

    TRADING_DAYS_PER_YEAR = 252

    @staticmethod
    def _finite_float(value, label: str) -> float:
        """Convert a result to a finite float."""
        try:
            result = float(value)
        except (TypeError, ValueError, OverflowError):
            raise ValueError(f"Invalid numerical result: {label}") from None

        if not isfinite(result):
            raise ValueError(f"Non-finite numerical result: {label}")

        return result

    @classmethod
    def _daily_returns(
        cls,
        prices: Sequence[Decimal],
    ) -> List[float]:
        """Calculate daily returns with controlled Decimal overflow handling."""
        returns = []

        for index in range(1, len(prices)):
            try:
                daily_return = (
                    prices[index] / prices[index - 1]
                    - Decimal("1")
                )
            except DecimalException:
                raise ValueError(
                    f"Invalid or overflowing daily return at observation {index}"
                ) from None

            returns.append(
                cls._finite_float(
                    daily_return,
                    f"daily return at observation {index}",
                )
            )

        return returns

    @staticmethod
    def _percentile(
        values: Sequence[float],
        percentile: float,
    ) -> float:
        ordered = sorted(values)

        if not ordered:
            raise ValueError("Cannot calculate percentile of empty data")

        position = (len(ordered) - 1) * percentile
        lower = int(position)
        upper = min(lower + 1, len(ordered) - 1)
        fraction = position - lower

        return (
            ordered[lower] * (1 - fraction)
            + ordered[upper] * fraction
        )

    @staticmethod
    def _mean(values: Sequence[float]) -> float:
        return sum(values) / len(values)

    @classmethod
    def _standard_deviation(
        cls,
        values: Sequence[float],
    ) -> float:
        if len(values) < 2:
            return 0.0

        mean = cls._mean(values)
        variance = sum(
            (value - mean) ** 2 for value in values
        )
        variance /= len(values) - 1

        return sqrt(variance)

    @classmethod
    def _correlation(
        cls,
        first: Sequence[float],
        second: Sequence[float],
    ) -> Optional[float]:
        if len(first) != len(second) or len(first) < 2:
            return None

        mean_first = cls._mean(first)
        mean_second = cls._mean(second)

        centered_first = [x - mean_first for x in first]
        centered_second = [x - mean_second for x in second]

        sum_first = sum(x * x for x in centered_first)
        sum_second = sum(x * x for x in centered_second)

        denominator = sqrt(sum_first * sum_second)

        if denominator == 0 or not isfinite(denominator):
            return None

        covariance = sum(
            x * y
            for x, y in zip(centered_first, centered_second)
        )

        result = covariance / denominator

        if not isfinite(result):
            return None

        return result

    @classmethod
    def _autocorrelation_absolute_returns(
        cls,
        returns: Sequence[float],
    ) -> Optional[float]:
        absolute_returns = [abs(value) for value in returns]

        if len(absolute_returns) < 3:
            return None

        return cls._correlation(
            absolute_returns[:-1],
            absolute_returns[1:],
        )

    @classmethod
    def _maximum_drawdown(
        cls,
        prices: Sequence[Decimal],
    ) -> float:
        peak = prices[0]
        maximum_drawdown = 0.0

        for index, price in enumerate(prices):
            peak = max(peak, price)

            try:
                drawdown = price / peak - Decimal("1")
            except DecimalException:
                raise ValueError(
                    f"Invalid drawdown calculation at observation {index}"
                ) from None

            drawdown_float = cls._finite_float(
                drawdown,
                f"drawdown at observation {index}",
            )

            maximum_drawdown = min(
                maximum_drawdown,
                drawdown_float,
            )

        return maximum_drawdown

    @classmethod
    def _asset_statistics(
        cls,
        prices: Sequence[Decimal],
    ) -> ReturnStatistics:
        if len(prices) < 2:
            raise ValueError("At least two prices are required")

        returns = cls._daily_returns(prices)

        mean = cls._finite_float(
            cls._mean(returns),
            "mean daily return",
        )

        volatility = cls._finite_float(
            cls._standard_deviation(returns),
            "daily volatility",
        )

        annualized_volatility = cls._finite_float(
            volatility * sqrt(cls.TRADING_DAYS_PER_YEAR),
            "annualized volatility",
        )

        return ReturnStatistics(
            observations=len(returns),
            mean_daily_return=mean,
            daily_volatility=volatility,
            annualized_volatility=annualized_volatility,
            minimum_return=min(returns),
            maximum_return=max(returns),
            percentile_01=cls._percentile(returns, 0.01),
            percentile_99=cls._percentile(returns, 0.99),
            maximum_drawdown=cls._maximum_drawdown(prices),
            absolute_return_autocorrelation_lag1=(
                cls._autocorrelation_absolute_returns(returns)
            ),
        )

    @classmethod
    def analyze(
        cls,
        price_provider: PriceProvider,
        trading_days: int,
    ) -> MarketDiagnosticReport:
        """
        Analyze a price provider exposing prices_on_day(day).

        trading_days includes the first price observation.
        At least two observations are required.
        """
        if isinstance(trading_days, bool) or not isinstance(
            trading_days, int
        ):
            raise ValueError("trading_days must be an integer")

        if trading_days < 2:
            raise ValueError("At least two trading days are required")

        if not callable(price_provider):
            raise ValueError("price_provider must be callable")

        price_history: Dict[str, List[Decimal]] = {}

        for day in range(trading_days):
            daily_prices = price_provider(day)

            if not isinstance(daily_prices, dict):
                raise ValueError(
                    f"Price provider must return a dictionary on day {day}"
                )

            if not daily_prices:
                raise ValueError(f"No prices returned for day {day}")

            if day == 0:
                symbols = set(daily_prices)

                if any(
                    not isinstance(symbol, str) or not symbol.strip()
                    for symbol in symbols
                ):
                    raise ValueError("Invalid asset symbol")

                price_history = {
                    symbol: [] for symbol in symbols
                }

            elif set(daily_prices) != set(price_history):
                raise ValueError(
                    f"Asset universe changed on day {day}"
                )

            for symbol, price in daily_prices.items():
                if not isinstance(price, Decimal):
                    raise TypeError(
                        f"{symbol} price must be Decimal"
                    )

                if not price.is_finite() or price <= 0:
                    raise ValueError(
                        f"Invalid {symbol} price on day {day}"
                    )

                price_history[symbol].append(price)

        statistics = {
            symbol: cls._asset_statistics(prices)
            for symbol, prices in price_history.items()
        }

        returns_by_asset = {
            symbol: cls._daily_returns(prices)
            for symbol, prices in price_history.items()
        }

        correlations: Dict[
            str,
            Dict[str, Optional[float]]
        ] = {}

        for first_symbol, first_returns in returns_by_asset.items():
            correlations[first_symbol] = {}

            for second_symbol, second_returns in returns_by_asset.items():
                correlations[first_symbol][second_symbol] = (
                    cls._correlation(
                        first_returns,
                        second_returns,
                    )
                )

        return MarketDiagnosticReport(
            trading_days=trading_days,
            asset_statistics=statistics,
            correlations=correlations,
        )
