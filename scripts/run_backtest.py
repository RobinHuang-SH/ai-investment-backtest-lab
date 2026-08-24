"""Run all configured strategies, export metrics, and create research charts."""

from __future__ import annotations

import argparse
import logging
import math
import sys
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.paths import (  # noqa: E402
    LOGS_DIR,
    RESULTS_DIR,
    configure_runtime_environment,
    load_config,
)

configure_runtime_environment()

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src.backtester import BacktestResult, Backtester  # noqa: E402
from src.data_loader import AShareDataLoader, MarketDataError  # noqa: E402
from src.metrics import evaluate_backtest  # noqa: E402
from src.strategies import (  # noqa: E402
    buy_and_hold_signals,
    mean_reversion_signals,
    momentum_signals,
)


METRIC_COLUMNS = [
    "strategy",
    "symbol",
    "period",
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
]


def configure_logging() -> None:
    """Write execution logs only inside the project."""

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOGS_DIR / "run_backtest.log", encoding="utf-8"),
        ],
        force=True,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--symbols",
        nargs="*",
        help="Optional subset of configured six-digit symbols.",
    )
    return parser.parse_args()


def build_period_masks(
    index: pd.DatetimeIndex, research_config: dict[str, Any]
) -> dict[str, pd.Series]:
    """Build full, in-sample, and out-of-sample date masks."""

    in_start = pd.Timestamp(research_config["in_sample_start"])
    in_end = pd.Timestamp(research_config["in_sample_end"])
    out_start = pd.Timestamp(research_config["out_of_sample_start"])
    return {
        "full": pd.Series(True, index=index),
        "in_sample": pd.Series((index >= in_start) & (index <= in_end), index=index),
        "out_of_sample": pd.Series(index >= out_start, index=index),
    }


def evaluate_periods(
    result: BacktestResult,
    research_config: dict[str, Any],
    backtest_config: dict[str, Any],
) -> list[dict[str, Any]]:
    """Evaluate one completed backtest over each research period."""

    rows: list[dict[str, Any]] = []
    masks = build_period_masks(result.history.index, research_config)
    for period_name, mask in masks.items():
        period_history = result.history.loc[mask]
        if len(period_history) < 2:
            logging.warning(
                "Skipping %s/%s/%s: fewer than two observations",
                result.symbol,
                result.strategy,
                period_name,
            )
            continue
        values = evaluate_backtest(
            period_history,
            annualization_factor=int(backtest_config["annualization_factor"]),
            risk_free_rate=float(backtest_config["risk_free_rate"]),
        )
        rows.append(
            {
                "strategy": result.strategy,
                "symbol": result.symbol,
                "period": period_name,
                **values,
            }
        )
    return rows


def run_symbol(
    symbol: str,
    data: pd.DataFrame,
    config: dict[str, Any],
) -> dict[str, BacktestResult]:
    """Generate signals and run all three strategies for one stock."""

    backtester = Backtester(config["backtest"])
    strategy_config = config["strategies"]
    signals = {
        "Buy & Hold": buy_and_hold_signals(data),
        "Momentum": momentum_signals(data, strategy_config["momentum"]),
        "Mean Reversion": mean_reversion_signals(
            data, strategy_config["mean_reversion"]
        ),
    }
    return {
        name: backtester.run(data, signal, name, symbol)
        for name, signal in signals.items()
    }


def _axes_grid(symbols: list[str]) -> tuple[plt.Figure, np.ndarray]:
    columns = 2
    rows = math.ceil(len(symbols) / columns)
    figure, axes = plt.subplots(rows, columns, figsize=(14, 4.2 * rows), squeeze=False)
    for axis in axes.flat[len(symbols) :]:
        axis.set_visible(False)
    return figure, axes


def plot_equity_curves(
    results: dict[str, dict[str, BacktestResult]], output_path: Path, dpi: int
) -> None:
    """Plot normalized full-period equity for every stock and strategy."""

    symbols = list(results)
    figure, axes = _axes_grid(symbols)
    for axis, symbol in zip(axes.flat, symbols):
        for strategy, result in results[symbol].items():
            equity = result.history["equity"]
            axis.plot(equity.index, equity / equity.iloc[0], label=strategy, linewidth=1.2)
        axis.set_title(symbol)
        axis.set_ylabel("Normalized equity")
        axis.grid(alpha=0.25)
        axis.legend(fontsize=8)
    figure.suptitle("A-share Strategy Equity Curves", fontsize=14)
    figure.supxlabel("Date")
    figure.tight_layout()
    figure.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(figure)


