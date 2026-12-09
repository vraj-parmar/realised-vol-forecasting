# Validation results (trial T1)

The single pre-registered comparison, run on 2026-12-09 on the validation split
(2020-01-01 to 2023-12-31), with the code at commit `fbcbdcc` and the rules
frozen under the tag `pre-registration`. Nothing was changed after seeing these
numbers. Files: `$CVP_DATA_DIR/processed/realised-vol-forecasting/evaluation/validation/`.

## Verdict (pre-registration §6)

**HAR beats GARCH: not shown.** Neither HAR model meets all three criteria on
the main index (`nsxusd`) at the 1-day horizon.

| Criterion | M6 (HAR, levels) | M7 (HAR, logs) |
|---|---|---|
| 1. Lower mean QLIKE than M1, M4 and M5 | yes | yes |
| 2. Diebold–Mariano significant against all three (Holm, 5%) | no: vs M4 p = 0.40, vs M5 p = 0.40 | no: vs M4 p = 0.088, vs M5 p = 0.40 |
| 3. In the 90% MCS, with M4 and M5 both out | no (M6 out; M5 in) | no (M7 in, but M5 in too) |

## Main index, 1-day horizon (865 common origins)

| | M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 | M9 |
|---|---|---|---|---|---|---|---|---|---|
| Mean QLIKE | 0.365 | 0.348 | 0.348 | 0.280 | 0.285 | 0.264 | **0.257** | 0.275 | 0.261 |
| Mean MSE, (%²)² | 9.00 | 8.58 | 12.28 | 7.06 | 6.45 | 6.32 | **6.23** | 6.42 | 6.27 |
| MCS p-value | 0.000 | 0.001 | 0.001 | 0.081 | 0.272 | 0.081 | 1.000 | 0.007 | 0.272 |
| In 90% MCS | | | | | yes | | yes | | yes |

Mean QLIKE difference, HAR minus rival, with 95% stationary-bootstrap interval:

| | vs M1 random walk | vs M4 GARCH | vs M5 GJR-GARCH |
|---|---|---|---|
| M6 | −0.101 (−0.142, −0.066) | −0.016 (−0.036, +0.004) | −0.021 (−0.068, +0.017) |
| M7 | −0.108 (−0.149, −0.073) | −0.023 (−0.041, −0.004) | −0.028 (−0.074, +0.009) |

What this says:

- **HAR clearly beats the naive forecasts** (random walk, rolling mean, EWMA).
- **Against GARCH, HAR is ahead on average but the gap is not reliable.**
  Log HAR is about 8% lower in QLIKE than GARCH (0.257 against 0.280); its
  interval against GARCH just excludes zero, but after the Holm adjustment for
  six tests the Diebold–Mariano p-value is 0.088. Against GJR-GARCH the
  interval includes zero.
- **On MSE**, no HAR model differs significantly from GARCH or GJR (all p > 0.2).

## Why the gap is not significant: calm against stressed

Mean QLIKE, 1-day horizon, `nsxusd`:

| | M4 GARCH | M5 GJR | M6 | M7 | M9 |
|---|---|---|---|---|---|
| Calm origins (778) | 0.214 | 0.212 | 0.186 | **0.183** | 0.185 |
| Stressed origins, top 10% of targets (87) | **0.866** | 0.935 | 0.956 | 0.914 | 0.945 |
| Covid window, 2020-02-20 to 2020-04-30 (41) | 0.554 | **0.385** | 0.505 | 0.506 | 0.494 |

HAR is better in calm markets, about 14% lower QLIKE. In the most volatile tenth
of days, GARCH is better, and in the Covid crash GJR-GARCH is clearly best. The
stressed days have losses four to five times larger, so they dominate the
uncertainty of the average difference. The validation period, with Covid and
the 2022 bear market, is unusually stress-heavy.

## Bias: Mincer–Zarnowitz (1-day, `nsxusd`)

Target regressed on forecast; a perfect forecast has slope 1 and intercept 0.

| | M1 | M3 | M4 | M5 | M6 | M7 | M9 |
|---|---|---|---|---|---|---|---|
| Slope b | 0.54 | 0.41 | 0.70 | 0.69 | 0.90 | **1.02** | 0.91 |
| Joint test p-value | 0.000 | 0.000 | 0.004 | 0.000 | 0.001 | 0.016 | 0.001 |

The HAR forecasts, M7 above all, are close to the right scale (slope near 1).
GARCH-type slopes near 0.7 mean their forecasts move too much and sit too high,
consistent with the level gap noted before any result (squared daily returns
average about 8% above total variance; experiment log, development checks).

## Other horizons and the S&P 500 check (reported, no verdict)

Mean QLIKE (lowest in bold) and the models in the 90% MCS:

| | M4 GARCH | M5 GJR | M6 | M7 | M9 | In the MCS |
|---|---|---|---|---|---|---|
| `nsxusd`, 5 days | 0.214 | 0.264 | 0.208 | **0.195** | 0.207 | M4, M5, M7 |
| `nsxusd`, 22 days | **0.168** | 0.197 | 0.212 | 0.174 | 0.211 | M2, M3, M4, M5, M7 |
| `spxusd`, 1 day | 0.346 | 0.356 | 0.316 | **0.309** | 0.313 | M5, M6, M7, M9 |
| `spxusd`, 5 days | 0.263 | 0.312 | 0.236 | **0.232** | 0.234 | M4–M9 |
| `spxusd`, 22 days | 0.178 | 0.205 | 0.182 | **0.161** | 0.182 | M3–M9 |

