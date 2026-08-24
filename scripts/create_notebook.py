"""Create the reproducible strategy research notebook with nbformat."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.paths import configure_runtime_environment  # noqa: E402

configure_runtime_environment()

import nbformat as nbf  # noqa: E402


def main() -> None:
    """Write a reader-facing analysis notebook under ``notebooks/``."""

    notebook = nbf.v4.new_notebook()
    notebook["metadata"] = {
        "kernelspec": {
            "display_name": "Python 3 (ai-investment-backtest-lab)",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python", "version": "3.12"},
    }
    notebook["cells"] = [
        nbf.v4.new_markdown_cell(
            "# Strategy Research: Momentum vs Mean Reversion\n\n"
            "A reproducible analysis report for five configurable Chinese A-share stocks."
        ),
        nbf.v4.new_markdown_cell(
            "## tl;dr\n\n"
            "This notebook compares Buy & Hold, Momentum, and Mean Reversion using "
            "front-adjusted daily data, delayed signals, and explicit transaction costs. "
            "Run all cells to populate evidence-backed results; historical performance is "
            "not a forecast or investment recommendation."
        ),
        nbf.v4.new_markdown_cell(
            "## 1. Research Question\n\n"
            "Do Momentum and Mean Reversion behave differently across the configured stocks, "
            "and does that behavior persist from the 2018–2022 research period into the "
            "2023–latest out-of-sample period?"
        ),
        nbf.v4.new_markdown_cell(
            "## 2. Context & Methods\n\n"
            "### Key Assumptions\n\n"
            "- Signals use information available at each close and take effect one trading day later.\n"
            "- The portfolio is long or cash, allows fractional shares, and uses close-to-close returns.\n"
            "- Commission and slippage are proportional to one-way turnover.\n"
            "- AKShare front-adjusted prices are used; downloaded CSVs remain project-local.\n"
            "- The fixed stock list has survivorship/selection bias and is not a market-wide universe."
        ),
        nbf.v4.new_markdown_cell("### 2.1 Project-local setup"),
        nbf.v4.new_code_cell(
            "from pathlib import Path\n"
            "import sys\n\n"
            "PROJECT_ROOT = Path.cwd().resolve()\n"
            "if PROJECT_ROOT.name == 'notebooks':\n"
            "    PROJECT_ROOT = PROJECT_ROOT.parent\n"
            "assert (PROJECT_ROOT / 'config' / 'default.yaml').exists(), 'Run from the project root or notebooks directory'\n"
            "if str(PROJECT_ROOT) not in sys.path:\n"
            "    sys.path.insert(0, str(PROJECT_ROOT))\n\n"
            "from src.paths import configure_runtime_environment, load_config\n"
            "configure_runtime_environment()\n\n"
            "import matplotlib.pyplot as plt\n"
            "import pandas as pd\n"
            "from src.backtester import Backtester\n"
            "from src.data_loader import AShareDataLoader\n"
            "from src.metrics import evaluate_backtest\n"
            "from src.strategies import buy_and_hold_signals, momentum_signals, mean_reversion_signals\n\n"
            "config = load_config()\n"
            "symbols = [item['code'] for item in config['data']['symbols']]\n"
            "symbols"
        ),
        nbf.v4.new_markdown_cell("## 3. Data\n\nLoad only real CSVs created by `scripts/download_data.py`."),
        nbf.v4.new_code_cell(
            "loader = AShareDataLoader(config['data'])\n"
            "market_data = {symbol: loader.load(symbol) for symbol in symbols}\n"
            "data_coverage = pd.DataFrame([\n"
            "    {'symbol': symbol, 'rows': len(frame), 'start': frame.index.min().date(), 'end': frame.index.max().date()}\n"
            "    for symbol, frame in market_data.items()\n"
            "])\n"
            "data_coverage"
        ),
        nbf.v4.new_code_cell("market_data[symbols[0]].head()"),
        nbf.v4.new_markdown_cell(
            "## 4. Strategy Logic\n\n"
            "- **Buy & Hold:** benchmark that remains invested.\n"
            "- **Momentum:** hold when lookback return is positive and the fast moving average exceeds the slow moving average.\n"
            "- **Mean Reversion:** enter after a sufficiently negative rolling z-score and exit after reversion above the configured threshold."
        ),
        nbf.v4.new_code_cell(
            "backtester = Backtester(config['backtest'])\n"
            "all_results = {}\n"
            "for symbol, frame in market_data.items():\n"
            "    signals = {\n"
            "        'Buy & Hold': buy_and_hold_signals(frame),\n"
            "        'Momentum': momentum_signals(frame, config['strategies']['momentum']),\n"
            "        'Mean Reversion': mean_reversion_signals(frame, config['strategies']['mean_reversion']),\n"
            "    }\n"
            "    all_results[symbol] = {\n"
            "        name: backtester.run(frame, signal, name, symbol)\n"
            "        for name, signal in signals.items()\n"
            "    }\n"
            "len(all_results)"
        ),
        nbf.v4.new_markdown_cell("## 5. Backtest & Evaluation"),
        nbf.v4.new_code_cell(
            "periods = {\n"
            "    'in_sample': (pd.Timestamp(config['research']['in_sample_start']), pd.Timestamp(config['research']['in_sample_end'])),\n"
            "    'out_of_sample': (pd.Timestamp(config['research']['out_of_sample_start']), pd.Timestamp.max),\n"
            "}\n"
            "metric_rows = []\n"
            "for symbol, strategy_results in all_results.items():\n"
            "    for strategy, result in strategy_results.items():\n"
            "        for period, (start, end) in periods.items():\n"
            "            history = result.history.loc[start:end]\n"
            "            if len(history) < 2:\n"
            "                continue\n"
            "            values = evaluate_backtest(history, config['backtest']['annualization_factor'], config['backtest']['risk_free_rate'])\n"
            "            metric_rows.append({'symbol': symbol, 'strategy': strategy, 'period': period, **values})\n"
            "notebook_metrics = pd.DataFrame(metric_rows)\n"
            "notebook_metrics.round(4)"
        ),
        nbf.v4.new_markdown_cell("## 6. Visualization"),
        nbf.v4.new_code_cell(
            "fig, axes = plt.subplots(len(symbols), 2, figsize=(14, 4 * len(symbols)), squeeze=False)\n"
            "for row, symbol in enumerate(symbols):\n"
            "    for strategy, result in all_results[symbol].items():\n"
            "        equity = result.history['equity']\n"
            "        axes[row, 0].plot(equity.index, equity / equity.iloc[0], label=strategy)\n"
            "        axes[row, 1].plot(result.history.index, result.history['drawdown'], label=strategy)\n"
            "    axes[row, 0].set_title(f'{symbol} — Normalized Equity')\n"
            "    axes[row, 1].set_title(f'{symbol} — Drawdown')\n"
            "    for axis in axes[row]:\n"
            "        axis.grid(alpha=0.25)\n"
            "        axis.legend(fontsize=8)\n"
            "fig.tight_layout();"
        ),
        nbf.v4.new_markdown_cell(
            "## 7. Failure Analysis\n\n"
            "The table below locates the worst drawdown for each full-period run. "
            "Use the surrounding chart and market context to distinguish a strategy failure from ordinary volatility."
        ),
        nbf.v4.new_code_cell(
            "failure_rows = []\n"
            "for symbol, strategy_results in all_results.items():\n"
            "    for strategy, result in strategy_results.items():\n"
            "        worst_date = result.history['drawdown'].idxmin()\n"
            "        failure_rows.append({\n"
            "            'symbol': symbol,\n"
            "            'strategy': strategy,\n"
            "            'max_drawdown': result.history.loc[worst_date, 'drawdown'],\n"
            "            'worst_date': worst_date.date(),\n"
            "        })\n"
            "pd.DataFrame(failure_rows).sort_values('max_drawdown').round(4)"
        ),
        nbf.v4.new_markdown_cell(
            "### Interpreting failure modes\n\n"
            "- Momentum often whipsaws in range-bound markets because trends reverse before costs are recovered.\n"
            "- Mean Reversion can keep buying weakness during persistent trends; a low z-score is not a guaranteed floor.\n"
            "- A favorable in-sample result that weakens out of sample is evidence to investigate overfitting or regime change, not a prompt to tune against the test period."
        ),
        nbf.v4.new_markdown_cell(
            "## 8. Conclusion & Takeaways\n\n"
            "Compare the executed in-sample and out-of-sample tables before drawing conclusions. "
            "These historical observations can describe how the rules behaved under the sampled stocks, dates, and costs; "
            "they cannot establish future profitability. The small, fixed universe, simplified execution, data-source assumptions, "
            "and market regime changes limit generalization."
        ),
    ]

    output = PROJECT_ROOT / "notebooks" / "strategy_research.ipynb"
    nbf.write(notebook, output)
    print(f"Notebook written to {output}")


if __name__ == "__main__":
    main()
