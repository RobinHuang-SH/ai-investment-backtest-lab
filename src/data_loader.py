"""Download, validate, save, and load A-share daily market data."""

from __future__ import annotations

import logging
import time
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from src.paths import DATA_DIR, PROJECT_ROOT, configure_runtime_environment


LOGGER = logging.getLogger(__name__)

REQUIRED_COLUMNS = ["date", "open", "high", "low", "close", "volume"]
COLUMN_MAP = {
    "日期": "date",
    "开盘": "open",
    "最高": "high",
    "最低": "low",
    "收盘": "close",
    "成交量": "volume",
}


class MarketDataError(RuntimeError):
    """Raised when market data cannot be downloaded or validated."""


def normalize_market_data(raw_data: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Normalize an AKShare response to a validated OHLCV dataframe."""

    if raw_data is None or raw_data.empty:
        raise MarketDataError(f"AKShare returned no rows for {symbol}")

    data = raw_data.rename(columns=COLUMN_MAP).copy()
    missing = set(REQUIRED_COLUMNS) - set(data.columns)
    if missing:
        raise MarketDataError(
            f"AKShare response for {symbol} is missing columns: {sorted(missing)}"
        )

    data = data[REQUIRED_COLUMNS]
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    for column in REQUIRED_COLUMNS[1:]:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data = (
        data.dropna(subset=REQUIRED_COLUMNS)
        .drop_duplicates(subset="date", keep="last")
        .sort_values("date")
        .reset_index(drop=True)
    )
    if data.empty:
        raise MarketDataError(f"No valid OHLCV rows remained for {symbol}")
    if (data[["open", "high", "low", "close"]] <= 0).any().any():
        raise MarketDataError(f"Non-positive prices found for {symbol}")
    if (data["volume"] < 0).any():
        raise MarketDataError(f"Negative volume found for {symbol}")
    return data


class AShareDataLoader:
    """Project-scoped AKShare loader with retry and CSV persistence."""

    def __init__(self, config: dict[str, Any], data_dir: Path = DATA_DIR) -> None:
        configure_runtime_environment()
        self.config = config
        self.data_dir = data_dir.resolve()
        if self.data_dir != PROJECT_ROOT and PROJECT_ROOT not in self.data_dir.parents:
            raise ValueError("Market data directory must remain inside the project root")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.start_date = str(config["start_date"])
        configured_end = config.get("end_date")
        self.end_date = str(configured_end or date.today().strftime("%Y%m%d"))
        self.period = str(config.get("period", "daily"))
        self.adjust = str(config.get("adjust", "qfq"))
        self.max_retries = int(config.get("max_retries", 3))
        self.retry_delay = float(config.get("retry_delay_seconds", 2))
        self.fallback_to_sina = bool(config.get("fallback_to_sina", True))

    def csv_path(self, symbol: str) -> Path:
        """Return the only allowed local CSV path for a stock symbol."""

        if not symbol.isdigit() or len(symbol) != 6:
            raise ValueError(f"Invalid six-digit A-share symbol: {symbol!r}")
        path = (self.data_dir / f"{symbol}.csv").resolve()
        if self.data_dir != path.parent:
            raise ValueError("Market data path escaped the configured data directory")
        return path

    def download(self, symbol: str) -> pd.DataFrame:
        """Download real front-adjusted daily data and persist it as CSV.

        Raises:
            MarketDataError: If all AKShare attempts fail or return invalid data.
        """

        try:
            import akshare as ak
        except ImportError as exc:
            raise MarketDataError(
                "AKShare is not installed; run pip install -r requirements.txt"
            ) from exc

        output_path = self.csv_path(symbol)
        primary_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                LOGGER.info(
                    "Downloading %s (%s to %s), attempt %s/%s",
                    symbol,
                    self.start_date,
                    self.end_date,
                    attempt,
                    self.max_retries,
                )
                raw = ak.stock_zh_a_hist(
                    symbol=symbol,
                    period=self.period,
                    start_date=self.start_date,
                    end_date=self.end_date,
                    adjust=self.adjust,
                )
                data = normalize_market_data(raw, symbol)
                data.to_csv(output_path, index=False, encoding="utf-8-sig")
                LOGGER.info(
                    "Saved %s rows from Eastmoney to %s", len(data), output_path
                )
                return data.set_index("date")
            except Exception as exc:  # endpoint failures vary by upstream provider
                primary_error = exc
                LOGGER.exception("Download attempt %s failed for %s", attempt, symbol)
                if attempt < self.max_retries:
                    time.sleep(self.retry_delay)

        if self.fallback_to_sina:
            LOGGER.warning(
                "Eastmoney failed for %s; trying AKShare's Sina daily endpoint", symbol
            )
            sina_symbol = self._sina_symbol(symbol)
            fallback_error: Exception | None = None
            for attempt in range(1, self.max_retries + 1):
                try:
                    LOGGER.info(
                        "Downloading %s from Sina, attempt %s/%s",
                        symbol,
                        attempt,
                        self.max_retries,
                    )
                    raw = ak.stock_zh_a_daily(
                        symbol=sina_symbol,
                        start_date=self.start_date,
                        end_date=self.end_date,
                        adjust=self.adjust,
                    )
                    data = normalize_market_data(raw, symbol)
                    data.to_csv(output_path, index=False, encoding="utf-8-sig")
                    LOGGER.info(
                        "Saved %s rows from Sina to %s", len(data), output_path
                    )
                    return data.set_index("date")
                except Exception as exc:  # endpoint failures vary by upstream provider
                    fallback_error = exc
                    LOGGER.exception(
                        "Sina download attempt %s failed for %s", attempt, symbol
                    )
                    if attempt < self.max_retries:
                        time.sleep(self.retry_delay)
            raise MarketDataError(
                f"Both AKShare endpoints failed for {symbol}. "
                f"Eastmoney: {primary_error}; Sina: {fallback_error}"
            ) from fallback_error

        raise MarketDataError(
            f"Failed to download {symbol} after {self.max_retries} attempts: "
            f"{primary_error}"
        ) from primary_error

    @staticmethod
    def _sina_symbol(symbol: str) -> str:
        """Convert a six-digit stock code to AKShare's Sina market notation."""

        if symbol.startswith(("5", "6", "9")):
            return f"sh{symbol}"
        if symbol.startswith(("0", "1", "2", "3")):
            return f"sz{symbol}"
        raise ValueError(f"Unsupported exchange prefix for symbol {symbol}")

    def load(self, symbol: str) -> pd.DataFrame:
        """Load a previously downloaded, project-local CSV file."""

        path = self.csv_path(symbol)
        if not path.exists():
            raise MarketDataError(
                f"Missing project-local data file {path}. Run scripts/download_data.py first."
            )
        raw = pd.read_csv(path, encoding="utf-8-sig")
        data = normalize_market_data(raw, symbol)
        return data.set_index("date")
