# AEGIS — Autonomous Portfolio Management System

**An educational, multi-agent portfolio management and simulation platform.**

AEGIS is a deterministic portfolio-management simulation designed to manage multiple independent client portfolios under individual investment policies and risk constraints.

The system simulates market activity, evaluates portfolio decisions, applies pre-trade compliance checks, executes approved trades, monitors portfolio invariants, and generates performance and risk analytics.

It is designed to demonstrate reliable multi-client portfolio management, modular software architecture, policy enforcement, and automated validation.

> **Important:** AEGIS is an educational simulation, not an investment product. It does not connect to brokers, execute real trades, or provide investment recommendations. Historical and synthetic backtest results do not represent guaranteed or executable returns.

---

## 1. Key Capabilities

- **Multi-client management:** Supports independent client portfolios with individual policies and risk profiles.
- **Agent-based architecture:** Separates market data, portfolio decisions, compliance, execution, and monitoring responsibilities.
- **Pre-trade compliance:** Evaluates proposed transactions against client-specific restrictions before execution.
- **Portfolio management:** Tracks assets, allocations, cash positions, and portfolio values.
- **Automated rebalancing:** Adjusts portfolio allocations according to configured portfolio policies.
- **Risk analytics:** Calculates portfolio-level performance and risk measurements.
- **Invariant monitoring:** Checks critical portfolio and execution conditions during simulations.
- **Auditability:** Maintains execution and compliance information for inspection.
- **API support:** Provides an interface for interacting with the simulation.
- **Historical and synthetic simulation:** Supports synthetic scenarios and historical market-data workflows.

## 2. System Architecture

AEGIS uses a modular Python architecture.

```text
                    AEGIS SYSTEM
                         |
             +-----------+-----------+
             |                       |
        Market Data              Client Profiles
             |                       |
             +-----------+-----------+
                         |
                  Agent Layer
                         |
              Portfolio Decision Engine
                         |
                 Rebalancing Engine
                         |
                Compliance Engine
                         |
                 Trade Execution
                         |
                Portfolio Book
                         |
             Invariant Monitoring
                         |
              Risk & Performance
                    Analytics
                         |
                 Results / API
```

### Core modules

| Module | Responsibility |
|---|---|
| `agents.py` | Agent-level decision and coordination logic |
| `asset_registry.py` | Asset registry and asset-related validation |
| `models.py` | Core data models and validation structures |
| `portfolio.py` | Portfolio accounting and trade execution |
| `compliance.py` | Client policy and pre-trade compliance evaluation |
| `rebalancing.py` | Portfolio rebalancing logic |
| `valuation.py` | Portfolio and asset valuation |
| `risk_analytics.py` | Portfolio risk and performance calculations |
| `historical_data.py` | Historical market-data loading and handling |
| `market_diagnostics.py` | Market-data diagnostics |
| `invariant_monitor.py` | Portfolio invariant monitoring |
| `simulation.py` | Simulation orchestration |
| `api.py` | API endpoints and request validation |
| `__main__.py` | Command-line application entry point |

## 3. Technology Stack

- **Language:** Python
- **Python version:** 3.10+
- **Backend:** Python application architecture
- **API:** FastAPI / Pydantic
- **Testing:** Python `unittest`
- **Packaging:** setuptools and `pyproject.toml`
- **Containerization:** Docker
- **Frontend:** React, TypeScript and Vite

The backend and frontend are maintained separately. The frontend source is included in the repository, but its development is not required to run the core simulation.

## 4. Project Structure

```text
Ageis/
│
├── src/
│   └── aegis/
│       ├── __init__.py
│       ├── __main__.py
│       ├── agents.py
│       ├── api.py
│       ├── asset_registry.py
│       ├── compliance.py
│       ├── historical_data.py
│       ├── invariant_monitor.py
│       ├── market_diagnostics.py
│       ├── models.py
│       ├── portfolio.py
│       ├── rebalancing.py
│       ├── risk_analytics.py
│       ├── simulation.py
│       └── valuation.py
│
├── tests/
│   ├── unit/
│   └── integration/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── package-lock.json
│
├── data/
│   └── historical/
│       └── market_history.csv  (local optional dataset)
│
├── Dockerfile
├── Makefile
├── pyproject.toml
├── README.md
├── SUBMISSION.md
└── .gitignore
```

The historical CSV is intentionally not distributed in this repository because its redistribution permissions have not been verified.

## 5. Installation

### Requirements

- Python 3.10 or newer
- Git
- Docker (optional, for container execution)

### Clone the repository

```bash
git clone https://github.com/JK2512/Ageis.git
cd Ageis
```

### Create a virtual environment

**Windows PowerShell:**

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install the project

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

The package metadata specifies Python 3.10 or newer. The development environment used for validation is Python 3.10.11.

