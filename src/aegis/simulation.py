
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, DecimalException
from pathlib import Path
from typing import Dict, List, Tuple

from .agents import AllocationAgent, ClientProfileAgent, MarketDataAgent
from .compliance import ComplianceEngine
from .historical_data import HistoricalMarketData
from .invariant_monitor import InvariantMonitor
from .models import Portfolio
from .portfolio import PortfolioBook
from .rebalancing import RebalancePlanner
from .risk_analytics import PerformanceMetrics, RiskAnalytics
from .valuation import PortfolioValuator


@dataclass(frozen=True)
class SimulationSummary:
    clients: int
    trading_days: int
    years: int
    executed_trades: int
    rejected_trades: int
    compliance_breaches: int
    initial_assets: Decimal
    final_assets: Decimal
    invariant_checks: int = 0
    invariant_failures: int = 0
    rejection_reasons: Tuple[Tuple[str, int], ...] = ()
    scenario: str = "BASELINE"
    aggregate_metrics: PerformanceMetrics | None = None
    client_metrics: Tuple[Tuple[str, PerformanceMetrics], ...] = ()


class PortfolioSimulation:
    """Deterministic multi-client simulation using synthetic or historical data."""

    ARCHETYPES = ("CONSERVATIVE", "MODERATE", "GROWTH")
    TRADING_DAYS_PER_YEAR = 252
    REBALANCE_INTERVAL = 21
    DEFAULT_TRADING_DAYS = 504

    def __init__(
        self,
        clients: int = 50,
        trading_days: int | None = None,
        initial_cash: Decimal = Decimal("100000"),
        scenario: str = "BASELINE",
        historical_csv: str | Path | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ):
        # Validate client count.
        if isinstance(clients, bool) or not isinstance(clients, int):
            raise ValueError("clients must be a positive integer")

        if clients < 1:
            raise ValueError("clients must be a positive integer")

        # Validate trading-day count when explicitly supplied.
        if trading_days is not None:
            if isinstance(trading_days, bool) or not isinstance(
                trading_days, int
            ):
                raise ValueError("trading_days must be an integer")

            if trading_days < 2:
                raise ValueError(
                    "trading_days must be at least 2 for performance analytics"
                )

        # Validate initial cash.
        if isinstance(initial_cash, bool):
            raise ValueError("initial_cash must be numeric")

        try:
            self.initial_cash = Decimal(str(initial_cash))
        except (
            DecimalException,
            TypeError,
            ValueError,
            OverflowError,
        ):
            raise ValueError("initial_cash must be numeric") from None

        if (
            not self.initial_cash.is_finite()
            or self.initial_cash <= 0
        ):
            raise ValueError(
                "initial_cash must be finite and positive"
            )

        self.clients = clients
        self.historical_data = None

        # Historical market-data mode.
        if historical_csv is not None:
            self.historical_data = HistoricalMarketData(
                csv_path=historical_csv,
                start_date=start_date,
                end_date=end_date,
            )

            available_days = self.historical_data.trading_days

            if available_days < 2:
                raise ValueError(
                    "Historical date range must contain at least "
                    "two trading sessions for performance analytics"
                )

            if trading_days is None:
                self.trading_days = available_days
            else:
                if trading_days > available_days:
                    raise ValueError(
                        f"Requested {trading_days} trading days, "
                        f"but only {available_days} historical sessions "
                        f"are available"
                    )

                self.trading_days = trading_days

            self.market_agent = self.historical_data
            self.scenario = "HISTORICAL"

        # Synthetic market-data mode.
        else:
            self.trading_days = (
                self.DEFAULT_TRADING_DAYS
                if trading_days is None
                else trading_days
            )

            if start_date is not None or end_date is not None:
                raise ValueError(
                    "start_date and end_date require historical_csv"
                )

            if not isinstance(scenario, str):
                raise ValueError("scenario must be a string")

            self.scenario = scenario.strip().upper()
            self.market_agent = MarketDataAgent(self.scenario)

        # Initialize simulation agents and engines.
        self.profile_agent = ClientProfileAgent()
        self.allocation_agent = AllocationAgent()

        self.compliance = ComplianceEngine()
        self.valuator = PortfolioValuator()
        self.planner = RebalancePlanner(self.valuator)
        self.invariant_monitor = InvariantMonitor()

        self.risk_analytics = RiskAnalytics(risk_free_rate=0.0)

        # Client portfolio books.
        self.books: Dict[str, PortfolioBook] = {}

        # Execution counters.
        self.executed = 0
        self.rejected = 0
        self.breaches = 0

        # Invariant monitoring counters.
        self.invariant_checks = 0
        self.invariant_failures = 0

        # Diagnostic information.
        self.rejection_reasons: Dict[str, int] = {}

        self.rejection_examples: List[
            Tuple[str, str, str, str, str]
        ] = []

        self.invariant_examples: List[
            Tuple[str, Tuple[str, ...]]
        ] = []

        # One initial value plus one closing value per trading day.
        self.client_value_history: Dict[str, List[float]] = {}
        self.aggregate_value_history: List[float] = []

    def _reset_run_state(self) -> None:
        """Reset mutable state so repeated runs remain deterministic."""
        self.books.clear()

        self.executed = 0
        self.rejected = 0
        self.breaches = 0

        self.invariant_checks = 0
        self.invariant_failures = 0

        self.rejection_reasons.clear()
        self.rejection_examples.clear()
        self.invariant_examples.clear()

        self.client_value_history.clear()
        self.aggregate_value_history.clear()

    def _setup_clients(self) -> None:
        """Create client policies, portfolios and portfolio books."""
        for i in range(self.clients):
            client_id = f"CLIENT-{i + 1:03d}"
            archetype = self.ARCHETYPES[
                i % len(self.ARCHETYPES)
            ]

            policy = self.profile_agent.policy_for(
                client_id,
                archetype,
            )

            portfolio = Portfolio(
                client_id=client_id,
                cash=self.initial_cash,
            )

            self.books[client_id] = PortfolioBook(
                portfolio,
                policy,
                self.compliance,
            )

            self.client_value_history[client_id] = [
                float(self.initial_cash)
            ]

        self.aggregate_value_history = [
            float(self.initial_cash * self.clients)
        ]

    def _execute_rebalance(
        self,
        client_id: str,
        prices: Dict[str, Decimal],
    ) -> None:
        """Generate, execute and independently verify a client rebalance."""
        book = self.books[client_id]

        targets = self.allocation_agent.target_weights(
            book.policy
        )

        proposals = self.planner.plan(
            book.portfolio,
            targets,
            prices,
            min_cash_pct=book.policy.min_cash_pct,
        )

        if proposals:
            batch_result = book.execute_batch(
                proposals,
                prices,
            )

            if batch_result.executed:
                self.executed += len(proposals)

            else:
                self.rejected += len(proposals)

                for proposal_result in batch_result.results:
                    if proposal_result.compliance:
                        for violation in (
                            proposal_result.compliance.violations
                        ):
                            self.rejection_reasons[violation] = (
                                self.rejection_reasons.get(
                                    violation, 0
                                ) + 1
                            )

        # Verify actual portfolio state after rebalancing.
        self.invariant_checks += 1

        violations = self.invariant_monitor.verify(
            book.portfolio,
            book.policy,
            prices,
        )

        if violations:
            self.invariant_failures += 1
            self.breaches += len(violations)

            if len(self.invariant_examples) < 8:
                self.invariant_examples.append(
                    (client_id, violations)
                )

    def _record_daily_values(
        self,
        prices: Dict[str, Decimal],
    ) -> None:
        """Record daily closing values for every client and the aggregate."""
        aggregate_value = Decimal("0")

        for client_id in sorted(self.books):
            book = self.books[client_id]

            report = self.valuator.value(
                book.portfolio,
                prices,
            )

            value = report.total_value

            self.client_value_history[client_id].append(
                float(value)
            )

            aggregate_value += value

        self.aggregate_value_history.append(
            float(aggregate_value)
        )

    def _calculate_client_metrics(
        self,
    ) -> Tuple[Tuple[str, PerformanceMetrics], ...]:
        """Calculate individual performance metrics for every client."""
        results = []

        for client_id in sorted(self.client_value_history):
            metrics = self.risk_analytics.calculate(
                self.client_value_history[client_id]
            )

            results.append(
                (client_id, metrics)
            )

        return tuple(results)

    def run(self) -> SimulationSummary:
        """Execute the complete portfolio simulation."""
        self._reset_run_state()
        self._setup_clients()

        initial_assets = self.initial_cash * self.clients

        for day in range(self.trading_days):
            prices = self.market_agent.prices_on_day(day)

            # Rebalance on the first session and every 21 sessions.
            if day == 0 or day % self.REBALANCE_INTERVAL == 0:
                for client_id in sorted(self.books):
                    self._execute_rebalance(
                        client_id,
                        prices,
                    )

            # Record daily closing valuations.
            self._record_daily_values(prices)

        # Calculate final aggregate assets.
        final_assets = Decimal(
            str(self.aggregate_value_history[-1])
        ).quantize(Decimal("0.01"))

        # Calculate aggregate performance metrics.
        aggregate_metrics = self.risk_analytics.calculate(
            self.aggregate_value_history
        )

        # Calculate client-level performance metrics.
        client_metrics = self._calculate_client_metrics()

        return SimulationSummary(
            clients=self.clients,
            trading_days=self.trading_days,
            years=(
                self.trading_days // self.TRADING_DAYS_PER_YEAR
            ),
            executed_trades=self.executed,
            rejected_trades=self.rejected,
            compliance_breaches=self.breaches,
            initial_assets=initial_assets,
            final_assets=final_assets,
            invariant_checks=self.invariant_checks,
            invariant_failures=self.invariant_failures,
            rejection_reasons=tuple(
                sorted(self.rejection_reasons.items())
            ),
            scenario=self.scenario,
            aggregate_metrics=aggregate_metrics,
            client_metrics=client_metrics,
        )
