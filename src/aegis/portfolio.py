
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from threading import RLock
from typing import Dict, List, Set, Sequence

from .compliance import ComplianceEngine, ComplianceResult
from .models import ClientPolicy, Portfolio, Side, TradeProposal


@dataclass(frozen=True)
class ExecutionResult:
    executed: bool
    reason: str
    compliance: ComplianceResult | None = None
    portfolio_version: int | None = None


@dataclass(frozen=True)
class BatchExecutionResult:
    executed: bool
    reason: str
    results: tuple[ExecutionResult, ...]
    portfolio_version: int


@dataclass(frozen=True)
class AuditRecord:
    transaction_id: str
    client_id: str
    outcome: str
    violations: tuple[str, ...]
    portfolio_version: int


class PortfolioBook:
    """Thread-safe portfolio book with atomic, idempotent execution."""

    def __init__(
        self,
        portfolio: Portfolio,
        policy: ClientPolicy,
        engine: ComplianceEngine | None = None,
    ):
        if portfolio.client_id != policy.client_id:
            raise ValueError("portfolio and policy client IDs must match")

        self.portfolio = portfolio
        self.policy = policy
        self.engine = engine or ComplianceEngine()
        self._processed: Set[str] = set()
        self._lock = RLock()
        self.audit_log: List[AuditRecord] = []

    def _apply_to_portfolio(
        self,
        portfolio: Portfolio,
        proposal: TradeProposal,
    ) -> None:
        if proposal.side == Side.BUY:
            portfolio.cash -= proposal.notional
            portfolio.holdings[proposal.asset.symbol] = (
                portfolio.holdings.get(
                    proposal.asset.symbol,
                    Decimal("0"),
                )
                + proposal.quantity
            )

        elif proposal.side == Side.SELL:
            portfolio.cash += proposal.notional
            remaining = (
                portfolio.holdings[proposal.asset.symbol]
                - proposal.quantity
            )

            if remaining == 0:
                del portfolio.holdings[proposal.asset.symbol]
            else:
                portfolio.holdings[proposal.asset.symbol] = remaining

        portfolio.version += 1

    def execute(
        self,
        proposal: TradeProposal,
        prices: Dict[str, Decimal],
    ) -> ExecutionResult:
        with self._lock:
            if proposal.transaction_id in self._processed:
                self.audit_log.append(
                    AuditRecord(
                        proposal.transaction_id,
                        proposal.client_id,
                        "DUPLICATE_REJECTED",
                        (),
                        self.portfolio.version,
                    )
                )
                return ExecutionResult(
                    False,
                    "DUPLICATE_TRANSACTION",
                    portfolio_version=self.portfolio.version,
                )

            result = self.engine.evaluate(
                proposal,
                self.policy,
                self.portfolio,
                prices,
            )

            if not result.approved:
                self.audit_log.append(
                    AuditRecord(
                        proposal.transaction_id,
                        proposal.client_id,
                        "COMPLIANCE_REJECTED",
                        result.violations,
                        self.portfolio.version,
                    )
                )
                return ExecutionResult(
                    False,
                    "COMPLIANCE_REJECTED",
                    result,
                    self.portfolio.version,
                )

            self._apply_to_portfolio(self.portfolio, proposal)
            self._processed.add(proposal.transaction_id)

            self.audit_log.append(
                AuditRecord(
                    proposal.transaction_id,
                    proposal.client_id,
                    "EXECUTED",
                    (),
                    self.portfolio.version,
                )
            )

            return ExecutionResult(
                True,
                "EXECUTED",
                result,
                self.portfolio.version,
            )



    def execute_batch(
        self,
        proposals: Sequence[TradeProposal],
        prices: Dict[str, Decimal],
    ) -> BatchExecutionResult:
        """Validate and atomically commit a sequence of trades."""

        with self._lock:
            proposals = tuple(proposals)

            if not proposals:
                return BatchExecutionResult(
                    True,
                    "EMPTY_BATCH",
                    (),
                    self.portfolio.version,
                )

            transaction_ids = [
                proposal.transaction_id for proposal in proposals
            ]

            if len(transaction_ids) != len(set(transaction_ids)):
                return BatchExecutionResult(
                    False,
                    "DUPLICATE_TRANSACTION_IN_BATCH",
                    (),
                    self.portfolio.version,
                )

            if any(
                transaction_id in self._processed
                for transaction_id in transaction_ids
            ):
                return BatchExecutionResult(
                    False,
                    "DUPLICATE_TRANSACTION",
                    (),
                    self.portfolio.version,
                )

            projected = Portfolio(
                client_id=self.portfolio.client_id,
                cash=self.portfolio.cash,
                holdings=dict(self.portfolio.holdings),
                version=self.portfolio.version,
            )

            results: List[ExecutionResult] = []

            def reject_batch(
                violation: str,
                compliance: ComplianceResult,
            ) -> BatchExecutionResult:
                for item in proposals:
                    self.audit_log.append(
                        AuditRecord(
                            item.transaction_id,
                            item.client_id,
                            "BATCH_REJECTED",
                            (violation,),
                            self.portfolio.version,
                        )
                    )

                results.append(
                    ExecutionResult(
                        False,
                        "COMPLIANCE_REJECTED",
                        compliance,
                        self.portfolio.version,
                    )
                )

                return BatchExecutionResult(
                    False,
                    "BATCH_COMPLIANCE_REJECTED",
                    tuple(results),
                    self.portfolio.version,
                )

            # Check that every existing holding has a valuation price.
            for symbol in projected.holdings:
                if symbol not in prices:
                    compliance = ComplianceResult(
                        False,
                        ("MISSING_VALUATION_PRICE",),
                        Decimal("0"),
                        Decimal("0"),
                    )
                    return reject_batch(
                        "MISSING_VALUATION_PRICE",
                        compliance,
                    )

            # Validate individual trades while allowing temporary
            # cash-reserve shortfalls within the corrective batch.
            for proposal in proposals:
                try:
                    compliance = self.engine.evaluate(
                        proposal,
                        self.policy,
                        projected,
                        prices,
                        enforce_cash_reserve=False,
                    )
                except ValueError:
                    compliance = ComplianceResult(
                        False,
                        ("INVALID_VALUATION_DATA",),
                        Decimal("0"),
                        Decimal("0"),
                    )
                    return reject_batch(
                        "INVALID_VALUATION_DATA",
                        compliance,
                    )

                if not compliance.approved:
                    return reject_batch(
                        compliance.violations[0],
                        compliance,
                    )

                self._apply_to_portfolio(projected, proposal)

                results.append(
                    ExecutionResult(
                        True,
                        "VALIDATED",
                        compliance,
                        projected.version,
                    )
                )

            # Calculate the final projected portfolio value.
            final_value = projected.cash

            for symbol, quantity in projected.holdings.items():
                if symbol not in prices:
                    compliance = ComplianceResult(
                        False,
                        ("MISSING_VALUATION_PRICE",),
                        Decimal("0"),
                        Decimal("0"),
                    )
                    return reject_batch(
                        "MISSING_VALUATION_PRICE",
                        compliance,
                    )

                final_value += quantity * Decimal(str(prices[symbol]))

            if not final_value.is_finite() or final_value <= 0:
                compliance = ComplianceResult(
                    False,
                    ("INVALID_PORTFOLIO_VALUE",),
                    final_value,
                    Decimal("0"),
                )
                return reject_batch(
                    "INVALID_PORTFOLIO_VALUE",
                    compliance,
                )

            # Enforce the reserve against the completed batch.
            final_cash_weight = projected.cash / final_value

            if final_cash_weight < self.policy.min_cash_pct:
                compliance = ComplianceResult(
                    False,
                    ("MINIMUM_CASH_RESERVE",),
                    final_value,
                    Decimal("0"),
                )
                return reject_batch(
                    "MINIMUM_CASH_RESERVE",
                    compliance,
                )

            # Commit only after every validation succeeds.
            self.portfolio.cash = projected.cash
            self.portfolio.holdings = dict(projected.holdings)
            self.portfolio.version = projected.version

            self._processed.update(transaction_ids)

            for proposal in proposals:
                self.audit_log.append(
                    AuditRecord(
                        proposal.transaction_id,
                        proposal.client_id,
                        "BATCH_EXECUTED",
                        (),
                        self.portfolio.version,
                    )
                )

            committed_results = tuple(
                ExecutionResult(
                    True,
                    "EXECUTED",
                    result.compliance,
                    self.portfolio.version,
                )
                for result in results
            )

            return BatchExecutionResult(
                True,
                "BATCH_EXECUTED",
                committed_results,
                self.portfolio.version,
            )
