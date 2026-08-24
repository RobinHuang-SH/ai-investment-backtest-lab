"""Unit tests for core performance metrics."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from src.metrics import (
    annualized_volatility,
    cagr,
    evaluate_backtest,
    maximum_drawdown,
    number_of_trades,
    total_return,
    turnover,
    win_rate,
)


def test_return_and_cagr() -> None:
    equity = pd.Series([100.0, 110.0, 121.0])

    assert total_return(equity) == pytest.approx(0.21)
    assert cagr(equity, annualization_factor=2) == pytest.approx(0.21)


def test_maximum_drawdown() -> None:
    equity = pd.Series([100.0, 120.0, 90.0, 108.0])

    assert maximum_drawdown(equity) == pytest.approx(-0.25)


def test_volatility_win_rate_and_trading_activity() -> None:
    returns = pd.Series([0.01, -0.01, 0.0, 0.02])
    trades = pd.Series([0.0, 1.0, 0.0, 1.0])

    assert annualized_volatility(returns, 252) == pytest.approx(
        returns.std(ddof=1) * math.sqrt(252)
    )
    assert win_rate(returns) == pytest.approx(2 / 3)
    assert turnover(trades) == 2.0
    assert number_of_trades(trades) == 2


def test_evaluate_backtest_has_complete_schema() -> None:
    history = pd.DataFrame(
        {
            "equity": [100.0, 101.0, 99.0, 103.0],
            "strategy_return": [0.0, 0.01, -2 / 101, 4 / 99],
            "trade": [0.0, 1.0, 0.0, 1.0],
        }
    )

    metrics = evaluate_backtest(history)

    assert set(metrics) == {
        "total_return",
        "cagr",
        "volatility",
        "sharpe",
        "max_drawdown",
        "calmar",
        "win_rate",
        "turnover",
        "num_trades",
        "sortino",
    }
