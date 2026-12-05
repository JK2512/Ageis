# AEGIS — Autonomous Portfolio Management System

**A deterministic, multi-agent portfolio management and compliance simulation platform.**

AEGIS is an educational portfolio-management system that simulates the management of multiple independent client accounts under individual investment policies, asset restrictions, and risk constraints.

It combines portfolio decision-making, automated rebalancing, pre-trade compliance validation, trade execution, portfolio accounting, invariant monitoring, and risk analytics in one modular Python application.

The project is designed to demonstrate how an autonomous portfolio-management workflow can be engineered, tested, and evaluated across normal, historical, synthetic, and stress workloads.

> **Disclaimer:** AEGIS is a simulation and engineering project. It does not connect to brokers, execute real transactions, or provide investment advice. Simulated and historical results are not guarantees of future or executable investment performance.

---

## 1. Project Highlights

- **Multi-client portfolio management:** Simulates independent client accounts with different investment policies and risk profiles.
- **Agent-based workflow:** Separates market data, portfolio decisions, compliance, execution, and monitoring responsibilities.
- **Pre-trade compliance:** Validates proposed transactions against client-specific policies before execution.
- **Automated rebalancing:** Adjusts portfolio allocations according to configured portfolio policies.
- **Portfolio accounting:** Tracks assets, cash positions, allocations, and portfolio values.
- **Risk analytics:** Calculates portfolio performance and risk measurements.
- **Invariant monitoring:** Checks important portfolio and execution conditions during simulations.
- **Historical and synthetic testing:** Supports synthetic market scenarios and historical market-data workflows.
- **API support:** Provides a FastAPI interface with validated request models.
- **Automated testing:** Includes unit and integration tests for core components and system behaviour.
- **Container support:** Provides a Docker-based execution environment.

## 2. Architecture

AEGIS follows a modular architecture in which portfolio decisions and transaction execution are separated from compliance validation and monitoring.

