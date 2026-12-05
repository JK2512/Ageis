
from dataclasses import asdict
from decimal import Decimal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .simulation import PortfolioSimulation


app = FastAPI(
    title="AEGIS Portfolio Intelligence API",
    description="API for the Aegis portfolio simulation platform.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SimulationRequest(BaseModel):
    clients: int = Field(
        default=50,
        ge=1,
        le=500,
        strict=True,
    )

    trading_days: int = Field(
        default=504,
        ge=2,
        le=5000,
        strict=True,
    )

    initial_cash: Decimal = Field(
        default=Decimal("100000"),
        gt=0,
    )

    scenario: str = "BASELINE"


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "application": "AEGIS",
        "version": "1.0.0",
    }


@app.post("/api/simulations/run")
def run_simulation(request: SimulationRequest):
    try:
        simulation = PortfolioSimulation(
            clients=request.clients,
            trading_days=request.trading_days,
            initial_cash=request.initial_cash,
            scenario=request.scenario,
        )

        result = simulation.run()

        return {
            "status": "completed",
            "summary": {
                "clients": result.clients,
                "trading_days": result.trading_days,
                "years": result.years,
                "scenario": result.scenario,
                "executed_trades": result.executed_trades,
                "rejected_trades": result.rejected_trades,
                "compliance_breaches": result.compliance_breaches,
                "initial_assets": str(result.initial_assets),
                "final_assets": str(result.final_assets),
                "invariant_checks": result.invariant_checks,
                "invariant_failures": result.invariant_failures,
                "rejection_reasons": dict(result.rejection_reasons),
            },
            "aggregate_metrics": (
                asdict(result.aggregate_metrics)
                if result.aggregate_metrics else None
            ),
            "client_metrics": {
                client_id: asdict(metrics)
                for client_id, metrics in result.client_metrics
            },
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Simulation failed unexpectedly.",
        ) from exc
