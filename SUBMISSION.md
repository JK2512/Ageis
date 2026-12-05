# Problem 5 — Autonomous Portfolio Management System

Candidate Name: [Full Name]
Institution & Roll Identifier: [College Name | Roll Number]
GitHub Repository Link: [URL]
Target Commit Hash: [SHA]

## 1. Problem Definition
Build a simulated portfolio-management system for 50 distinct client accounts over a two-year horizon, enforcing client-specific suitability and compliance restrictions before every transaction.

## 2. Solution Approach with Use Case
A client-profile component creates conservative, moderate, and growth policies. A market-data component generates reproducible synthetic prices. An allocation component proposes target weights. Every proposed transaction is checked by a deterministic compliance engine before the portfolio book can execute it. Approved simulated fills update cash and holdings; rejected proposals do not mutate portfolio state.

## 3. User Interface Design
The initial submission is a command-line simulation with a concise summary. A graphical interface is not required for the core evaluation path.

## 4. System Architecture & Technical Approach
The implementation uses Python and the standard library. `Decimal` is used for financial quantities. Specialist components separate client profiling, market data, allocation, compliance, execution, and simulation. The compliance engine checks client ownership, permitted asset types, allowed/prohibited symbols, asset risk, cash availability, minimum cash reserve, and single-asset concentration. A thread lock protects portfolio mutation and transaction IDs provide idempotency.

## 5. Invariants, Concurrency & Edge Conditions
A trade cannot mutate a portfolio unless compliance approves it. Duplicate transaction IDs cannot execute twice. Client/policy/portfolio ownership must match. Rejected trades leave cash, holdings, and portfolio version unchanged. Unit tests cover prohibited assets, risk limits, concentration, cash reserve, insufficient cash, client mismatch, duplicate execution, and atomic state updates. The simulation test checks 50 clients over 504 trading days with no rejected trades or compliance breaches.

## 6. Empirical Benchmarks & Performance Metrics
On the current Python 3.13.5 environment, the 50-client / 504-trading-day scenario completed in 0.063712 seconds in one local wall-clock measurement. It executed 3,168 simulated trades, rejected 0 proposals, recorded 0 compliance breaches, and moved aggregate simulated assets from $5,000,000.00 to $5,338,896.79 under deterministic synthetic prices. The Aegis test suite passed 14/14 tests. These are local prototype measurements, not target-hardware guarantees; rerun on the evaluator environment. Synthetic returns are not evidence of investment performance. Docker was not available in the development environment, so the Docker build remains unverified.

## 7. Trade-Off Analysis & Scalability Limits
The first version favors deterministic behavior, simple in-memory state, and reproducibility over distributed infrastructure. At 10× scale, likely constraints include sequential per-client rebalancing and in-memory audit history. A future design could partition clients across workers, persist events and portfolio snapshots, and use an append-only audit store. Those changes require load tests before claims are made.

## 8. AI Assistance Audit Log
AI assistance used: OpenAI ChatGPT (GPT-6) for architecture discussion, implementation assistance, and test review; Python 3.13.5 and the standard-library `unittest` runner were used for execution and verification. During development, an initial allocation implementation proposed weights that could exceed client concentration limits and produced rounded values just below the minimum cash reserve. The simulation tests exposed both issues. The allocation logic was changed to leave buffers below hard limits, and the integration test was strengthened to assert zero rejected trades as well as zero executed compliance violations. The final local Aegis suite passed 14/14 tests. The development environment did not have Docker installed, so container execution still requires verification.
