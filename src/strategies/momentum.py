"""Explainable time-series momentum strategy."""

from __future__ import annotations

from typing import Any

import pandas as pd


def momentum_signals(data: pd.DataFrame, config: dict[str, Any]) -> pd.Series:
    """Hold when lookback return is positive and fast MA exceeds slow MA.

    The returned signal only uses closing prices available at each timestamp.
    The backtester applies it one trading day later to avoid look-ahead bias.
    """

    close = data["close"].astype(float)
    lookback = int(config["lookback"])
    fast_window = int(config["fast_ma"])
    slow_window = int(config["slow_ma"])
    if min(lookback, fast_window, slow_window) < 1:
        raise ValueError("Momentum windows must be positive")
    if fast_window >= slow_window:
        raise ValueError("fast_ma must be smaller than slow_ma")

    lookback_return = close.pct_change(lookback, fill_method=None)
    fast_ma = close.rolling(fast_window, min_periods=fast_window).mean()
    slow_ma = close.rolling(slow_window, min_periods=slow_window).mean()
    signal = ((lookback_return > 0) & (fast_ma > slow_ma)).astype(float)
    signal.name = "signal"
    return signal
