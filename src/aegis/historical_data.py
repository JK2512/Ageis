
from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class HistoricalDataError(ValueError):
    """Raised when historical market data is invalid or incomplete."""


class HistoricalMarketData:
    """
    Loads adjusted closing prices from a CSV file.

    Internal Aegis symbols are mapped to historical ETF tickers.
    Dates where every required ticker is blank are treated as
    market-closed dates and excluded from the trading calendar.

    Dates with partially missing required prices are rejected.
    No forward filling or synthetic fallback is performed.
    """

    SYMBOL_TO_TICKER = {
        "SIM_BOND": "AGG",
        "SIM_SHORT_TREASURY": "SHY",
        "SIM_TREASURY": "IEF",
        "SIM_TIPS": "TIP",
        "SIM_CORP_BOND": "LQD",
        "SIM_LONG_TREASURY": "TLT",
        "SIM_EQUITY": "SPY",
        "SIM_INTL": "EFA",
        "SIM_EMERGING": "EEM",
        "SIM_GROWTH": "QQQ",
    }

    def __init__(
        self,
        csv_path: str | Path,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> None:
        self.csv_path = Path(csv_path)
        self.start_date = self._parse_optional_date(start_date)
        self.end_date = self._parse_optional_date(end_date)

        if (
            self.start_date is not None
            and self.end_date is not None
            and self.start_date > self.end_date
        ):
            raise HistoricalDataError(
                "start_date cannot be after end_date"
            )

        self._dates: List[date] = []
        self._prices: Dict[date, Dict[str, Decimal]] = {}
        self.holidays: List[date] = []

        self._load()

    @staticmethod
    def _parse_optional_date(value: Optional[str]) -> Optional[date]:
        if value is None:
            return None

        try:
            return date.fromisoformat(value)
        except (TypeError, ValueError) as exc:
            raise HistoricalDataError(
                f"Invalid date: {value}"
            ) from exc

    def _load(self) -> None:
        if not self.csv_path.is_file():
            raise HistoricalDataError(
                f"Historical CSV not found: {self.csv_path}"
            )

        required_columns = [
            "Date",
            *self.SYMBOL_TO_TICKER.values(),
        ]

        previous_date: Optional[date] = None

        with self.csv_path.open(
            "r",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            reader = csv.DictReader(file)

            headers = reader.fieldnames or []
            missing_headers = [
                column
                for column in required_columns
                if column not in headers
            ]

            if missing_headers:
                raise HistoricalDataError(
                    f"Missing CSV columns: {missing_headers}"
                )

            for row_number, row in enumerate(reader, start=2):

                # Reject structurally malformed CSV rows.
                # None values indicate missing columns; a None key
                # indicates extra fields beyond the CSV header.
                if None in row or any(
                    value is None for value in row.values()
                ):
                    raise HistoricalDataError(
                        f"Malformed CSV row {row_number}: "
                        "missing or extra columns"
                    )

                try:
                    current_date = date.fromisoformat(
                        row["Date"].strip()
                    )
                except (TypeError, ValueError) as exc:
                    raise HistoricalDataError(
                        f"Invalid date on CSV row {row_number}"
                    ) from exc

                if (
                    previous_date is not None
                    and current_date <= previous_date
                ):
                    raise HistoricalDataError(
                        f"Dates must be strictly increasing; "
                        f"problem on row {row_number}"
                    )

                previous_date = current_date

                if (
                    self.start_date is not None
                    and current_date < self.start_date
                ):
                    continue

                if (
                    self.end_date is not None
                    and current_date > self.end_date
                ):
                    continue

                raw_values = {
                    symbol: (row[ticker] or "").strip()
                    for symbol, ticker
                    in self.SYMBOL_TO_TICKER.items()
                }

                missing_symbols = [
                    symbol
                    for symbol, value in raw_values.items()
                    if not value
                ]

                # A fully blank but structurally valid row is a holiday.
                if len(missing_symbols) == len(raw_values):
                    self.holidays.append(current_date)
                    continue

                if missing_symbols:
                    raise HistoricalDataError(
                        f"Partial market data on {current_date}: "
                        f"missing {missing_symbols}"
                    )

                prices: Dict[str, Decimal] = {}

                for symbol, raw_value in raw_values.items():
                    try:
                        price = Decimal(raw_value)
                    except InvalidOperation as exc:
                        raise HistoricalDataError(
                            f"Invalid {symbol} price on {current_date}"
                        ) from exc

                    if not price.is_finite() or price <= 0:
                        raise HistoricalDataError(
                            f"Non-positive or non-finite "
                            f"{symbol} price on {current_date}"
                        )

                    prices[symbol] = price

                self._dates.append(current_date)
                self._prices[current_date] = prices

        if not self._dates:
            raise HistoricalDataError(
                "No valid trading sessions found in requested window"
            )

    @property
    def trading_dates(self) -> Tuple[date, ...]:
        return tuple(self._dates)

    @property
    def trading_days(self) -> int:
        return len(self._dates)

    def prices_on_day(self, day: int) -> Dict[str, Decimal]:
        if not isinstance(day, int) or isinstance(day, bool):
            raise ValueError("day must be an integer")

        if day < 0 or day >= len(self._dates):
            raise IndexError(
                f"Trading day {day} is outside the historical dataset"
            )

        current_date = self._dates[day]
        return dict(self._prices[current_date])

    def date_on_day(self, day: int) -> date:
        if not isinstance(day, int) or isinstance(day, bool):
            raise ValueError("day must be an integer")

        if day < 0 or day >= len(self._dates):
            raise IndexError(
                f"Trading day {day} is outside the historical dataset"
            )

        return self._dates[day]