## 6. Running AEGIS

From the repository root, run:

```bash
python -m aegis
```

Alternatively, on Windows or Linux with `make` installed:

```bash
make run
```

The default simulation uses synthetic market data.

The baseline evaluation configuration is:

| Parameter | Value |
|---|---:|
| Client accounts | 50 |
| Trading days | 504 |
| Simulation horizon | Approximately 2 years |
| Initial assets | $5,000,000 |

The simulation reports execution statistics, rejected transactions, compliance results, and portfolio-level outcomes.

## 7. Running Tests

AEGIS uses Python's built-in `unittest` framework.

Install the test dependencies (including the optional HTTP client used by API tests):

```bash
python -m pip install -e ".[test]"

Run the complete test suite:

```bash
python -m unittest discover -s tests -v
```

Or:

```bash
make test
```

The validated test suite contains **198 automated tests**, covering:

- Asset registry and asset validation
- Client profiles and policy validation
- Compliance rules
- Portfolio execution
- Rebalancing
- Historical data handling
- Market diagnostics
- Risk analytics
- Valuation
- Invariant monitoring
- API validation
- End-to-end simulation behaviour

**Latest recorded regression result:** 198 tests passed.

## 8. Historical Market Data

AEGIS includes a historical market-data loading workflow.

The historical dataset used during development contains:

- 5,694 usable market sessions
- 10 selected market instruments
- Historical observations from January 2004 through August 2026

The dataset was maintained locally at:

```text
data/historical/market_history.csv
```

It is not included in the public Git repository because redistribution rights have not been verified.

To reproduce historical simulations, obtain a dataset for which you have appropriate usage and redistribution permissions and provide it at the expected local path.

The historical data loader performs data validation before the data is used.

Historical results depend on the supplied dataset and its characteristics. The recorded historical tests should not be interpreted as proof of future performance.

## 9. Testing and Performance Validation

AEGIS was tested beyond its baseline configuration.

### Historical simulations

The following historical periods were evaluated:

- Full available historical period: January 2004 – August 2026
- Financial crisis period: 2007–2009
- COVID-era period: 2019–2021

### Synthetic scenarios

The following synthetic market scenarios were evaluated:

- Baseline
- Crash
- Volatility
- Recovery

### Operational stress tests

The system was also evaluated with:

| Test | Clients | Trading days |
|---|---:|---:|
| Baseline | 50 | 504 |
| Maximum client workload | 500 | 504 |
| Extended simulation | 50 | 5,000 |
| Combined stress workload | 500 | 5,000 |

The combined 500-client, 5,000-day simulation completed in approximately 198 seconds in the recorded development environment.

These are development-environment measurements, not guaranteed execution times on other hardware.

### Recorded invariant results

The completed stress runs reported zero compliance breaches and zero invariant failures.

These results describe the tested configurations and do not establish correctness for every possible input or market condition.

## 10. Docker

A Dockerfile is provided for containerized execution.

Build the image:

```bash
docker build -t aegis .
```

Run the container:

```bash
docker run --rm aegis
```

The container build and execution should be verified against the final committed version before submission.

## 11. Design Principles

AEGIS follows several important engineering principles:

1. **Separation of responsibilities:** Portfolio decisions, compliance, execution, valuation, and monitoring are handled by separate modules.
2. **Policy enforcement:** Client restrictions are evaluated before proposed transactions are executed.
3. **Deterministic simulation:** Repeatable inputs and configurations support reproducible testing.
4. **Validation:** Input and model validation help prevent invalid states from entering the simulation.
5. **Invariant monitoring:** Critical conditions are checked throughout simulation execution.
6. **Testability:** Unit and integration tests validate individual components and their interactions.

## 12. Limitations and Future Improvements

AEGIS is a simulation platform and has limitations.

- It does not execute real-world transactions.
- Transaction costs, slippage, liquidity constraints, and market impact are not fully modelled.
- Historical results depend on the quality and availability of the input dataset.
- Historical adjusted prices are not necessarily executable market prices.
- Backtests can be affected by survivorship bias and look-ahead bias.
- The synthetic market generator is a simplified representation of market behaviour.
- Large simulations require additional optimization for lower execution times.
- Production deployment would require stronger operational controls, security, monitoring, and broker integration.

Potential future improvements include more realistic market modelling, transaction-cost simulation, improved scalability, additional asset classes, and expanded risk controls.

## 13. Disclaimer

AEGIS is developed for educational, engineering, and evaluation purposes.

All portfolio results are simulated. Historical performance does not guarantee future results. Nothing in this project constitutes financial, investment, or trading advice.

---

## Repository

**GitHub:** https://github.com/JK2512/Ageis

**Project:** AEGIS — Autonomous Portfolio Management System

**Purpose:** Multi-client autonomous portfolio simulation and compliance evaluation.