def plot_drawdowns(
    results: dict[str, dict[str, BacktestResult]], output_path: Path, dpi: int
) -> None:
    """Plot portfolio drawdowns for every stock and strategy."""

    symbols = list(results)
    figure, axes = _axes_grid(symbols)
    for axis, symbol in zip(axes.flat, symbols):
        for strategy, result in results[symbol].items():
            axis.plot(
                result.history.index,
                result.history["drawdown"],
                label=strategy,
                linewidth=1.1,
            )
        axis.set_title(symbol)
        axis.set_ylabel("Drawdown")
        axis.grid(alpha=0.25)
        axis.legend(fontsize=8)
    figure.suptitle("A-share Strategy Drawdowns", fontsize=14)
    figure.supxlabel("Date")
    figure.tight_layout()
    figure.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(figure)


def plot_rolling_sharpe(
    results: dict[str, dict[str, BacktestResult]],
    output_path: Path,
    window: int,
    annualization_factor: int,
    dpi: int,
) -> None:
    """Plot trailing annualized Sharpe ratios without future observations."""

    symbols = list(results)
    figure, axes = _axes_grid(symbols)
    scale = math.sqrt(annualization_factor)
    for axis, symbol in zip(axes.flat, symbols):
        for strategy, result in results[symbol].items():
            returns = result.history["strategy_return"]
            mean = returns.rolling(window, min_periods=window).mean()
            standard_deviation = returns.rolling(window, min_periods=window).std(ddof=1)
            rolling = mean.div(standard_deviation.replace(0.0, np.nan)) * scale
            axis.plot(rolling.index, rolling, label=strategy, linewidth=1.0)
        axis.axhline(0.0, color="black", linewidth=0.7, alpha=0.5)
        axis.set_title(symbol)
        axis.set_ylabel(f"{window}-day Sharpe")
        axis.grid(alpha=0.25)
        axis.legend(fontsize=8)
    figure.suptitle("Rolling Sharpe Ratios", fontsize=14)
    figure.supxlabel("Date")
    figure.tight_layout()
    figure.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(figure)


def main() -> int:
    """Run the configured research workflow and write project-local outputs."""

    configure_logging()
    args = parse_args()
    config = load_config()
    configured_symbols = [item["code"] for item in config["data"]["symbols"]]
    symbols = args.symbols or configured_symbols
    unknown = sorted(set(symbols) - set(configured_symbols))
    if unknown:
        logging.error("Symbols are not configured in default.yaml: %s", unknown)
        return 2

    loader = AShareDataLoader(config["data"])
    all_results: dict[str, dict[str, BacktestResult]] = {}
    metric_rows: list[dict[str, Any]] = []
    try:
        for symbol in symbols:
            data = loader.load(symbol)
            symbol_results = run_symbol(symbol, data, config)
            all_results[symbol] = symbol_results
            for result in symbol_results.values():
                metric_rows.extend(
                    evaluate_periods(
                        result,
                        config["research"],
                        config["backtest"],
                    )
                )
            logging.info("Backtests complete for %s", symbol)
    except (MarketDataError, ValueError, TypeError) as exc:
        logging.exception("Backtest aborted: %s", exc)
        return 1

    metrics = pd.DataFrame(metric_rows, columns=METRIC_COLUMNS)
    metrics_path = RESULTS_DIR / "metrics.csv"
    metrics.to_csv(metrics_path, index=False, encoding="utf-8-sig")

    visualization = config["visualization"]
    dpi = int(visualization["dpi"])
    plot_equity_curves(all_results, RESULTS_DIR / "equity_curve.png", dpi)
    plot_drawdowns(all_results, RESULTS_DIR / "drawdown.png", dpi)
    plot_rolling_sharpe(
        all_results,
        RESULTS_DIR / "rolling_sharpe.png",
        window=int(visualization["rolling_sharpe_window"]),
        annualization_factor=int(config["backtest"]["annualization_factor"]),
        dpi=dpi,
    )
    logging.info("Metrics saved to %s", metrics_path)
    logging.info("Charts saved to %s", RESULTS_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
