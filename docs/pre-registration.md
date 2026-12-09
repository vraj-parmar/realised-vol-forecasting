# Pre-registration

**Status: SIGNED by the owner on 2026-12-09 and FROZEN** (Git tag
`pre-registration`). Everything below is fixed. Any later change is a new,
numbered and logged variant, counted
as an extra trial (decision D003).

Written on 2026-12-09, before any forecast was produced or scored. Data up to
this point have been used only for data quality and for the choice of the
sampling interval on development data (decisions D001–D013).

Background: learning notes 2–5 (`docs/learning/`).

---

## 1. Question and data

- **Question.** Do HAR models built on realised variance forecast daily index
  variance better than GARCH models built on daily returns, and does a better
  forecast keep a volatility-targeted position closer to its risk target?
- **Main index:** `nsxusd` (Nasdaq-100 CFD). **Robustness check:** `spxusd`
  (S&P 500 CFD), run through the identical pipeline (D009).
- **Splits (D002):** development 2010-11-15 to 2019-12-31; validation
  2020-01-01 to 2023-12-31; holdout 2024-01-01 to 2026-11-30 (data end
  2026-11-13). The holdout is used once, in stage 6.
- **Input:** the measures tables (`src/realised_vol/measures.py`), built from
  bid minute bars with the clock, calendar, cleaning and usable-day rules
  D006–D011, and subsampled 5-minute RV (D013).

## 2. Variables

All variances are in squared decimal log returns.

| Symbol | Definition |
|---|---|
| $\text{RV}_t$ | subsampled 5-minute realised variance of the cash session (column `rv`) |
| $\text{ON}_t$ | overnight log return; $\text{ON}_t^2$ its square |
| $\text{TV}_t$ | total variance, $\text{RV}_t + \text{ON}_t^2$; the forecast target (column `tv`) |
| $J_t$ | jump part, $\max(\text{RV5}_t - \text{BV}_t, 0)$ on the single 5-minute grid (column `j`), without a significance test |
| $C_t$ | continuous part including the overnight move: $\text{TV}_t - J_t$ |
| $\text{RS}^-_t, \text{RS}^+_t$ | bad and good variance: the 5-minute semivariances scaled by $\text{RV}_t/\text{RV5}_t$ so that they add up to $\text{RV}_t$, with $\text{ON}_t^2$ added to $\text{RS}^-_t$ if $\text{ON}_t \lt 0$ and to $\text{RS}^+_t$ otherwise; so $\text{RS}^-_t + \text{RS}^+_t = \text{TV}_t$ |
| $r_t$ | close-to-close log return (column `r_close_to_close`), all trading days |

A day's $\text{TV}_t$ is **valid** only if `target_ok` (D011).

## 3. Forecast origins, targets and missing days

- **Origin:** the 16:00 (or 13:00) close of trading day $t$. A forecast made at
  origin $t$ uses only information available then.
- **Horizons:** $h$ = 1, 5 and 22 trading days.
- **Target:** the sum of total variance over the next $h$ trading days,
  $y_{t,h}$ (formula below). It exists only if all $h$ days are valid.
$$y_{t,h} = \sum_{k=1}^{h} \text{TV}_{t+k}$$

- **HAR inputs at origin $t$** (for any series $X$ among TV, C, J, RS⁻, RS⁺):
  - daily term: $X_t$ if day $t$ is valid, otherwise the most recent valid
    value among days $t-4, \dots, t$;
  - weekly term: mean of $X$ over the valid days among $t-4, \dots, t$, needing
    at least 3 of them;
  - monthly term: mean over the valid days among $t-21, \dots, t$, needing at
    least 15 of them.
- If an input cannot be formed, **no model** forecasts from that origin.
- **Evaluation sample:** origins $t$ in the validation split whose target exists
  and lies inside the validation split (no target day after 2023-12-29), and
  from which all nine models produce a forecast. Every model is scored on
  exactly the same origins.

## 4. Models (fixed list; each counts as a trial)

