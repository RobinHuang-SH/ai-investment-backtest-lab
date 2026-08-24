"""Stateful rolling z-score mean-reversion strategy."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def mean_reversion_signals(
    data: pd.DataFrame, config: dict[str, Any]
) -> pd.Series:
    """Enter below the z-score threshold and exit after reversion.

    This is a long/cash state machine: it buys when ``zscore < entry_zscore``
    and remains invested until ``zscore > exit_zscore``. The backtester delays
    target signals by one day before calculating returns.
    """

    close = data["close"].astype(float)
    window = int(config["rolling_window"])
    entry = float(config["entry_zscore"])
    exit_level = float(config["exit_zscore"])
    if window < 2:
        raise ValueError("rolling_window must be at least 2")
    if entry >= exit_level:
        raise ValueError("entry_zscore must be below exit_zscore")

    rolling_mean = close.rolling(window, min_periods=window).mean()
    rolling_std = close.rolling(window, min_periods=window).std(ddof=0)
    zscore = (close - rolling_mean) / rolling_std.replace(0.0, np.nan)

    state = 0.0
    values: list[float] = []
    for score in zscore:
        if pd.notna(score):
            if state == 0.0 and score < entry:
                state = 1.0
            elif state == 1.0 and score > exit_level:
                state = 0.0
        values.append(state)
    return pd.Series(values, index=data.index, name="signal", dtype=float)
