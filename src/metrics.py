"""Performance and risk metrics for daily backtest histories."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd


def total_return(equity: pd.Series) -> float:
    """Return cumulative portfolio return over the observed period."""

    if equity.empty:
        return float("nan")
    return float(equity.iloc[-1] / equity.iloc[0] - 1.0)


def cagr(equity: pd.Series, annualization_factor: int = 252) -> float:
    """Return compound annual growth rate using observed trading periods."""

    if len(equity) < 2 or equity.iloc[0] <= 0 or equity.iloc[-1] <= 0:
        return float("nan")
    years = (len(equity) - 1) / annualization_factor
    return float((equity.iloc[-1] / equity.iloc[0]) ** (1.0 / years) - 1.0)


def annualized_volatility(
    returns: pd.Series, annualization_factor: int = 252
) -> float:
    """Return sample standard deviation scaled to one trading year."""

    clean = returns.dropna()
    if len(clean) < 2:
        return float("nan")
    return float(clean.std(ddof=1) * math.sqrt(annualization_factor))


def sharpe_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.0,
    annualization_factor: int = 252,
) -> float:
    """Return annualized excess return divided by annualized volatility."""

    clean = returns.dropna()
    if len(clean) < 2:
        return float("nan")
    daily_rf = (1.0 + risk_free_rate) ** (1.0 / annualization_factor) - 1.0
    excess = clean - daily_rf
    standard_deviation = excess.std(ddof=1)
    if standard_deviation == 0 or np.isnan(standard_deviation):
        return float("nan")
    return float(excess.mean() / standard_deviation * math.sqrt(annualization_factor))


def maximum_drawdown(equity: pd.Series) -> float:
    """Return the most negative peak-to-trough decline."""

    if equity.empty:
        return float("nan")
    drawdown = equity / equity.cummax() - 1.0
    return float(drawdown.min())


def calmar_ratio(equity: pd.Series, annualization_factor: int = 252) -> float:
    """Return CAGR divided by the absolute maximum drawdown."""

    growth = cagr(equity, annualization_factor)
    drawdown = maximum_drawdown(equity)
    if np.isnan(growth) or np.isnan(drawdown) or drawdown == 0:
        return float("nan")
    return float(growth / abs(drawdown))


def win_rate(returns: pd.Series) -> float:
    """Return the fraction of non-zero daily returns that are positive."""

    active = returns.dropna()
    active = active[active != 0]
    if active.empty:
        return float("nan")
    return float((active > 0).mean())


def turnover(trades: pd.Series) -> float:
    """Return cumulative one-way portfolio turnover."""

    return float(trades.fillna(0.0).abs().sum())


def number_of_trades(trades: pd.Series) -> int:
    """Return the number of dates with a non-zero position change."""

    return int((trades.fillna(0.0).abs() > 0).sum())


def sortino_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.0,
    annualization_factor: int = 252,
) -> float:
    """Return annualized excess return divided by downside deviation."""

    clean = returns.dropna()
    if len(clean) < 2:
        return float("nan")
    daily_rf = (1.0 + risk_free_rate) ** (1.0 / annualization_factor) - 1.0
    excess = clean - daily_rf
    downside = excess[excess < 0]
    if downside.empty:
        return float("nan")
    downside_deviation = float(np.sqrt(np.mean(np.square(downside))))
    if downside_deviation == 0:
        return float("nan")
    return float(excess.mean() / downside_deviation * math.sqrt(annualization_factor))


def evaluate_backtest(
    history: pd.DataFrame,
    annualization_factor: int = 252,
    risk_free_rate: float = 0.0,
) -> dict[str, Any]:
    """Calculate the complete metric set from a backtest history."""

    required = {"equity", "strategy_return", "trade"}
    missing = required - set(history.columns)
    if missing:
        raise ValueError(f"Backtest history is missing columns: {sorted(missing)}")
    equity = history["equity"]
    returns = history["strategy_return"]
    trades = history["trade"]
    return {
        "total_return": total_return(equity),
        "cagr": cagr(equity, annualization_factor),
        "volatility": annualized_volatility(returns, annualization_factor),
        "sharpe": sharpe_ratio(returns, risk_free_rate, annualization_factor),
        "max_drawdown": maximum_drawdown(equity),
        "calmar": calmar_ratio(equity, annualization_factor),
        "win_rate": win_rate(returns),
        "turnover": turnover(trades),
        "num_trades": number_of_trades(trades),
        "sortino": sortino_ratio(returns, risk_free_rate, annualization_factor),
    }
