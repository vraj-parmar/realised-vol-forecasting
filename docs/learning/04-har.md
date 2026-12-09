# 4. The HAR model

The HAR model forecasts tomorrow's variance from **realised** variance
averaged over three horizons: yesterday, the past week and the past month. It
is simple, fitted by ordinary regression, and usually beats GARCH. This note
explains why, builds the model up from a plain regression, and covers the
details needed to fit it properly. Same order as before: the idea, an example,
the maths, then going deeper.

---

## 4.1 Why three horizons: the heterogeneous market hypothesis

### The idea

Not everyone in a market has the same time horizon (Müller et al. 1997):

- **intraday and daily traders** react to what happened today;
- **weekly traders**, such as many hedge funds, react to the past week;
- **monthly and longer investors**, such as pension funds, react to the past
  month or more.

Each group creates its own volatility, and longer-horizon activity spills over
into shorter horizons. So tomorrow's volatility should depend on volatility
measured over **all three** horizons, not just yesterday's.

That is the "heterogeneous" in HAR: **H**eterogeneous **A**uto**R**egressive.
"Autoregressive" means it predicts a series from its own past values.

---

## 4.2 The model

### The maths

Write $\text{RV}_t$ for a day's realised measure (in this project, the total
variance $\text{TV}_t$ from note 2). Build two averages:

$$\text{RV}^{(w)}_t = \frac{1}{5}\sum_{k=0}^{4}\text{RV}_{t-k} \qquad \text{RV}^{(m)}_t = \frac{1}{22}\sum_{k=0}^{21}\text{RV}_{t-k}$$

the weekly (5 trading days) and monthly (22 trading days) averages up to today.
Then HAR-RV (Corsi 2009), model M6, is a regression:

$$\text{RV}_{t+1} = \beta_0 + \beta_d \text{RV}_t + \beta_w \text{RV}^{(w)}_t + \beta_m \text{RV}^{(m)}_t + \varepsilon_{t+1}$$

Four numbers to estimate: an intercept and one weight per horizon.

### Example

Suppose the fitted weights are $\beta_0 = 0.1$, $\beta_d = 0.4$,
$\beta_w = 0.3$, $\beta_m = 0.2$ (variance in %²), and today:
$\text{RV}_t = 2.0$, $\text{RV}^{(w)}_t = 1.5$, $\text{RV}^{(m)}_t = 1.2$.

$$\widehat{\text{RV}}_{t+1} = 0.1 + 0.4 \times 2.0 + 0.3 \times 1.5 + 0.2 \times 1.2 = 1.59$$

Yesterday was busy (2.0), but the week and month were calmer, so the forecast
sits in between.

---

## 4.3 Why HAR mimics long memory

### The idea

Each past day appears in the averages it belongs to. Yesterday is in all three;
days 2–5 back are in the weekly and monthly averages; days 6–22 back only in the
monthly one. So the weight on each past day, in the example above:

| Days back | 1 | 2–5 | 6–22 | 23+ |
|---|---|---|---|---|
| Weight | 0.4 + 0.3/5 + 0.2/22 = **0.469** | 0.3/5 + 0.2/22 = **0.069** | 0.2/22 = **0.009** | 0 |

The weights fall in **steps**: steeply at first, then slowly. That staircase
roughly follows the slow, hyperbolic fading of long memory (note 1, fact 5),
with only three slope parameters. GARCH's weights fall by a constant fraction
each day (exponential), which fades too fast.

That, plus the use of **realised** variance (precise, note 2) instead of one
squared return per day (noisy), is why HAR usually forecasts better.

---

## 4.4 Fitting it: ordinary least squares

### The idea

**Ordinary least squares** (OLS) chooses the $\beta$ values that make the squared
forecast errors, added up over the past, as small as possible. It is the
standard straight-line fit, with several inputs instead of one.

### The maths

Stack the past days into a matrix $X$ (one row per day: a 1 for the intercept,
then $\text{RV}_t$, $\text{RV}^{(w)}_t$, $\text{RV}^{(m)}_t$) and the next-day
values into a vector $y$. The solution is

$$\hat\beta = (X^\top X)^{-1} X^\top y$$

