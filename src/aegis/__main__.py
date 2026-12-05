import argparse
from decimal import Decimal

from .simulation import PortfolioSimulation


def main():
    parser = argparse.ArgumentParser(description="Run the Aegis educational portfolio simulation")
    parser.add_argument("--clients", type=int, default=50)
    parser.add_argument("--trading-days", type=int, default=504)
    parser.add_argument("--initial-cash", type=Decimal, default=Decimal("100000"))
    args = parser.parse_args()

    result = PortfolioSimulation(args.clients, args.trading_days, args.initial_cash).run()
    print("AEGIS PORTFOLIO SIMULATION")
    print(f"Clients:              {result.clients}")
    print(f"Trading days:         {result.trading_days}")
    print(f"Simulation horizon:   {'2 years' if result.years == 2 else 'custom'}")
    print(f"Executed trades:      {result.executed_trades}")
    print(f"Rejected trades:      {result.rejected_trades}")
    print(f"Compliance breaches:  {result.compliance_breaches}")
    print(f"Initial assets:       ${result.initial_assets:,.2f}")
    print(f"Final assets:         ${result.final_assets:,.2f}")
    change = (result.final_assets / result.initial_assets - 1) * 100 if result.initial_assets else Decimal("0")
    print(f"Simulated change:     {change:.2f}%")
    if result.compliance_breaches or result.rejected_trades:
        raise SystemExit("Simulation did not satisfy all execution checks")


if __name__ == "__main__":
    main()
