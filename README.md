# AI Investment Backtest Lab

> A lightweight Python research framework for studying momentum and mean-reversion strategies in the Chinese A-share market.

This portfolio project follows a complete, reproducible research loop: real market data → signals → cost-aware portfolio simulation → evaluation → visualization → failure analysis. It favors transparent rules over black-box prediction and never treats a backtest as a promise of future profit.

## Why this project

I want to explore how AI and data tools can help ordinary investors:

- process information more consistently;
- test assumptions against historical evidence;
- understand risk and uncertainty;
- build their own judgment.

The goal is decision support—not letting AI make investment decisions for the user. The project is intentionally small enough for a reviewer to understand quickly, while still demonstrating Python engineering, quantitative reasoning, experimental design, and product judgment.

## Features

- Downloads real front-adjusted A-share daily OHLCV data through AKShare, with an explicit Eastmoney-to-Sina endpoint fallback.
- Keeps symbols, dates, strategy parameters, transaction costs, and research periods in YAML.
- Implements the backtest engine and portfolio accounting directly with pandas.
- Delays every signal by one trading day to prevent same-bar look-ahead bias.
- Models commission and slippage on one-way portfolio turnover.
- Compares Buy & Hold, Momentum, and Mean Reversion across five stocks.
- Separates 2018–2022 research results from 2023–latest out-of-sample results.
- Exports a metrics table, equity curves, drawdowns, and rolling Sharpe charts.
- Includes focused unit tests and a reproducible research notebook.
- Constrains data, caches, temporary files, logs, environments, and results to the project directory.

## Architecture

```mermaid
flowchart TD
    A[Market Data] --> B[Data Loader]
    B --> C[Strategy]
    C --> D[Signal]
    D --> E[Portfolio / Transaction Cost]
    E --> F[Backtester]
    F --> G[Evaluation]
    G --> H[Visualization / Analysis]
```

The strategy layer only creates target positions. The portfolio layer applies the one-day delay, calculates turnover and costs, and produces daily equity. This separation makes timing assumptions testable and keeps evaluation independent from individual strategy rules.

## Strategies

### Buy & Hold

The benchmark enters on the first tradable day after the initial signal and remains invested. It pays the same configured entry cost as active strategies.

### Momentum

The portfolio holds the stock when both conditions are true:

1. the configured lookback return is positive; and
2. the fast moving average is above the slow moving average.

Default parameters: 20-day return, 20-day fast MA, 60-day slow MA.

### Mean Reversion

A rolling z-score drives a long/cash state machine:

- enter when z-score is below `-1.5`;
- remain invested while the position is open;
- exit when z-score rises above `0.0`.

The default rolling window is 20 trading days. A low z-score is treated as a rule input, not proof that the asset is “cheap.”

## Signal timing and costs

All indicators at date *t* are calculated only from information available through the close of *t*. Their target position is shifted by one trading day before returns are calculated. This explicit delay prevents a strategy from earning the same price move that created its signal.

The default one-way cost is:

```text
commission  0.03%
slippage    0.02%
total       0.05% per unit of turnover
```

Transaction costs matter because active strategies trade more often. Ignoring them systematically favors high-turnover rules and can turn a weak idea into an apparently profitable backtest.

## Metrics

| Metric | Interpretation |
|---|---|
| Total Return | Cumulative return over the selected period |
| CAGR | Annualized compound growth rate |
| Annualized Volatility | Daily return variability scaled by √252 |
| Sharpe Ratio | Annualized excess return per unit of total volatility |
| Maximum Drawdown | Worst peak-to-trough equity decline |
| Calmar Ratio | CAGR divided by absolute maximum drawdown |
| Win Rate | Share of non-zero daily strategy returns that are positive |
| Turnover | Cumulative absolute one-way position changes |
| Number of Trades | Dates on which the target position changes |
| Sortino Ratio | Annualized excess return per unit of downside deviation |

Definitions live in [`src/metrics.py`](src/metrics.py) and include docstrings and unit tests.

## Project structure