In code that is one call (`numpy.linalg.lstsq` or `statsmodels`' `OLS`).
**No look-ahead:** each row uses only values known at the close of day $t$ to
predict day $t+1$.

### Expanding window

The model is refitted **every day**, on all data up to that day (an
**expanding window**, at least 500 days). So each forecast uses only the past,
exactly as it would have been made in real time.

---

## 4.5 Standard errors: Newey–West

### The idea

OLS also gives **standard errors**: how uncertain each $\hat\beta$ is. The
textbook formula assumes the errors $\varepsilon_t$ are unrelated from one day
to the next. Here they are not:

- the weekly and monthly averages **overlap** from one day to the next (they
  share 4 of 5, and 21 of 22, days), so neighbouring rows are very alike;
- for 5- and 22-day targets the **targets overlap** too, so neighbouring errors
  share most of their days.

Correlated errors make the textbook standard errors **too small**: the
coefficients look more certain than they are.

**Newey–West** standard errors fix this. They estimate the uncertainty allowing
for errors that are correlated over a number of lags (and whose size varies
over time). They are called **HAC**: heteroskedasticity- and
autocorrelation-consistent.

### Going deeper

The Newey–West variance adds to the usual one the covariances of the errors
at lags 1 to $L$, with weights that fall linearly ($1 - \ell/(L+1)$ at lag
$\ell$) so the result is never negative. For an $h$-day target, $L$ must be at
least $h - 1$, because errors $h - 1$ days apart share days.

---

## 4.6 Levels or logs (models M6 and M7)

### The idea

Realised variance is **skewed**: most days are calm, a few are extreme. An OLS
fit on the levels is dominated by those few extreme days. Taking **logarithms**
makes the series much more symmetric, and the regression better behaved:

$$\ln\text{RV}_{t+1} = \beta_0 + \beta_d\ln\text{RV}_t + \beta_w\ln\text{RV}^{(w)}_t + \beta_m\ln\text{RV}^{(m)}_t + \varepsilon_{t+1}$$

Model M7 is this log version. (Here the weekly and monthly terms are the logs of
the averages.) It also cannot forecast a negative variance, which the levels
model occasionally can.

### The catch: going back from logs

The forecast is for $\ln\text{RV}$. Simply taking $\exp$ of it gives a forecast
of the **median**, not the **mean**, of $\text{RV}$, which is too low. If the error
in logs is normal with variance $\sigma^2_\varepsilon$, the mean is

$$\mathbb{E}[\text{RV}_{t+1}] = \exp\left(\widehat{\ln\text{RV}}_{t+1} + \tfrac{1}{2}\sigma^2_\varepsilon\right)$$

### Example

Fitted log forecast 0, residual variance $\sigma^2_\varepsilon = 0.25$.

- Without correction: $e^0 = 1.00$.
- With correction: $e^{0.125} \approx 1.13$.

Skipping the correction would forecast about 12% too low on average, which
QLIKE (note 5) punishes hard.

### Going deeper: why $\sigma^2/2$

For a normal variable $Z$ with mean $\mu$ and variance $s^2$, the average of
$e^Z$ is $e^{\mu + s^2/2}$. The exponential curve bends upwards, so high values
of $Z$ add more to $e^Z$ than low values take away, which lifts the average
above $e^\mu$.

---

## 4.7 The variants in this project (M8 and M9)

- **HAR-CJ (M8)**: the daily, weekly and monthly terms are split into a
  **continuous** part and a **jump** part (note 2, section 2.4), each with its
  own weight. If jumps carry less information about future volatility than
  smooth movement, the jump weights come out small.
- **SHAR (M9)**: the **daily** term is split into "bad" and "good" variance,
  $\text{RS}^-$ and $\text{RS}^+$ (note 2, section 2.5), each with its own weight;
  the weekly and monthly terms stay as before. If bad variance predicts more,
  its weight comes out larger.

The exact definitions, including how the overnight return is split, are fixed
in `docs/pre-registration.md`.

---

## 4.8 Forecasting 5 and 22 days ahead

The project uses **direct** regressions: for horizon $h$, the left-hand side is
the **sum** of the next $h$ days' realised measures, and the right-hand side is
the same as before:

$$\sum_{k=1}^{h}\text{RV}_{t+k} = \beta_0^{(h)} + \beta_d^{(h)}\text{RV}_t + \beta_w^{(h)}\text{RV}^{(w)}_t + \beta_m^{(h)}\text{RV}^{(m)}_t + \varepsilon^{(h)}_{t+h}$$

Each horizon gets its own fitted weights. The alternative, feeding one-day
forecasts back into the model day by day, compounds errors.

---

## 4.9 Summary in six lines

1. Traders at different horizons create volatility at different horizons.
2. HAR regresses tomorrow's realised variance on yesterday's, the past week's
   and the past month's.
3. The implied weights on past days fall in steps, mimicking long memory with
   three slope parameters.
4. Fitted by OLS on an expanding window; Newey–West standard errors because the
   averages and targets overlap.
5. The log version is better behaved; converting back needs the $\sigma^2/2$
   correction.
6. HAR-CJ splits jumps from continuous variation; SHAR splits bad from good.

---

## 4.10 Interview questions

**Q1.** Write down the HAR-RV model and explain why it uses three horizons.

<details><summary>Answer</summary>

Tomorrow's realised variance is regressed, by OLS, on today's realised variance,
its 5-day average and its 22-day average, plus an intercept (section 4.2). The heterogeneous market hypothesis: traders with
daily, weekly and monthly horizons each create volatility, so all three
horizons carry information about the next day.

</details>

**Q2.** HAR has only four parameters. How can it capture long memory?

<details><summary>Answer</summary>

The overlapping averages give each past day a weight that falls in steps:
large for yesterday, smaller for days 2–5, small but non-zero for days 6–22.
That staircase approximates the slow, hyperbolic decay of long memory, which a
GARCH(1,1), with exponential decay, cannot.

</details>

**Q3.** Why are Newey–West standard errors needed for HAR?

<details><summary>Answer</summary>

The weekly and monthly regressors overlap heavily from day to day, and for
multi-day targets the targets overlap too, so the regression errors are
autocorrelated (and their size changes over time). Ordinary standard errors
then understate the uncertainty; Newey–West (HAC) standard errors allow for it.

</details>

**Q4.** You fit HAR in logs and forecast $\exp$ of the fitted value. What is
wrong?

<details><summary>Answer</summary>

$\exp$ of the expected log is the median, not the mean, of RV, so the forecast is
biased low. With normal log errors of variance $\sigma^2$, the mean is
$\exp(\text{fitted} + \sigma^2/2)$. Without the correction, a loss such as QLIKE
that punishes under-forecasting will penalise the model.

</details>

**Q5.** Why does HAR usually beat GARCH?

<details><summary>Answer</summary>

Two reasons. It uses realised variance, a far more precise measure of each
day's variance than the single squared return GARCH sees. And its daily, weekly
and monthly structure captures long memory, while GARCH's exponential decay
forgets too quickly.

</details>

---

## 4.11 How `har.py` works

- **`add_constant`** puts a column of ones in front of the regressors, so the
  first coefficient is the intercept $\beta_0$.
- **`fit_ols`** solves least squares with `np.linalg.lstsq`, which is more
  stable than computing $(Z^\top Z)^{-1}$ directly. It returns the coefficients,
  the residuals and the residual variance, dividing by $n - k$ (rows minus
  coefficients) so that it is unbiased. It refuses a fit with no more rows than
  coefficients.
- **`predict`** is one dot product: the coefficients times $[1, x_1, \dots, x_k]$.
- **`har_forecast`** fits in levels for M6, M8 and M9. For M7 it fits logs on
  logs and returns $\exp(\text{prediction} + s^2/2)$, the bias correction of
  section 4.6.
- **`newey_west_cov`** builds each row's "score" $g_i = Z_i u_i$, adds up
  $g_i g_i^\top$ (the lag-0 term), then for each lag $\ell$ the products of scores
  $\ell$ rows apart with the falling weight $1 - \ell/(L+1)$, and finally
  sandwiches the result between two copies of $(Z^\top Z)^{-1}$. The tests check
  it against `statsmodels` to eight significant figures.

The harness (`walkforward.py`) calls `har_forecast` once per model, horizon and
origin, about 21,000 fits for `nsxusd` on development, with a training set that
only ever contains targets known at that origin.
