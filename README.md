# Aegis — Autonomous Portfolio Management Simulator

Aegis is an educational, deterministic portfolio-management simulation for 50 independent client accounts over a 504-trading-day (approximately two-year) synthetic horizon. It demonstrates client-specific policies, portfolio allocation, pre-trade compliance, idempotent execution, audit records, and repeatable tests.

**This is a simulation, not an investment product.** It uses synthetic prices and simulated orders only. It does not connect to a broker, use live market data, or provide investment recommendations.

## Architecture

```text
Synthetic Market Data Agent ─┐
Client Profile Agent ─────────┼─> Portfolio Orchestrator
Allocation Agent ─────────────┘          |
                                         v
                               Proposed Simulated Trade
                                         |
                                         v
                              Deterministic Compliance Engine
                                  /              \
                              Reject            Approve
                                |                  |
                         Audit Record      Atomic Simulated Fill
                                                   |
                                                   v
                                         Portfolio + Audit State
```

- **ClientProfileAgent:** creates separate conservative, moderate, and growth policies.
- **MarketDataAgent:** produces reproducible synthetic asset prices for each trading day.
- **AllocationAgent:** creates policy-aware target weights and preserves concentration and cash buffers.
- **ComplianceEngine:** checks client ownership, allowlists/denylists, asset type, risk level, cash, and concentration before execution.
- **PortfolioBook:** applies approved trades under a lock, rejects duplicate transaction IDs, and records audit events.
- **PortfolioSimulation:** runs the 50-client, 504-trading-day scenario with monthly rebalancing.

## Run

One-command Docker execution:

```bash
docker build -t aegis . && docker run --rm aegis
```

Local execution (Python 3.11+; standard library only):

```bash
make run
```

Run tests:

```bash
make test
```

## Reproducibility and scope

- No third-party Python dependencies are required.
- All market prices are synthetic and deterministically generated.
- Default scenario: 50 clients, 504 trading days, $100,000 starting simulated cash per client.
- The simulator rebalances every 21 trading days.
- All transaction decisions pass through deterministic compliance checks.
- No live broker execution or external network access is performed.

## Reused source

The `vendor/day-trader-skill/` directory contains an unmodified copy of the supplied MIT-licensed Day Trader Skill repository. Its original `LICENSE` and attribution are retained. The current Aegis simulation uses newly written portfolio and compliance code; vendor modules are retained for inspection and potential future adaptation, not silently treated as portfolio-management functionality.

## Current limitations

This first milestone is a deterministic synthetic simulation, not a production wealth-management platform. It does not yet model taxes, fees, corporate actions, liquidity constraints, client cash flows, bond duration, benchmark-relative performance, or a persistent database. The simulated allocation rules are engineering fixtures, not recommendations. Further work should add those features only when supported by clear requirements and validated tests.
