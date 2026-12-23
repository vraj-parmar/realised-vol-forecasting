# Realised volatility forecasting

A complete, pre-registered comparison of HAR and GARCH volatility forecasts on
Nasdaq-100 and S&P 500 index CFDs, 2010 to 2026.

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

## Results

All comparisons were fixed in advance (`docs/pre-registration.md`, Git tag
`pre-registration`) and run once: validation 2020–2023 (trial T1), volatility
targeting (T2), and a single holdout run 2024 to November 2026 (T3, tag
`holdout-run`).

**Verdict: "HAR beats GARCH" is not supported.** The pre-registered criteria
required the HAR model to beat both GARCH(1,1) and GJR-GARCH significantly.

Mean QLIKE loss, Nasdaq-100, 1-day horizon (lower is better):

| Model | Validation | Holdout |
|---|---|---|
| Random walk | 0.365 | 0.554 |
| GARCH(1,1) | 0.280 | 0.356 |
| GJR-GARCH | 0.285 | **0.315** |
| HAR, levels | 0.264 | 0.323 |
| HAR, logs | **0.257** | 0.326 |
| SHAR (bad and good variance) | 0.261 | **0.314** |

- HAR clearly beats the naive forecasts and usually beats GARCH(1,1); in the
  holdout the gain over GARCH(1,1) is significant on both indices.
- HAR does not beat GJR-GARCH: the two cannot be told apart in validation, and
  GJR-GARCH is ahead in the holdout.
- Models that treat falls differently (GJR-GARCH, SHAR) are strongest on the
  most volatile days.
- In volatility targeting at 10%, GARCH kept risk slightly closer to the target
  than HAR in both periods (not significant): HAR's forecasts were good at
  timing but sat below the realised level, so its positions ran slightly large.

Details: `docs/validation-results.md`, `docs/holdout-results.md`. Every decision
and the alternatives rejected: `docs/decision-log.md`. Every trial:
`docs/experiment-log.md`.

## Project website

`site/index.html` walks through the whole project: the data pipeline,
realised measures, models, the evaluation design, results with interactive
charts, volatility targeting, implied volatility and the wider field, every
decision with the alternatives rejected, the learning notes and a 59-question
interview drill. Serve the repository folder and open the site:

```bash
python3 -m http.server
```

then go to `http://localhost:8000/site/`. The notes and the drill are read
from `docs/learning/` (rendered by `site/notes.js`), so they need the site to
be served; everything else also works when `site/index.html` is opened
directly. Rebuild the page from the results with:

```bash
uv run python -m realised_vol.site
```

It embeds only aggregated results, no raw data, and no copy of the notes.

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
- `docs/learning/`: thirteen study notes, from the basics up
- `docs/pre-registration.md`: the frozen plan
- `docs/validation-results.md`, `docs/holdout-results.md`: the results