```text
                    AEGIS
                      |
          +-----------+-----------+
          |                       |
      Market Data            Client Profiles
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
| `asset_registry.py` | Asset registry and asset validation |
| `models.py` | Core data models and validation structures |
| `portfolio.py` | Portfolio accounting and trade execution |
| `compliance.py` | Client policy and pre-trade compliance evaluation |
| `rebalancing.py` | Portfolio rebalancing logic |
| `valuation.py` | Asset and portfolio valuation |
| `risk_analytics.py` | Portfolio risk and performance calculations |
| `historical_data.py` | Historical market-data loading and validation |
| `market_diagnostics.py` | Market-data diagnostics |
| `invariant_monitor.py` | Portfolio invariant monitoring |
| `simulation.py` | Simulation orchestration |
| `api.py` | API endpoints and request validation |
| `__main__.py` | Command-line application entry point |

### Engineering approach

The system separates the proposal and validation of a transaction from its execution. Proposed trades are evaluated against client policies before they are accepted by the portfolio execution layer.

The simulation uses validated models, explicit portfolio state, and automated invariant checks to make system behaviour easier to inspect and test.

## 3. Technology Stack

| Area | Technology |
|---|---|
| Programming language | Python |
| Python compatibility | Python 3.10+ |
| API framework | FastAPI |
| Data validation | Pydantic |
| Testing | Python `unittest` |
| Packaging | setuptools and `pyproject.toml` |
| Containerization | Docker |
| Frontend source | React, TypeScript, Vite |

The backend simulation can run independently of the frontend. The frontend source and its npm lockfile are included in the repository, but frontend development is not required to execute the core simulation.

## 4. Repository Structure

```text
Ageis/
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
├── Dockerfile
├── Makefile
├── pyproject.toml
├── README.md
├── SUBMISSION.md
└── .gitignore
```

Historical market data is an optional local input and is not included in the public repository because its redistribution permissions have not been verified.

## 5. Installation

### Requirements

- Python 3.10 or newer
- Git
- Docker (optional)

### Clone the repository

```bash
git clone https://github.com/JK2512/Ageis.git
cd Ageis
```

### Create a virtual environment

**Windows PowerShell**

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install the project

```bash
python -m pip install -e .
```

To install the optional test dependencies as well:

```bash
python -m pip install -e ".[test]"
```

The project metadata declares Python 3.10 or newer. The development and verification environment used for the recorded results was Python 3.10.11.

## 6. Run the Simulation

From the repository root:

```bash
python -m aegis
```

Alternatively, if `make` is installed:

```bash
make run
```

The default simulation uses synthetic market data and runs 50 client accounts over 504 trading days.

### Default configuration

| Parameter | Value |
|---|---:|
| Client accounts | 50 |
| Trading days | 504 |
| Simulation horizon | Approximately 2 years |
| Initial assets | $5,000,000 |

### Recorded baseline output

```text
AEGIS PORTFOLIO SIMULATION
Clients:              50
Trading days:         504
Simulation horizon:   2 years
Executed trades:      7613
Rejected trades:      0
Compliance breaches:  0
Initial assets:       $5,000,000.00
Final assets:         $5,263,929.01
Simulated change:     5.28%
```

This is a synthetic simulation result, not a prediction or representation of real investment performance.

## 7. Automated Tests

AEGIS uses Python's built-in `unittest` framework.

Install the test dependencies:

```bash
python -m pip install -e ".[test]"
```

Run the complete test suite:

```bash
python -m unittest discover -s tests -v
```

Alternatively:

```bash
make test
```

### Recorded regression result

**198 tests passed.**

The test suite covers:

- Asset registry and asset validation
- Client profiles and policy validation
- Compliance rules and policy enforcement
- Portfolio execution
- Rebalancing
- Historical data handling
- Market diagnostics
- Risk analytics
- Valuation
- Invariant monitoring
- API request validation
- End-to-end simulation behaviour

The full suite was also run in a clean Python 3.10.11 virtual environment. The recorded run completed successfully.

## 8. Historical Market-Data Evaluation

AEGIS includes a historical market-data loading and validation workflow.

The development dataset used for historical evaluation contained:

| Dataset property | Recorded value |
|---|---|
| Usable market sessions | 5,694 |
| Selected instruments | 10 |
| First observation | January 2004 |
| Last observation | August 2026 |

The local development dataset was stored at:

```text
data/historical/market_history.csv
```

This file is not distributed in the public repository because redistribution permissions have not been verified.

To reproduce historical simulations, provide a suitable dataset for which you have the necessary usage rights at the expected local path.

### Recorded full-period historical simulation

| Metric | Result |
|---|---:|
| Client accounts | 50 |
| Executed trades | 99,654 |
| Compliance breaches | 0 |
| Rejected trades | 0 |
| Invariant checks | 13,600 |
| Invariant failures | 0 |
| Initial assets | $5,000,000.00 |
| Final assets | $14,429,280.56 |
| Total return | 188.59% |
| CAGR | 4.80% |
| Annualized volatility | 5.78% |
| Maximum drawdown | -18.87% |
| Sharpe ratio | 0.841 |

These figures describe a historical simulation using the development dataset. They should not be interpreted as live trading results or evidence of future returns.

Historical results depend on data quality, instrument selection, price adjustments, and the assumptions used by the simulation.

## 9. Scenario and Stress Testing

The system was evaluated under synthetic market scenarios and larger simulation workloads.

### Synthetic scenarios

| Scenario | Final assets | Simulated change |
|---|---:|---:|
| Baseline | $5,263,929.01 | +5.28% |
| Crash | $4,764,044.73 | -4.72% |
| Volatility | $5,271,593.89 | +5.43% |
| Recovery | $6,173,016.36 | +23.46% |

The synthetic scenarios are simplified test environments. Their results depend on the scenario generator and should not be treated as realistic market forecasts.

### Operational stress tests

| Workload | Clients | Trading days | Recorded runtime |
|---|---:|---:|---:|
| Baseline | 50 | 504 | Under 3 minutes |
| Maximum client workload | 500 | 504 | 14.55 seconds |
| Extended simulation | 50 | 5,000 | 15.26 seconds |
| Combined stress workload | 500 | 5,000 | 198.18 seconds |

The combined 500-client, 5,000-day run completed with:

- 798,379 executed trades
- 0 rejected trades
- 0 compliance breaches
- 119,500 invariant checks
- 0 invariant failures

These are measurements from the development environment, not hardware-independent performance guarantees.

### Interpretation

The stress tests demonstrate that the tested configurations completed without recorded compliance breaches or invariant failures. They do not prove correctness for every possible input, market condition, or adversarial workload.

## 10. Docker Execution

A Dockerfile is provided to run AEGIS in an isolated Python environment.

### Build

```bash
docker build -t aegis .
```

### Run

```bash
docker run --rm aegis
```

The container uses Python 3.10.11 and installs the application from its project metadata.

The Docker image was successfully built and executed during development. Its baseline output matched the recorded local simulation output.

Docker validates packaging and execution in a container; it does not by itself prove algorithmic correctness. The automated test suite provides separate behavioural validation.

## 11. Design Principles

1. **Separation of responsibilities:** Decision-making, compliance, execution, valuation, and monitoring are separate modules.
2. **Pre-trade policy enforcement:** Proposed transactions are checked against client-specific restrictions before execution.
3. **Deterministic testing:** Repeatable inputs and configurations support consistent regression testing.
4. **Validated inputs:** Model and API validation help reject invalid inputs.
5. **Invariant monitoring:** Important portfolio conditions are checked throughout simulation execution.
6. **Modularity:** Individual components can be tested independently.
7. **Auditability:** Execution and compliance information can be inspected during simulation runs.

## 12. Limitations and Future Work

AEGIS is an educational simulation, not a production trading platform.

Current limitations include:

- No connection to a real broker or exchange.
- Transaction costs, slippage, liquidity constraints, and market impact are not fully modelled.
- Historical results depend on the supplied dataset.
- Adjusted historical prices are not necessarily executable market prices.
- Historical backtests may be affected by survivorship bias and look-ahead bias.
- The synthetic market generator is a simplified representation of market behaviour.
- Large workloads may require further optimization.
- Production deployment would require additional security, operational controls, monitoring, and integration work.

Potential future improvements include more realistic market modelling, transaction-cost simulation, persistent audit storage, additional asset classes, and further performance optimization.

## 13. Project Status

The core AEGIS simulation, API, automated test suite, historical-data workflow, and Docker execution path have been implemented and tested in the development environment.

The recorded baseline regression suite contains 198 passing tests. Historical and synthetic evaluation results are documented above, together with their assumptions and limitations.

The project is intended for engineering evaluation, reproducible simulation, and demonstration of multi-client portfolio-management and compliance workflows.

---

## Repository Information

**GitHub:** https://github.com/JK2512/Ageis

**Project:** AEGIS — Autonomous Portfolio Management System

**Problem:** Problem 5

**Purpose:** Multi-client autonomous portfolio simulation, policy enforcement, and compliance evaluation.
