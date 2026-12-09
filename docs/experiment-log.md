# Experiment log

Every variant tried is recorded here, including failures, so that the total
number of trials is known when results are judged.

**Trials so far: 0.** Pre-registered and frozen on 2026-12-09 (tag
`pre-registration`): models M1–M9 at horizons 1, 5 and 22 days on `nsxusd` and
`spxusd`, plus the volatility-targeting comparison. Each run of these is logged
below as it happens.

| ID | Date | Split | What was tried | Result | Decision (continue / adapt / abandon) |
|---|---|---|---|---|---|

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
