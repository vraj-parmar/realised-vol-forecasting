# Decision log

Each entry records what was decided, why, and when. Decisions are not edited
afterwards; a change becomes a new entry that refers to the old one.

## D001 — Project scope (2026-12-08)

- **Question.** Do models built on intraday realised variance (the HAR family)
  forecast daily index volatility better than GARCH models built on daily returns?
  And does a better forecast keep a volatility-targeted position closer to its
  risk target?
- **Instruments.** `spxusd` (S&P 500 CFD) and `nsxusd` (Nasdaq-100 CFD) from
  HistData. Which one is the main series is decided in stage 1, from the coverage
  numbers.
- **Forecast horizons.** 1, 5 and 22 trading days.
- **Out of scope.** Trading the forecasts. The volatility-targeting step uses a
  simple multi-day trend benchmark and is **research only, not a strategy to
  trade**. It exists only to measure the economic value of the forecasts.

## D002 — Fixed data splits (2026-12-08)

Fixed before any data were analysed. The same dates as the earlier
`index-open-research` project, whose holdout has never been used for return
analysis.

| Split | New York trading dates | Use |
|---|---|---|
| Development | 2010-11-01 to 2019-12-31 | Building and debugging, choice of sampling interval, model checks |
| Validation | 2020-01-01 to 2023-12-31 | The single pre-registered model comparison. Includes the Covid crash (March 2020) and the 2022 bear market. |
| Holdout | 2024-01-01 to 2026-11-30 | One final run after everything is frozen. Before that, it may be checked for data faults only. |

- Walk-forward testing runs inside these splits. A fitting window may reach back
  into earlier splits; that is not look-ahead.
- The development split starts at the first usable day in the data. The nominal
  start, 2010-11-01, will be confirmed by the file inventory in stage 1.
- The dates are coded in `src/realised_vol/config.py`.

## D003 — Research rules (2026-12-08)

1. Adapt only on development and validation data. Use the holdout once, after
   the method is frozen.
2. Write the models, horizons, losses and success criteria in
   `docs/pre-registration.md` before looking at any forecast results. Never change
   them after seeing results; a new idea becomes a new, numbered and logged
   variant.
3. Record every variant in `docs/experiment-log.md` and report the total number
   of trials.
4. No look-ahead: a forecast for day t+1 uses only information available at the
   16:00 New York close of day t.
5. Charge transaction costs in the volatility-targeting step.
6. A negative result is reported plainly. Nothing is tuned until it wins.
7. After each experiment, record whether to continue, adapt or abandon.

## D004 — Data handling (2026-12-08)

- A fresh pipeline built from the raw HistData files. No code or processed data
  from earlier projects is reused; their findings are treated as claims to
  re-check.
- Raw files are verified against the SHA-256 manifest before use and are never
  modified.
- The data root is set by `CVP_DATA_DIR` (default: the workspace `data/`
  folder). Processed output goes only to
  `data/processed/realised-vol-forecasting/` and is reproducible from raw with
  one command.
- No data are committed. Test fixtures are synthetic.
- Bad data are flagged and documented in `docs/data-quality.md`, never dropped
  silently. Missing prices are never interpolated; the only filling is
  previous-tick sampling, which is documented.

## D005 — Tooling (2026-12-08)

- Python 3.12 managed by uv, with the project's own `.venv`.
- Dependencies: numpy, pandas, pyarrow, scipy, statsmodels, arch 9.0.0 and
  matplotlib. Each was checked to install from a pre-built x86_64 macOS wheel.
- pytest for tests; ruff for linting and formatting (line length 88).

## D006 — File clock (2026-12-08)

- **Decision.** Files dated before 2019-01-01 use New York local time. Files from
  2019-01-01 use UTC−5 while Europe is on winter time and UTC−4 while Europe is
  on summer time. Coded in `src/realised_vol/clock.py`.
- **Evidence.** The 18:00 New York reopen and the 08:30 jobs-report release both
  land at the right New York time under this rule, including in the mismatch
  weeks where the candidate rules disagree (`docs/data-quality.md`, stage 1.2).
  HistData's documented fixed UTC−5 is rejected.
- **Switch date.** Any date from 2018-11-05 to 2019-03-09 gives identical
  results; 2019-01-01 matches the file boundary.
- **Non-existent and ambiguous times** become NaT. None occur in the data.
- **Fault F1** (repeated Sunday hour): the second, identical copy is dropped.

