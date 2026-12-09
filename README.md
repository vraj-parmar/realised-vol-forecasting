# Realised volatility forecasting

Work in progress.

**Question.** Do models built on intraday realised variance (HAR) forecast daily
equity index volatility better than GARCH models built on daily returns? And
does a better forecast keep a volatility-targeted position closer to its risk
target?

**Data.** 1-minute bars for S&P 500 and Nasdaq-100 index CFDs from HistData
(not included in this repository).

**Method, in brief.**

- Daily realised variance is estimated from intraday returns, with checks for
  missing data, time-zone errors and microstructure noise.
- Nine forecasting models are compared: the random walk, a rolling mean, EWMA,
  GARCH, GJR-GARCH and four HAR variants. The forecast horizons are 1, 5 and 22
  days.
- The comparison is walk-forward on pre-registered data splits. Forecasts are
  scored with the QLIKE and MSE losses, and compared with Diebold–Mariano
  tests, the Model Confidence Set and block-bootstrap intervals.
- The volatility-targeting step is a research exercise that measures what the
  forecasts are worth. It is not a trading strategy.

## Project website

`site/index.html` is a self-contained page that walks through the whole
project: the data pipeline, realised measures, models, the evaluation design,
results with interactive charts, volatility targeting, every decision with the
alternatives rejected, and the learning notes. Open it in a browser (no server
needed). Rebuild it from the results with:

```bash
uv run python -m realised_vol.site
```

It embeds only aggregated results, no raw data.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
```

Set `CVP_DATA_DIR` to the folder holding `raw/` and `processed/` if the data do
not sit in `../data/`.

## Documentation

- `docs/decision-log.md`: decisions and the fixed data splits
- `docs/experiment-log.md`: every variant tried
- `docs/data-quality.md`: data faults and corrections
- `docs/learning/`: study notes
