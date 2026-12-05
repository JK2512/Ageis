
import csv
import tempfile
import unittest
from pathlib import Path

from aegis.historical_data import (
    HistoricalDataError,
    HistoricalMarketData,
)


class TestHistoricalMarketData(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = Path(self.temp_dir.name) / "prices.csv"

    def tearDown(self):
        self.temp_dir.cleanup()


    def write_csv(self, rows):
        columns = [
            "Date", "AGG", "SHY", "IEF", "TIP", "LQD",
            "TLT", "SPY", "EFA", "EEM", "QQQ",
        ]

        normalized_rows = []

        for original in rows:
            row = {
                "Date": original["Date"],
                "AGG": "100",
                "SHY": "100",
                "IEF": "100",
                "TIP": "100",
                "LQD": "100",
                "TLT": "100",
                "SPY": "100",
                "EFA": "100",
                "EEM": "100",
                "QQQ": "100",
            }

            row.update(original)

            # Preserve the shared-market-holiday test.
            original_tickers = ("AGG", "SPY", "EFA", "QQQ")
            if all(not original.get(ticker, "").strip()
                   for ticker in original_tickers):
                for ticker in columns[1:]:
                    row[ticker] = ""

            normalized_rows.append(row)

        with self.csv_path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as file:
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            writer.writerows(normalized_rows)

    def test_rejects_truncated_csv_row_instead_of_treating_it_as_holiday(self):
        columns = [
            "Date", "AGG", "SHY", "IEF", "TIP", "LQD",
            "TLT", "SPY", "EFA", "EEM", "QQQ",
        ]

        with self.csv_path.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as file:
            writer = csv.writer(file)
            writer.writerow(columns)

            # Valid trading session.
            writer.writerow([
                "2020-01-02",
                "100", "100", "100", "100", "100",
                "100", "100", "100", "100", "100",
            ])

            # Malformed row: date exists, but price fields are absent.
            writer.writerow(["2020-01-03"])

        with self.assertRaises(HistoricalDataError):
            HistoricalMarketData(self.csv_path)


    def test_loads_prices_and_maps_symbols(self):
        self.write_csv([
            {
                "Date": "2020-01-02",
                "AGG": "100",
                "SPY": "200",
                "EFA": "50",
                "QQQ": "150",
            }
        ])

        market = HistoricalMarketData(self.csv_path)

        prices = market.prices_on_day(0)

        self.assertEqual(prices["SIM_BOND"].to_eng_string(), "100")
        self.assertEqual(prices["SIM_EQUITY"].to_eng_string(), "200")
        self.assertEqual(prices["SIM_INTL"].to_eng_string(), "50")
        self.assertEqual(prices["SIM_GROWTH"].to_eng_string(), "150")

    def test_skips_shared_market_holiday(self):
        self.write_csv([
            {
                "Date": "2020-01-02",
                "AGG": "100",
                "SPY": "200",
                "EFA": "50",
                "QQQ": "150",
            },
            {
                "Date": "2020-01-03",
                "AGG": "",
                "SPY": "",
                "EFA": "",
                "QQQ": "",
            },
            {
                "Date": "2020-01-06",
                "AGG": "101",
                "SPY": "201",
                "EFA": "51",
                "QQQ": "151",
            },
        ])

        market = HistoricalMarketData(self.csv_path)

        self.assertEqual(market.trading_days, 2)
        self.assertEqual(len(market.holidays), 1)
        self.assertEqual(market.date_on_day(1).isoformat(), "2020-01-06")

    def test_rejects_partial_missing_prices(self):
        self.write_csv([
            {
                "Date": "2020-01-02",
                "AGG": "100",
                "SPY": "",
                "EFA": "50",
                "QQQ": "150",
            }
        ])

        with self.assertRaises(HistoricalDataError):
            HistoricalMarketData(self.csv_path)

    def test_rejects_invalid_prices(self):
        self.write_csv([
            {
                "Date": "2020-01-02",
                "AGG": "100",
                "SPY": "0",
                "EFA": "50",
                "QQQ": "150",
            }
        ])

        with self.assertRaises(HistoricalDataError):
            HistoricalMarketData(self.csv_path)

    def test_rejects_out_of_order_dates(self):
        self.write_csv([
            {
                "Date": "2020-01-03",
                "AGG": "100",
                "SPY": "200",
                "EFA": "50",
                "QQQ": "150",
            },
            {
                "Date": "2020-01-02",
                "AGG": "101",
                "SPY": "201",
                "EFA": "51",
                "QQQ": "151",
            },
        ])

        with self.assertRaises(HistoricalDataError):
            HistoricalMarketData(self.csv_path)

    def test_date_window_filters_sessions(self):
        self.write_csv([
            {
                "Date": "2020-01-02",
                "AGG": "100",
                "SPY": "200",
                "EFA": "50",
                "QQQ": "150",
            },
            {
                "Date": "2020-01-03",
                "AGG": "101",
                "SPY": "201",
                "EFA": "51",
                "QQQ": "151",
            },
            {
                "Date": "2020-01-06",
                "AGG": "102",
                "SPY": "202",
                "EFA": "52",
                "QQQ": "152",
            },
        ])

        market = HistoricalMarketData(
            self.csv_path,
            start_date="2020-01-03",
            end_date="2020-01-06",
        )

        self.assertEqual(market.trading_days, 2)
        self.assertEqual(
            market.date_on_day(0).isoformat(),
            "2020-01-03",
        )

    def test_rejects_invalid_day_index(self):
        self.write_csv([
            {
                "Date": "2020-01-02",
                "AGG": "100",
                "SPY": "200",
                "EFA": "50",
                "QQQ": "150",
            }
        ])

        market = HistoricalMarketData(self.csv_path)

        with self.assertRaises(IndexError):
            market.prices_on_day(1)

    def test_returns_independent_price_dict(self):
        self.write_csv([
            {
                "Date": "2020-01-02",
                "AGG": "100",
                "SPY": "200",
                "EFA": "50",
                "QQQ": "150",
            }
        ])

        market = HistoricalMarketData(self.csv_path)
        prices = market.prices_on_day(0)
        prices["SIM_BOND"] = 999

        self.assertEqual(
            market.prices_on_day(0)["SIM_BOND"].to_eng_string(),
            "100",
        )


if __name__ == "__main__":
    unittest.main()
