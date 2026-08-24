"""Strategy-independent backtest orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from src.portfolio import TransactionCostModel, simulate_long_cash_portfolio


@dataclass
class BacktestResult:
    """A named backtest and its daily portfolio history."""

    strategy: str
    symbol: str
    history: pd.DataFrame


class Backtester:
    """Run long/cash signals through a consistent portfolio model."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.initial_capital = float(config["initial_capital"])
        self.cost_model = TransactionCostModel(
            commission=float(config["commission"]),
            slippage=float(config["slippage"]),
        )

    def run(
        self,
        data: pd.DataFrame,
        target_signal: pd.Series,
        strategy: str,
        symbol: str,
    ) -> BacktestResult:
        """Validate inputs and execute one strategy for one symbol."""

        if "close" not in data.columns:
            raise ValueError("Market data must include a close column")
        if not isinstance(data.index, pd.DatetimeIndex):
            raise TypeError("Market data index must be a DatetimeIndex")
        if not data.index.is_monotonic_increasing:
            data = data.sort_index()
        if data.index.has_duplicates:
            raise ValueError("Market data index contains duplicate dates")

        history = simulate_long_cash_portfolio(
            close=data["close"],
            target_signal=target_signal,
            initial_capital=self.initial_capital,
            cost_model=self.cost_model,
        )
        return BacktestResult(strategy=strategy, symbol=symbol, history=history)