- Log HAR (M7) has the lowest mean QLIKE in five of the six cases; GARCH is
  lowest for `nsxusd` at 22 days.
- On the S&P 500 check at 1 day, M7 beats GARCH and GJR on QLIKE with intervals
  that exclude zero (−0.037 and −0.047), but GJR stays in the MCS, so the
  pattern matches the main index.
- HAR-CJ (M8) is the weakest HAR model throughout, as the noisy jump measure
  from stage 2 suggested.

## Decision: **continue**

The models are frozen, so nothing is adapted. The negative verdict stands and
will be reported as it is. Stage 5 (volatility targeting) runs as registered,
using M7, the HAR model with the lower validation QLIKE at 1 day.

---

# Volatility targeting (trial T2, research only)

**Not a strategy to trade.** A fixed, untuned trend rule (sign of the 16-day
against the 64-day exponentially weighted average of closes) is sized to a 10%
annual volatility target by each forecast in turn, with a leverage cap of 2, a
10% rebalancing band and costs of half the spread plus 1 basis point
(pre-registration §7). Code at commit `42e3773`. Figures:
`reports/figures/voltarget_nsxusd.png`, `reports/figures/voltarget_spxusd.png`.

## Results, validation 2020–2023

`nsxusd`:

| Forecast | Gap to 10% (RMSE of 22-day vol) | Months outside 8–12% | Realised vol | Max drawdown | Sharpe | Turnover a year | Costs a year |
|---|---|---|---|---|---|---|---|
| M1 random walk | 2.65% | 44% | 11.8% | −14.9% | 0.58 | 38.5 | 0.60% |
| M3 EWMA | 2.70% | 38% | 10.1% | −12.6% | 0.47 | 5.6 | 0.09% |
| **M4 GARCH** | **2.05%** | **27%** | 10.4% | −14.8% | 0.46 | 8.8 | 0.14% |
| M7 HAR, logs | 2.33% | 33% | 10.8% | −14.3% | 0.53 | 14.8 | 0.23% |

`spxusd` (check):

| Forecast | Gap to 10% | Months outside 8–12% | Realised vol | Max drawdown | Sharpe | Turnover a year | Costs a year |
|---|---|---|---|---|---|---|---|
| M1 random walk | 2.87% | 48% | 11.9% | −23.3% | 0.19 | 53.8 | 0.88% |
| M3 EWMA | 2.87% | 38% | 10.2% | −19.4% | 0.21 | 6.5 | 0.11% |
| **M4 GARCH** | **2.07%** | **29%** | 10.3% | −21.4% | 0.14 | 12.9 | 0.21% |
| M7 HAR, logs | 2.36% | 38% | 10.5% | −19.4% | 0.20 | 20.6 | 0.34% |

## The pre-registered gain

Gain = mean squared tracking gap with GARCH (M4) minus that with HAR (M7), over
984 days; positive would mean HAR tracks better.

| | Gain | 95% interval | Counts? |
|---|---|---|---|
| `nsxusd` | −0.00012 | (−0.00033, +0.00004) | no: the interval includes zero |
| `spxusd` | −0.00013 | (−0.00029, −0.00001) | the interval excludes zero, **in GARCH's favour** |

**HAR does not improve volatility targeting.** GARCH keeps risk closer to the
target on both indices; the difference is not significant on the main index and
is significant, in GARCH's favour, on the S&P 500 check.

## Why GARCH tracks better although HAR forecasts better

The two results look contradictory but measure different things:

- **QLIKE rewards timing and shape.** HAR follows the ups and downs of variance
  more closely (Mincer–Zarnowitz slope about 1.0, against about 0.7 for GARCH).
- **Volatility targeting rewards the right average level.** The position size is
  divided by the forecast volatility, so a forecast that is too low on average
  makes every position too large.

In validation, log HAR's 1-day forecast averaged 9% (`nsxusd`) and 8%
(`spxusd`) **below** the realised target, while GARCH's averaged 1% and 6%
above. Volatility in 2020–2023 was 2.1–2.4 times its development level, and the
log model's level caught up more slowly. On top of that, the strategy earns
close-to-close returns, whose squared value averaged 6.5% (`nsxusd`) above total
variance. So HAR-sized positions were slightly too big: realised volatility
10.8% against GARCH's 10.4%. HAR also reacts faster, which nearly doubles
turnover and costs.

The figures show the main failure for every forecast: risk overshoots in the
Covid crash (to about 20% for HAR and EWMA, 18% for GARCH) and undershoots in
the calm of 2023, when all four sit near 6–8%.

## Decision: **continue** to the holdout (stage 6)

Nothing is adapted. A HAR forecast rescaled to close-to-close variance might
track better, but trying it now would be tuning on validation; it can only be a
new, numbered and counted variant, and is not run.
