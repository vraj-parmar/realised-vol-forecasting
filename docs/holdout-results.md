# Holdout results (trial T3)

The single run of the frozen pipeline on the holdout split, 2 January 2024 to
13 November 2026 (the data end there; decision D002 and stage 1.1). Code frozen
at the tag `holdout-run` (decision D016); rules frozen at the tag
`pre-registration`. Nothing was changed after these numbers were seen. Files:
`$CVP_DATA_DIR/processed/realised-vol-forecasting/evaluation/holdout/` and
`.../voltarget/holdout/`.

Holdout data: 721 trading days per index; 713 (`nsxusd`) and 716 (`spxusd`)
with a valid target; the return identity holds exactly on every day.

## The pre-registered criteria, applied to the holdout

**Not met.** On the main index at 1 day, neither HAR model has the lowest mean
QLIKE: GJR-GARCH (M5) is ahead of both.

| Criterion | M6 (HAR, levels) | M7 (HAR, logs) |
|---|---|---|
| 1. Lower mean QLIKE than M1, M4 and M5 | no (0.323 vs M5 0.315) | no (0.326 vs M5 0.315) |
| 2. Diebold–Mariano significant against all three (Holm) | no: vs M5 p = 0.76 | no: vs M4 p = 0.16, vs M5 p = 0.76 |
| 3. In the 90% MCS with M4 and M5 out | no | no (M5 is in) |

## Main index, 1-day horizon (709 common origins)

| | M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 | M9 |
|---|---|---|---|---|---|---|---|---|---|
| Mean QLIKE | 0.554 | 0.415 | 0.389 | 0.356 | 0.315 | 0.323 | 0.326 | 0.327 | **0.314** |
| Mean MSE, (%²)² | 13.55 | 12.33 | 11.57 | 10.81 | **8.77** | 9.74 | 9.40 | 10.33 | 9.74 |
| In 90% MCS | | | | | yes | | yes | | yes |

Mean QLIKE difference, HAR minus rival, with 95% stationary-bootstrap interval:

| | vs M1 random walk | vs M4 GARCH | vs M5 GJR-GARCH |
|---|---|---|---|
| M6 | −0.231 (−0.363, −0.136) | **−0.033 (−0.058, −0.010)** | +0.007 (−0.016, +0.030) |
| M7 | −0.228 (−0.347, −0.142) | **−0.030 (−0.060, −0.001)** | +0.010 (−0.014, +0.034) |

## What the holdout shows

- **HAR beats plain GARCH(1,1) more clearly than in validation.** On both
  indices, the intervals for HAR minus GARCH exclude zero (on `spxusd`: M7
  −0.052, interval −0.092 to −0.012). The Holm-adjusted Diebold–Mariano
  p-value for M6 against GARCH is 0.043.
- **But GJR-GARCH is as good as or better than HAR.** M5 has the lowest QLIKE
  at 1 day among the GARCH and plain HAR models, and the lowest at 5 and 22
  days on both indices. Its differences from M7 and M9 are small and not
  significant (DM p = 0.38 and 0.90 on `nsxusd`).
- **The models with a "bad news" term do best.** The two asymmetric models,
  GJR-GARCH and SHAR (M9), are at the top. On the most volatile tenth of days,
  GJR-GARCH (0.978) and SHAR (0.993) have the lowest losses on `nsxusd`. Those
  days are dominated by sharp sell-offs: the largest targets in the holdout are
  2–9 April 2025 and 2 August 2024. That fits the leverage effect (note 1):
  falls raise volatility more than rises.
- **Log HAR again forecasts too low on average** (mean forecast 0.92 of the
  mean target on both indices), while GARCH and GJR are within 3% of it.

## Other horizons (mean QLIKE; lowest in bold)

| | M4 GARCH | M5 GJR | M6 | M7 | M9 |
|---|---|---|---|---|---|
| `nsxusd`, 5 days | 0.214 | **0.185** | 0.207 | 0.205 | 0.201 |
| `nsxusd`, 22 days | 0.182 | **0.166** | 0.191 | 0.187 | 0.189 |
| `spxusd`, 1 day | 0.416 | **0.355** | 0.368 | 0.364 | 0.357 |
| `spxusd`, 5 days | 0.282 | **0.232** | 0.273 | 0.257 | 0.264 |
| `spxusd`, 22 days | 0.244 | **0.211** | 0.266 | 0.243 | 0.263 |

## Volatility targeting (research only)

| | Gap to 10% (RMSE) | Months outside 8–12% | Realised vol | Turnover a year |
|---|---|---|---|---|
| `nsxusd`, M4 GARCH | **1.92%** | **26%** | 10.4% | 9.1 |
| `nsxusd`, M7 HAR | 2.06% | 34% | 10.6% | 20.8 |
| `spxusd`, M4 GARCH | **1.85%** | 29% | 10.2% | 12.1 |
| `spxusd`, M7 HAR | 2.01% | 29% | 10.4% | 30.2 |

GARCH again keeps risk slightly closer to the target. The pre-registered gain
(GARCH minus HAR tracking gap) is negative on both indices, and its intervals
include zero (`nsxusd` −0.00022 to +0.00011; `spxusd` −0.00017 to +0.00005): no
significant difference.

## Overall, across validation and holdout

1. **HAR reliably beats the naive forecasts and usually beats plain
   GARCH(1,1)**; in the holdout the gain over GARCH is significant on both
   indices.
2. **HAR does not beat GJR-GARCH.** In both periods the asymmetric GARCH model
   is statistically indistinguishable from the best HAR model, and in the
   holdout it is ahead on average. The pre-registered claim "HAR beats GARCH"
   is therefore **not supported**, because it required beating both GARCH
   models.
3. **Asymmetry matters as much as realised data.** The models that treat falls
   differently (GJR, SHAR) are the strongest in stressed markets.
4. **Better QLIKE does not mean better volatility targeting.** HAR's lower
   average level and faster reactions made its positions slightly too large and
   doubled turnover; GARCH tracked the target slightly better in both periods,
   though not significantly.

## Decision

The project's question is answered; this is the final test. **Continue** to the
write-up (stage 7). No variant is run on the holdout.
