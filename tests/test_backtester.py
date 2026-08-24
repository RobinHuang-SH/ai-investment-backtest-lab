"""Tests for signal timing, costs, and portfolio accounting."""

from __future__ import annotations

import pandas as pd
import pytest

from src.backtester import Backtester
from src.data_loader import AShareDataLoader
from src.paths import PROJECT_ROOT
from src.strategies.mean_reversion import mean_reversion_signals
from src.strategies.momentum import momentum_signals


def _data(prices: list[float]) -> pd.DataFrame:
    index = pd.date_range("2024-01-01", periods=len(prices), freq="B")
    return pd.DataFrame({"close": prices}, index=index)


def _config(commission: float = 0.0, slippage: float = 0.0) -> dict[str, float]:
    return {
        "initial_capital": 100.0,
        "commission": commission,
        "slippage": slippage,
    }


def test_signal_is_applied_on_next_day() -> None:
    data = _data([100.0, 200.0, 220.0])
    signal = pd.Series([0.0, 1.0, 1.0], index=data.index)

    result = Backtester(_config()).run(data, signal, "test", "000001")

    assert result.history["position"].tolist() == [0.0, 0.0, 1.0]
    assert result.history["strategy_return"].iloc[1] == 0.0
    assert result.history["strategy_return"].iloc[2] == pytest.approx(0.10)


def test_transaction_cost_is_charged_on_position_change() -> None:
    data = _data([100.0, 100.0, 100.0, 100.0])
    signal = pd.Series([1.0, 1.0, 0.0, 0.0], index=data.index)

    result = Backtester(_config(0.001, 0.002)).run(
        data, signal, "test", "000001"
    )

    assert result.history["trade"].tolist() == [0.0, 1.0, 0.0, 1.0]
    assert result.history["transaction_cost"].sum() == pytest.approx(0.006)
    assert result.history["equity"].iloc[-1] == pytest.approx(100 * 0.997 * 0.997)


def test_momentum_requires_valid_window_order() -> None:
    data = _data([100.0] * 10)
    with pytest.raises(ValueError, match="fast_ma"):
        momentum_signals(data, {"lookback": 2, "fast_ma": 5, "slow_ma": 5})


def test_mean_reversion_is_stateful() -> None:
    data = _data([10.0, 10.0, 10.0, 8.0, 9.0, 10.0])
    signal = mean_reversion_signals(
        data,
        {"rolling_window": 3, "entry_zscore": -1.0, "exit_zscore": 0.0},
    )

    assert signal.iloc[3] == 1.0
    assert signal.iloc[4] == 1.0
    assert signal.iloc[5] == 0.0


@pytest.mark.parametrize(
    ("symbol", "expected"),
    [("600519", "sh600519"), ("000001", "sz000001"), ("300750", "sz300750")],
)
def test_sina_symbol_mapping(symbol: str, expected: str) -> None:
    assert AShareDataLoader._sina_symbol(symbol) == expected


def test_loader_rejects_external_data_directory() -> None:
    config = {
        "start_date": "20240101",
        "end_date": "20241231",
        "max_retries": 1,
    }
    with pytest.raises(ValueError, match="project root"):
        AShareDataLoader(config, data_dir=PROJECT_ROOT.parent / "forbidden-data-dir")