```text
ai-investment-backtest-lab/
├── config/default.yaml
├── data/                       # real downloaded CSVs; ignored by Git
├── logs/                       # runtime logs; ignored by Git
├── notebooks/strategy_research.ipynb
├── results/                    # generated CSV/PNG files; ignored by Git
├── scripts/
│   ├── create_notebook.py
│   ├── download_data.py
│   └── run_backtest.py
├── src/
│   ├── strategies/
│   │   ├── buy_and_hold.py
│   │   ├── momentum.py
│   │   └── mean_reversion.py
│   ├── backtester.py
│   ├── data_loader.py
│   ├── metrics.py
│   ├── paths.py
│   └── portfolio.py
├── tests/
├── .gitignore
├── LICENSE
├── pytest.ini
└── requirements.txt
```

## Quick Start

Python 3.11–3.13 is recommended. The commands below use the required project directory and redirect installation/runtime artifacts into it.

```powershell
cd "H:\自己研究的东西\AAAquantgithub"
python -m venv "H:\自己研究的东西\AAAquantgithub\.venv"
```

Activate the environment and set project-local cache and temporary paths before installing dependencies:

```powershell
& "H:\自己研究的东西\AAAquantgithub\.venv\Scripts\Activate.ps1"
$env:PIP_CACHE_DIR="H:\自己研究的东西\AAAquantgithub\.cache\pip"
$env:TMP="H:\自己研究的东西\AAAquantgithub\.tmp"
$env:TEMP="H:\自己研究的东西\AAAquantgithub\.tmp"
$env:MPLCONFIGDIR="H:\自己研究的东西\AAAquantgithub\.cache\matplotlib"
$env:JUPYTER_CONFIG_DIR="H:\自己研究的东西\AAAquantgithub\.cache\jupyter"
$env:JUPYTER_DATA_DIR="H:\自己研究的东西\AAAquantgithub\.cache\jupyter\data"
$env:JUPYTER_RUNTIME_DIR="H:\自己研究的东西\AAAquantgithub\.tmp\jupyter-runtime"
$env:IPYTHONDIR="H:\自己研究的东西\AAAquantgithub\.cache\ipython"
pip install -r requirements.txt
```

Download real data, run tests, and execute the backtest:

```powershell
python scripts/download_data.py
pytest
python scripts/run_backtest.py
```

To run only configured symbols of interest:

```powershell
python scripts/download_data.py --symbols 600519 000001
python scripts/run_backtest.py --symbols 600519 000001
```

Launch the notebook from the project root:

```powershell
python -m jupyter lab notebooks/strategy_research.ipynb
```

Or execute it non-interactively from top to bottom:

```powershell
python -m jupyter nbconvert --execute --to notebook --inplace notebooks/strategy_research.ipynb
```

## Data and outputs