## D007 — Trading days and the US calendar (2026-12-08)

- **Trading day.** Day t is the overnight period (previous trading day's cash
  close to 09:30 New York time) plus the cash session (09:30 to 16:00, or 13:00
  on early-close days). Weekends and holidays are not trading days; the next
  overnight period stretches over them.
- **Calendar.** Rule-based NYSE calendar in `src/realised_vol/calendar.py`:
  the ten holiday rules (Juneteenth from 2022), the Saturday/Sunday observance
  rule with the 31 December exception, three early-close rules, and one-off
  closures on 29–30 October 2012, 5 December 2018 and 9 January 2025.
- **Check.** Yearly trading-day counts match the published NYSE counts, and every
  holiday and early close is confirmed by the data (`docs/data-quality.md`,
  stage 1.3).
- **Early-close days: option A, keep and flag** (owner's choice, 2026-12-08).
  They are normal trading days with a 210-minute cash session (09:30–13:00),
  marked by an `early_close` flag. Coverage is judged against 210 minutes. The
  afternoon falls into the next day's overnight return, so close-to-close risk
  is still fully measured. The flag allows a robustness check (results with
  and without these days). Options B (mark unusable) and C (scale up by
  390/210) were rejected: B leaves holes in the HAR averages; C invents data.

## D008 — Usable-day rule (2026-12-08)

- **Decision (owner's choice): rule R3.** A trading day is usable if its cash
  session has at least 80% of its minutes (390, or 210 on early closes), no run
  of missing minutes longer than 15 minutes, and a price no more than 5 minutes
  old at 09:29 and at the close. Fixed before any realised variance was
  computed. Coded in `src/realised_vol/coverage.py` (`usable` column).
- **Why.** The longest-gap limit rejects real outages. A 95% coverage threshold
  (rule R1) would reject a third of `spxusd` development days whose only problem
  is scattered single minutes with no new quote, where carrying the price
  forward is exact. For `nsxusd` the choice makes almost no difference.
- **Usable days:**

  | | Development | Validation | Holdout |
  |---|---|---|---|
  | `nsxusd` | 2,278 of 2,297 (99.2%) | 888 of 1,006 (88.3%) | 716 of 721 (99.3%) |
  | `spxusd` | 2,155 of 2,297 (93.8%) | 889 of 1,006 (88.4%) | 717 of 721 (99.4%) |

- **Rejected:** R1 (≥ 95%, gap ≤ 15), R2 (≥ 80%, gap ≤ 10), R4 (≥ 80%, gap ≤ 30).
- **Open:** how models treat unusable days (gaps in the daily series) is decided
  with the model design in stage 3.

## D009 — Main index (2026-12-08)

- **Decision (owner's choice):** `nsxusd` (Nasdaq-100 CFD) is the main series
  for the model comparison. `spxusd` (S&P 500 CFD) is the robustness check, run
  through the same frozen pipeline.
- **Why.** `nsxusd` data are near-complete and consistent in every year (99.2%
  of development days usable). `spxusd` quotes updated less often before 2018,
  which can bias realised variance down through stale prices.
- **Known weakness.** The `nsxusd` bid–ask spread widened from about 0.25–0.5 to
  1.6–2.4 index points from 2020, adding bid-bounce noise. Stage 1.6 measures it.
- `config.MAIN_SYMBOL` holds the choice.

## D010 — Duplicate bars (2026-12-08, confirmed by the owner)

- **Exact duplicates** (same New York minute, same open, high, low and close):
  kept once. Removes fault F1, the replayed October hour (415 rows `spxusd`,
  420 rows `nsxusd`).
- **Conflicting duplicates** (same minute, different prices; fault F3, holdout
  only): **every version is dropped** and the minute counts as missing;
  previous-tick sampling then uses the bar before. 540 minutes (1,138 rows)
  for `nsxusd`, 10 minutes (20 rows) for `spxusd`, all in 2026.
- **Why.** There is no basis for choosing between versions: keeping the first or
  last would be a guess, and averaging would invent a price. Dropping them is
  the same treatment as any other missing minute and is covered by the
  usable-day rule. Usable-day counts are unchanged by it (D008 table).
- **Alternatives:** keep the first version; keep the last; mark every day with
  a conflict as unusable.
- Coded once in `src/realised_vol/bars.py`, which every later stage uses.

## D011 — Valid forecast target (2026-12-08, confirmed by the owner)

- **Proposal.** A day's total-variance target (cash realised variance plus the
  squared overnight return) is valid only if the day is usable (D008) **and**
  `overnight_ok` is true: the previous trading day's close price and today's
  09:30 price are each no more than 5 minutes old.
- **Why.** Rule R3 checks the freshness of a day's own open and close. The
  overnight return also needs the **previous** day's close; when the previous
  day was unusable, that price can be hours old. This affects 7 `nsxusd` and 4
  `spxusd` days in development and validation.
- **Rejected alternative:** the usable flag alone, accepting stale overnight
  returns on those days.
- Coded as the `target_ok` column of the daily tables.

## D012 — Stage 2 set-up (2026-12-09)

- **Estimators** (owner's code, `src/realised_vol/estimators.py`): RV, BV with
  the jump split, semivariances, and subsampled RV, each on one day's array of
  cash-session log returns. Coarser returns are built by adding up one-minute
  returns in blocks; shifted grids keep a shorter first and last block so the
  whole session is always covered.
- **Signature plot** (`src/realised_vol/signature.py`): development split only,
  `target_ok` normal-session days, intervals 1, 2, 3, 5, 6, 10, 13, 15, 26 and
  30 minutes (the divisors of 390 up to 30). Early-close days are left out of
  this plot because most intervals do not divide 210 minutes.
- **Rule for choosing the interval** (from the brief, fixed before the plot is
  drawn): the smallest interval at which the plot has flattened, judged on the
  main index (`nsxusd`) and checked on `spxusd`. Logged as its own decision once
  chosen, then frozen.
- **Stage 1 gate:** the owner started stage 2 before answering the stage 1
  interview questions; they remain open, with the stage 0 ones.

## D013 — Sampling interval and cash-session measure (2026-12-09, decided by the owner; frozen)

- **Evidence:** signature plot on development data (`reports/figures/signature_plot.png`;
  table in `docs/learning/02-realised-measures.md`, section 2.14). For the main
  index, subsampled RV at 5 minutes is +0.3% above the 10–30 minute plateau
  (1 minute: +2.9%); `spxusd` is +2.5% at 5 minutes and flattens near 10.
- **Decision:** Δ = 5 minutes, and **subsampled 5-minute RV** (average over the
  five one-minute offsets) as the cash-session measure for every model and
  target, for both indices. Bipower variation and semivariances on the
  5-minute grid starting at 09:30.
- **Why:** 5 minutes is the smallest interval at which the main index is flat,
  in both halves of the period. Subsampling has the same bias with less noise.
  The same Δ for both indices keeps the robustness check a true re-run of the
  frozen pipeline; `spxusd`'s known +2.5% level excess is a constant shift that
  affects every model's target alike.
- **Rejected:** 5-minute RV on one grid (noisier); 10-minute subsampled RV
  (removes the `spxusd` excess but costs precision on the main index).
- Frozen from here. Any other interval or measure is a logged, counted variant.

## Stage 2 status (2026-12-09)

- Estimators written (`src/realised_vol/estimators.py`), signature plot drawn,
  interval fixed (D013), measures table built (`src/realised_vol/measures.py`)
  for development and validation.
- Open for the stage 2 gate: the owner's answers to the interview questions for
  stages 0, 1 and 2.

## D014 — Pre-registration choices (2026-12-09, accepted by the owner)

The owner accepted all seven proposals in `docs/pre-registration.md`, section 10:
normal quasi-likelihood for GARCH; the missing-day input rules and a common
evaluation sample; $J = \max(\text{RV5} - \text{BV}, 0)$ without a test; the
overnight return counted as continuous in M8 and assigned by sign in M9; M6 and
M7 judged separately with a Holm adjustment; costs of half the spread plus 1
basis point; close-to-close returns on all trading days for GARCH and EWMA.
The document is frozen once the owner signs it off.

## D015 — Pre-registration signed and frozen (2026-12-09)

The owner signed `docs/pre-registration.md`. The commit is tagged
`pre-registration`. From here, any change to the models, horizons, losses,
success criteria or volatility-targeting rules is a numbered variant in
`docs/experiment-log.md`, counted as an extra trial. No forecast had been
produced or scored before this point.

## D016 — Holdout run frozen (2026-12-09)

The owner started stage 6. The pipeline is frozen at the commit tagged
`holdout-run`; the only change since the validation run is the plumbing that
reads the holdout files (commit `94b8d73`), with no change to any method. The
holdout is run once, and its results are reported whatever they show.
