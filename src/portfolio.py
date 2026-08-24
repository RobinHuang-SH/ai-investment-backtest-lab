"""Portfolio accounting with transaction costs."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class TransactionCostModel:
    """Simple proportional commission and slippage assumptions."""

    commission: float = 0.0003
    slippage: float = 0.0002

    def __post_init__(self) -> None:
        if self.commission < 0 or self.slippage < 0:
            raise ValueError("Transaction costs cannot be negative")

    @property
    def one_way_rate(self) -> float:
        """Return the combined cost per unit of one-way turnover."""

        return self.commission + self.slippage


def simulate_long_cash_portfolio(
    close: pd.Series,
    target_signal: pd.Series,
    initial_capital: float,
    cost_model: TransactionCostModel,
) -> pd.DataFrame:
    """Simulate a fully invested-or-cash portfolio from close-to-close returns.

    Signals observed at date *t* are shifted and become positions on *t+1*.
    Costs are charged whenever the target position changes. Fractional shares
    are implicit, keeping the research engine focused on strategy behavior.
    """

    if initial_capital <= 0:
        raise ValueError("initial_capital must be positive")
    if close.empty:
        raise ValueError("close cannot be empty")

    prices = close.astype(float).sort_index()
    signal = target_signal.reindex(prices.index).fillna(0.0).astype(float)
    if ((signal < 0) | (signal > 1)).any():
        raise ValueError("This portfolio supports target signals only in [0, 1]")

    position = signal.shift(1).fillna(0.0)
    asset_return = prices.pct_change(fill_method=None).fillna(0.0)
    turnover = position.diff().abs().fillna(position.abs())
    transaction_cost = turnover * cost_model.one_way_rate
    gross_return = position * asset_return
    strategy_return = gross_return - transaction_cost
    equity = initial_capital * (1.0 + strategy_return).cumprod()
    running_peak = equity.cummax()
    drawdown = equity / running_peak - 1.0

    return pd.DataFrame(
        {
            "close": prices,
            "asset_return": asset_return,
            "signal": signal,
            "position": position,
            "trade": turnover,
            "transaction_cost": transaction_cost,
            "strategy_return": strategy_return,
            "equity": equity,
            "drawdown": drawdown,
        },
        index=prices.index,
    )