- **Downloaded market data:** `H:\自己研究的东西\AAAquantgithub\data\<symbol>.csv`
- **Metrics:** `H:\自己研究的东西\AAAquantgithub\results\metrics.csv`
- **Charts:** `equity_curve.png`, `drawdown.png`, and `rolling_sharpe.png` in `results\`
- **Logs:** `download_data.log` and `run_backtest.log` in `logs\`
- **Virtual environment:** `.venv\`
- **Caches:** `.cache\`
- **Temporary/runtime files:** `.tmp\`

The application never searches for data outside the project. If a configured CSV is missing, the backtest stops with an explicit instruction to run the downloader.

AKShare endpoints depend on upstream data providers and may temporarily fail. The downloader first uses the Eastmoney history endpoint and, when enabled in YAML, falls back to AKShare's Sina daily endpoint. Failures are logged in the project-local `logs` directory; no synthetic prices or fabricated results are substituted. Re-run `python scripts/download_data.py` after connectivity recovers.

## Example Results

The framework was validated locally on real AKShare front-adjusted data through **2026-08-24**. `results/metrics.csv` contained 45 rows: five stocks × three strategies × three periods. The table below reports the arithmetic mean of the five per-stock out-of-sample metrics from 2023-01-01 onward; it is a research summary, not the return of a tradable combined portfolio.

| Strategy | Mean total return | Mean Sharpe | Mean max drawdown | Position changes |
|---|---:|---:|---:|---:|
| Buy & Hold | 30% | 0.35 | -37% | 0* |
| Momentum | -9% | -0.23 | -34% | 261 |
| Mean Reversion | 18% | 0.41 | -19% | 235 |

\*Buy & Hold entered before the out-of-sample boundary, so it had no position change *inside* that reporting window.

With the frozen defaults, Momentum did not generalize well in this period; Mean Reversion had lower average drawdown but still varied materially by stock. This is a useful negative result, not a prompt to optimize parameters against the test set.

### Equity Curves

The curves are normalized to 1.0 at the beginning of each stock's available history so strategies can be compared on the same scale.

![Normalized equity curves for Buy & Hold, Momentum, and Mean Reversion](docs/images/equity_curve.png)

### Drawdowns

Drawdown measures the decline from each strategy's previous equity peak and makes the depth and duration of losses visible.

![Drawdown comparison for Buy & Hold, Momentum, and Mean Reversion](docs/images/drawdown.png)

### Rolling Sharpe Ratios

The trailing 126-trading-day Sharpe ratio highlights how risk-adjusted performance changes across market regimes.

![Rolling Sharpe ratio comparison](docs/images/rolling_sharpe.png)

The generated charts compare all three strategies for each configured stock. Raw datasets and routine outputs remain ignored by Git; these three curated figure snapshots are versioned under `docs/images/` for portfolio review.

Interpret relative performance together with turnover and drawdown. A strategy that improves headline return but requires far more trading or suffers unstable out-of-sample behavior is not automatically better.

## Research Notes

The primary research split is fixed before reviewing results:

- **Research / in-sample:** 2018-01-01 through 2022-12-31
- **Out of sample:** 2023-01-01 through the latest downloaded trading day

Indicators are calculated on the full prior history before period metrics are sliced. This preserves the required rolling warm-up without leaking future observations. The test period should be used to evaluate a frozen hypothesis, not repeatedly retuned until it looks favorable.

The notebook follows the research question → data → logic → backtest → evaluation → visualization → failure analysis → conclusion flow. It explicitly asks when and why each strategy failed rather than presenting only the best chart.

## Limitations

- **Overfitting:** Repeated parameter tuning can fit historical noise rather than a persistent effect. A single train/test split reduces but does not eliminate this risk.
- **Look-ahead bias:** Using future or same-bar unavailable information inflates results. Signals here are delayed by one day, but the close-to-close execution model remains a simplification.
- **Survivorship and selection bias:** The five currently known stocks are a hand-picked demonstration universe, not a point-in-time list of all investable A-shares.
- **Transaction costs:** Commission and slippage are modeled, but taxes, limit-up/limit-down execution, suspension, liquidity, market impact, and minimum lot sizes are not.
- **Regime change:** Relationships observed in one policy, rate, volatility, or market regime may disappear in another.
- **Data assumptions:** Front-adjusted data is useful for return research but depends on the upstream provider’s adjustment methodology and revisions.
- **Execution assumptions:** Fractional shares and daily close-to-close returns simplify real A-share trading constraints.
- **Statistical scope:** Five stocks and one fixed parameter set are insufficient to establish a general market anomaly.

## Cache cleanup

Run these commands only from `H:\自己研究的东西\AAAquantgithub`. They remove reproducible project-local caches and temporary files, not source code or downloaded market data:

```powershell
cd "H:\自己研究的东西\AAAquantgithub"
Remove-Item -LiteralPath ".cache" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath ".tmp" -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force ".cache", ".tmp" | Out-Null
```

Do not configure this project to read or write data, caches, logs, temporary files, or results outside its root directory.

## Disclaimer

This project is for research and educational purposes only. It does not constitute investment advice, a recommendation, or a guarantee of future performance. Historical backtest results do not imply future returns. Users remain responsible for their own decisions and for validating data, assumptions, risks, and execution constraints.
