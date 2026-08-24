"""Buy-and-hold benchmark strategy."""

from __future__ import annotations

import pandas as pd


def buy_and_hold_signals(data: pd.DataFrame) -> pd.Series:
    """Return a fully invested target signal for every available date."""

    if data.empty:
        raise ValueError("Cannot generate signals for empty data")
    return pd.Series(1.0, index=data.index, name="signal")