Multi-day forecasts are for the sum over $h$ days.

| ID | Model | Specification |
|---|---|---|
| M1 | Random walk | $h \times$ daily term of TV |
| M2 | Rolling mean | $h \times$ monthly term of TV |
| M3 | EWMA | $\sigma^2_{t+1} = 0.94\sigma^2_t + 0.06 r_t^2$ on close-to-close returns of all trading days, started at the mean of the first 22 squared returns; forecast $h\sigma^2_{t+1}$ |
| M4 | GARCH(1,1) | zero mean, normal quasi-likelihood, on $100 r_t$ for all trading days; forecast = sum of the analytic 1- to $h$-step variance forecasts, divided by $10^4$ |
| M5 | GJR-GARCH(1,1,1) | as M4 with the asymmetry term $\gamma\varepsilon^2_t\mathbf{1}\lbrace\varepsilon_t \lt 0\rbrace$ |
| M6 | HAR, levels | $\text{TV}$ target on daily, weekly and monthly TV terms, by OLS |
| M7 | HAR, logs | $\ln(\text{target})$ on the logs of the daily, weekly and monthly TV terms, by OLS; forecast $\exp(\text{fitted} + s^2/2)$, with $s^2$ the residual variance of the fit |
| M8 | HAR-CJ | target on the daily, weekly and monthly terms of C and of J (six regressors), levels, OLS |
| M9 | SHAR | target on the daily RS⁻ and RS⁺ and the weekly and monthly TV terms, levels, OLS |

**Fitting.**

- HAR (M6–M9): refitted at every origin on an expanding window of all earlier
  origins $s$ with $s + h \le t$ (target fully known by $t$) and valid inputs
  and target, starting from the first trading day. A model forecasts only once
  it has at least 500 such rows. Each horizon has its own regression (direct
  forecasts).
- GARCH (M4, M5): fitted with the `arch` package (version 9.0.0) on all
  returns up to the last trading day of each month, once at least 500 returns
  are available; the parameters are then fixed and the variance recursion is
  updated daily until the next month end.
- EWMA (M3): no parameters to fit.
- **Non-positive forecasts** (possible for M6, M8 and M9): replaced by the
  smallest valid TV in that model's estimation window, scaled by $h$. How often
  this happens is reported.
- HAR coefficient standard errors are Newey–West, with lag $h - 1 + 5$.

## 5. Evaluation (validation split)

- **Losses:** QLIKE (primary) and MSE, on the $h$-day sums:
  $\text{QLIKE} = y/\hat y - \ln(y/\hat y) - 1$, $\text{MSE} = (y - \hat y)^2$.
- **Mincer–Zarnowitz:** $y = a + b\hat y + e$ by OLS; joint Wald test of
  $a = 0$, $b = 1$ with Newey–West covariance.
- **Diebold–Mariano:** every pair of models, two-sided; Newey–West long-run
  variance with the Bartlett kernel and lag $L = h - 1 + \lfloor 4(T/100)^{2/9}\rfloor$,
  where $T$ is the number of evaluation origins.
- **Model Confidence Set:** `arch.bootstrap.MCS` on QLIKE losses of all nine
  models, size 0.10 (90% set), "R" statistic, stationary bootstrap, 10,000
  replications, average block length from the Politis–White rule applied to
  the cross-model average loss series (rounded up), random seed 20261209.
- **Bootstrap intervals:** 95% percentile intervals for mean loss differences,
  stationary bootstrap, 10,000 replications, Politis–White block length of the
  difference series, seed 20261209.
- **Regimes (reported, not used for the verdict):** stressed origins, whose
  $h = 1$ target is in the top 10% of validation targets, against the rest;
  and the Covid window, origins from 2020-02-20 to 2020-04-30.
- Everything is reported for both indices and all three horizons.

## 6. Success criteria (main index, $h = 1$, validation)

M6 and M7 are each judged on their own. A HAR model **wins** if all three hold:

