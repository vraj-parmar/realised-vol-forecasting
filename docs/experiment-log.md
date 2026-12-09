# Experiment log

Every variant tried is recorded here, including failures, so that the total
number of trials is known when results are judged.

**Trials so far: 3** (T1, the pre-registered validation comparison: nine models, three horizons, two indices; T2, the pre-registered volatility-targeting comparison; T3, the single holdout run of both). Pre-registered and frozen on 2026-12-09 (tag
`pre-registration`): models M1–M9 at horizons 1, 5 and 22 days on `nsxusd` and
`spxusd`, plus the volatility-targeting comparison. Each run of these is logged
below as it happens.

| ID | Date | Split | What was tried | Result | Decision (continue / adapt / abandon) |
|---|---|---|---|---|---|
| T1 | 2026-12-09 | validation | The pre-registered comparison: M1–M9, horizons 1, 5 and 22, `nsxusd` and `spxusd`, code at commit `fbcbdcc` (tag `pre-registration` for the rules) | HAR beats GARCH **not shown** at 1 day on `nsxusd`: M7 lowest mean QLIKE (0.257 vs GARCH 0.280, GJR 0.285) but not significant after Holm (p 0.088 and 0.40), and GJR stays in the 90% MCS. Details: `docs/validation-results.md` | continue (no adaptation; stage 5 as registered) |
| T2 | 2026-12-09 | validation | The pre-registered volatility-targeting comparison (research only): forecasts M1, M3, M4 and M7 sizing the 16/64 trend rule, `nsxusd` and `spxusd`, code at commit `42e3773` | HAR does **not** improve targeting: GARCH has the smaller tracking gap (RMSE 2.05% vs 2.33% on `nsxusd`); gain interval includes zero on `nsxusd`, excludes it in GARCH's favour on `spxusd`. Details: `docs/validation-results.md` | continue to the holdout; no adaptation |
| T3 | 2026-12-09 | holdout | The single holdout run of the frozen pipeline (2024-01-02 to 2026-11-13): M1–M9 at 1, 5 and 22 days and the volatility-targeting comparison, `nsxusd` and `spxusd`, code at commit `94b8d73` (tag `holdout-run`) | Criteria **not met**: GJR-GARCH (QLIKE 0.315) and SHAR (0.314) ahead of log HAR (0.326) at 1 day on `nsxusd`; HAR beats GARCH(1,1) significantly but not GJR; GARCH again tracks the risk target slightly better (not significant). Details: `docs/holdout-results.md` | continue to the write-up |

## Development sanity checks (not trials)

### 2026-12-09: models M1–M5 on development origins

Run before the owner's HAR and loss code existed; no losses computed. Checks
only that the harness works and the forecasts are sensible.

| | `nsxusd` | `spxusd` |
|---|---|---|
| Development origins | 2,297 | 2,297 |
| 1-day forecasts, M1 and M2 | 2,277 | 2,122 |
| 1-day forecasts, M3 | 2,269 | 2,115 |
| 1-day forecasts, M4 and M5 (from the first fit, 2012-11-30) | 1,778 | 1,682 |
| Non-positive forecasts | 0 | 0 |
| GARCH fits converged (M4, M5) | 134 of 134 each | 134 of 134 each |
| GARCH persistence, range over fits | 0.94–0.97 | 0.94–0.98 |

Mean 1-day forecast divided by mean target, on development origins with both:

| | M1 | M2 | M3 | M4 | M5 |
|---|---|---|---|---|---|
| `nsxusd` | 1.000 | 1.007 | 1.094 | 1.091 | 1.144 |
| `spxusd` | 1.000 | 0.998 | 1.078 | 1.144 | 1.231 |

**Observation, recorded before any validation result.** The models fed daily
close-to-close returns (M3–M5) forecast above the total-variance target. On
valid development days, the mean squared close-to-close return is 7.6%
(`nsxusd`) and 8.2% (`spxusd`) above mean total variance, because the squared
cash-session return exceeds cash realised variance by 10% and 8%: 5-minute
returns within the day are slightly positively autocorrelated on average. This
is a feature of the data, not a bug. The pre-registration is frozen, so the
comparison is run as registered; the Mincer–Zarnowitz regressions will show the
level bias, and it will be discussed with the results. A rescaled GARCH would
be a new, numbered and counted variant.

The GARCH fits listed include month ends in the validation split (they serve
validation origins later); only their parameters were looked at, not any
forecast performance.

### 2026-12-09: all nine models on development origins (pipeline check)

Not a trial and not used to change anything: the pre-registration is frozen.
Run to check the whole pipeline end to end (`walkforward --split development`,
then `evaluate --split development --reps 1000`; validation will use the
registered 10,000 replications). No forecast was floored.

`nsxusd`, 1-day horizon, 1,757 common origins:

| | M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 | M9 |
|---|---|---|---|---|---|---|---|---|---|
| Mean QLIKE | 0.372 | 0.360 | 0.336 | 0.303 | 0.274 | 0.262 | **0.256** | 0.289 | 0.259 |
| Mean MSE, (%²)² | 1.88 | 1.73 | 1.58 | 1.36 | **1.13** | 1.38 | 1.34 | 1.38 | 1.40 |
| In 90% MCS (QLIKE) | no | no | no | no | yes | yes | yes | no | yes |

On development, the pre-registered criteria would **not** be met: M6 and M7
beat M1 and M4 clearly (Holm p < 0.0001) but not M5 (Holm p about 0.26), and
GJR-GARCH (M5) stays in the Model Confidence Set. On MSE, M5 is best. HAR-CJ
(M8) is the weakest HAR model, consistent with the noisy jump measure found in
stage 2. `spxusd` shows the same ordering at 1 day (M7 best on QLIKE, M5 in the
set). These are development results only; the verdict is decided on validation.