1. its mean QLIKE is lower than that of M1, M4 and M5;
2. its Diebold–Mariano tests against M1, M4 and M5 each reject equal accuracy at
   the 5% level, after a **Holm** adjustment over the six tests (two HAR models
   against three rivals);
3. it is in the 90% Model Confidence Set and **neither** M4 nor M5 is.

The verdict is "HAR beats GARCH" if M6 or M7 wins, and "not shown" otherwise.
At $h = 5$ and $h = 22$, and for `spxusd`, results are reported without a
verdict. A negative result is reported plainly.

## 7. Volatility targeting (research only, not a strategy to trade)

- **Benchmark trend rule (not tuned):** at each close, position sign = +1 if
  the exponentially weighted average of closes with span 16 is above the one
  with span 64, otherwise −1.
- **Size:** see the formula below. Target volatility 10% a year, leverage
  cap 2.

The position held from the close of day $t$ to the close of day $t+1$:

$$w_t = \text{sign}_t \times \min\left(\frac{0.10}{\hat\sigma_{t+1}}, 2\right) \qquad \hat\sigma_{t+1} = \sqrt{252 \times \hat y_{t,1}}$$

where $\hat y_{t,1}$ is the model's 1-day forecast.

- **Rebalancing:** trade at the close only if the sign changes or the target
  position differs from the current one by more than 10% of the current one.
  If a model has no forecast at an origin, the position is kept.
- **Return:** $w_t(P_{t+1}/P_t - 1)$ minus costs, with $P$ the close.
- **Costs:** per unit of notional traded, half the median cash-session spread
  divided by the price, plus 1 basis point of slippage. Spreads from the tick
  samples (stage 1.6): `nsxusd` 0.30 points to 2018 and 1.42 from 2019;
  `spxusd` 0.25 and 0.50.
- **Forecasts compared:** M1, M3, M4, and whichever of M6 and M7 has the lower
  validation mean QLIKE at $h = 1$.
- **Main measure:** how close realised risk stays to the target: the root mean
  squared gap between the rolling 22-day realised volatility of the strategy's
  daily returns (annualised) and 10%. Also: the share of calendar months whose
  realised volatility is outside 8–12%, and the maximum drawdown.
- **Secondary:** Sharpe ratio, turnover and total costs.
- **Gain:** the difference in mean squared tracking gap between M4 and the HAR
  model. It counts only if its 95% interval (paired stationary bootstrap,
  10,000 replications, Politis–White block length, seed 20261209) excludes
  zero.

## 8. Trials

- Pre-registered trials: the nine models (M1–M9), each run at three horizons on
  two indices, plus the volatility-targeting comparison.
- Every later variant is added to `docs/experiment-log.md` with a number, and
  the total is reported with the results.

## 9. Holdout (stage 6)

After the owner confirms that everything above is final and the code is frozen
(a tagged commit), the identical pipeline is run once on the holdout, with
targets from 2024-01-01 to 2026-11-13. The results are reported whatever they
are.

## 10. Choices made by the owner

Accepted by the owner on 2026-12-09 (decision D014), as written above:

1. **GARCH likelihood:** normal quasi-likelihood (not Student-t).
2. **Missing days:** the input rules in section 3 (most recent valid value; at
   least 3 of 5 and 15 of 22 valid days), and scoring every model on the same
   origins.
3. **Jumps (M8):** $J = \max(\text{RV5} - \text{BV}, 0)$ without a
   significance test, as in the brief, although stage 2 found it positive on
   about 3 days in 4.
4. **Overnight return in M8 and M9:** counted as continuous variance in M8 and
   assigned by its sign in M9.
5. **Success rule:** M6 and M7 judged separately, with a Holm adjustment for the
   six tests.
6. **Costs:** half-spread plus 1 basis point, with the spread levels above.
7. **GARCH and EWMA input:** close-to-close returns on all trading days,
   including unusable ones (their closes come from previous-tick prices).

**Sign-off:** signed by the owner, vraj-parmar, on 2026-12-09. Frozen from this
commit, tagged `pre-registration`.
