# 3. Conditional volatility models: EWMA, ARCH and GARCH

Notes 1 and 2 showed that volatility clusters and that a day's variance can be
measured. This note is about **forecasting** it from **daily returns only**,
the classic approach that the HAR model (note 4) will be compared against.
Same order as before: the idea, an example, the maths, then going deeper.

---

## 3.1 What "conditional" volatility means

### The idea

The **unconditional** variance is the long-run average: "the index moves about
1% a day". The **conditional** variance is the variance **for tomorrow, given
everything known today**. Because volatility clusters, it changes: after a
turbulent week it is higher than average, after a calm month lower.

All models in this note update their view of tomorrow's variance each evening,
after seeing the day's return. Written $\sigma^2_{t+1}$: the variance of
tomorrow's return, as known at today's close.

---

## 3.2 The simplest forecasts: random walk and rolling mean

Two benchmarks (models M1 and M2), with no estimation at all:

- **Random walk (M1):** tomorrow's variance = today's measured variance. Fast to
  react, but noisy, because a single day's measure is noisy (note 2).
- **Rolling mean (M2):** tomorrow's variance = the average of the last 22 days.
  Smooth, but slow: it takes weeks to notice that the market has changed.

Every better model is a compromise between those two: react to new
information, but not too much.

---

## 3.3 EWMA (RiskMetrics)

### The idea

An **exponentially weighted moving average** gives every past squared return a
weight, and the weights shrink by the same factor $\lambda$ for each day back.
Recent days count most, old days a little, very old days hardly at all.

### The maths

It can be written as an update rule:

$$\sigma^2_{t+1} = \lambda \sigma^2_t + (1-\lambda) r_t^2$$

Tomorrow's variance is mostly yesterday's view ($\lambda$ of it) plus a little
of today's squared return ($1-\lambda$ of it). RiskMetrics (J.P. Morgan, 1996)
fixed $\lambda = 0.94$ for daily data, and model M3 uses that value, with no
estimation.

### Example

Yesterday's view: $\sigma^2_t = 1.0$ (in %², so 1% a day). Today the market falls
3%, so $r_t^2 = 9$.

$$\sigma^2_{t+1} = 0.94 \times 1.0 + 0.06 \times 9 = 1.48$$

Tomorrow's forecast volatility is $\sqrt{1.48} \approx 1.22$, that is 1.22%.

### Going deeper

Unrolling the update shows the weights: today's squared return gets 0.06,
yesterday's $0.06 \times 0.94$, the day before $0.06 \times 0.94^2$, and so on.
The weights halve roughly every 11 days, since $0.94^{11} \approx 0.5$. One
weakness: EWMA has **no long-run level**. It never pulls the forecast back
towards an average, so its forecast for 22 days ahead is simply 22 times
tomorrow's (it ignores mean reversion, note 1).

---

## 3.4 ARCH and GARCH

### The idea

**ARCH** (Engle 1982, the work behind his Nobel prize) made tomorrow's variance
depend on recent squared returns, with weights **estimated** from the data.
**GARCH** (Bollerslev 1986) added yesterday's variance forecast as an input,
which lets one extra number stand in for a long memory of past returns.

GARCH(1,1), model M4:

$$\sigma^2_{t+1} = \omega + \alpha \varepsilon_t^2 + \beta \sigma^2_t$$

where $\varepsilon_t$ is today's return minus its mean (the "shock"; here the
mean is taken as zero, so $\varepsilon_t = r_t$). Three parameters:

- $\omega$ (omega): a small constant, which creates a long-run level;
- $\alpha$ (alpha): how strongly today's shock moves the forecast ("reaction");
- $\beta$ (beta): how much of yesterday's forecast carries over ("memory").

Rules: $\omega \gt  0$, $\alpha, \beta \ge 0$, and $\alpha + \beta \lt  1$ so that
variance does not explode.

EWMA is a special case: $\omega = 0$, $\alpha = 1 - \lambda$, $\beta = \lambda$, so
$\alpha + \beta = 1$ exactly, which is why it has no long-run level.

### Example

Typical index values: $\omega = 0.02$, $\alpha = 0.08$, $\beta = 0.90$ (returns
in %). Yesterday's forecast $\sigma^2_t = 1.0$; today's return −3%.

$$\sigma^2_{t+1} = 0.02 + 0.08 \times 9 + 0.90 \times 1.0 = 1.64$$

Tomorrow's volatility: $\sqrt{1.64} \approx 1.28$, that is 1.28%.

---

## 3.5 Persistence, the long-run level and half-life

### The idea

$\alpha + \beta$ is the **persistence**: the fraction of today's "excess"
variance that is still there tomorrow. Close to 1 means shocks fade slowly.

The **long-run variance** is where forecasts settle:

$$V = \frac{\omega}{1 - \alpha - \beta}$$

The **half-life** is how many days it takes for half of a shock to fade:

$$\text{half-life} = \frac{\ln 0.5}{\ln(\alpha + \beta)}$$

### Example (same numbers)

- Persistence: 0.08 + 0.90 = **0.98**.
- Long-run variance: 0.02 / 0.02 = **1.0** (1% a day, about 15.9% a year).
- Half-life: ln 0.5 / ln 0.98 ≈ **34 days**.

---

## 3.6 Forecasting several days ahead

### The idea

The forecast for day $t+h$ starts at tomorrow's forecast and decays towards
the long-run level at the persistence rate:

$$\mathbb{E}_t[\sigma^2_{t+h}] = V + (\alpha+\beta)^{h-1} (\sigma^2_{t+1} - V)$$

The forecast of the **total** variance over the next $h$ days (what the 5- and
22-day horizons in this project target) is the sum of these.

### Example (same numbers, $\sigma^2_{t+1} = 1.64$, $V = 1$)

| Day ahead | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Forecast | 1.640 | 1.627 | 1.615 | 1.602 | 1.590 |

Sum over 5 days: **8.08**; over 22 days: **33.5**. A 22-day EWMA forecast
would be 22 × 1.48 = 32.6, and a naive "22 × long-run" would be 22.0.

---

## 3.7 Bad news counts more: GJR-GARCH

### The idea

The leverage effect (note 1) says falls raise volatility more than rises. Plain
GARCH treats a −3% and a +3% day alike, because it squares the shock. **GJR-GARCH**
(Glosten, Jagannathan and Runkle 1993), model M5, adds an extra term that
switches on only after a fall:

$$\sigma^2_{t+1} = \omega + \alpha \varepsilon_t^2 + \gamma \varepsilon_t^2 \mathbf{1}\lbrace\varepsilon_t \lt 0\rbrace + \beta \sigma^2_t$$

### Example

$\omega = 0.02$, $\alpha = 0.03$, $\gamma = 0.10$, $\beta = 0.90$, yesterday's
forecast 1.0:

- after a **fall** of 3%: $0.02 + (0.03 + 0.10) \times 9 + 0.90 = 2.09$;
- after a **rise** of 3%: $0.02 + 0.03 \times 9 + 0.90 = 1.19$.

Persistence is now $\alpha + \gamma/2 + \beta$ (falls happen about half the time).

### Going deeper: EGARCH

EGARCH (Nelson 1991) models the **logarithm** of variance, so no constraints
are needed to keep it positive, and lets the sign and size of shocks enter
separately. It is not in the model list, but often comes up in interviews.

---

## 3.8 Estimating the parameters: maximum likelihood

### The idea

**Maximum likelihood** picks the parameters under which the returns actually
seen would have been most probable.

If tomorrow's return is normal with variance $\sigma^2_t$, the probability density
of the observed return $r_t$ is highest when $\sigma^2_t$ "fits" $r_t^2$: not far
too small (a big return would be very unlikely) and not far too large (the
density would be spread thin). Adding up the log of that density over all days
and choosing $\omega, \alpha, \beta$ to make the total as large as possible gives
the estimates.

### The maths

For normal returns with mean zero, each day contributes

$$\ell_t = -\tfrac{1}{2}\left[\ln(2\pi) + \ln\sigma^2_t + \frac{r_t^2}{\sigma^2_t}\right]$$

and the estimates maximise $\sum_t \ell_t$. A computer does the maximising (the
`arch` package).

### Going deeper

- Returns are fat-tailed, so the normal assumption is wrong. But the estimates
  are still consistent if the variance equation is right: this is
  **quasi-maximum likelihood** (QML), and standard errors are corrected for it.
- Returns are multiplied by 100 before fitting, so numbers are in %. This is
  only for numerical stability: tiny numbers like 0.0001 make the optimiser
  struggle.

---

## 3.9 How these models are used in the project

| Model | Input | Fitted |
|---|---|---|
| M1 random walk | total variance (note 2) | nothing to fit |
| M2 rolling mean | total variance, last 22 days | nothing to fit |
| M3 EWMA | daily close-to-close returns | λ fixed at 0.94 |
| M4 GARCH(1,1) | daily close-to-close returns (×100) | by QML, refitted each month end |
| M5 GJR-GARCH | daily close-to-close returns (×100) | by QML, refitted each month end |

The key difference from HAR: these see **one return per day**. They cannot
tell a calm day that closed 2% down after a smooth slide from a wild day that
swung 4% each way and closed 2% down. Realised variance can.

---

## 3.10 Summary in six lines

1. Conditional variance is tomorrow's variance given today's information.
2. EWMA: $\sigma^2_{t+1} = 0.94 \sigma^2_t + 0.06 r_t^2$; no estimation, no long-run level.
3. GARCH(1,1) adds a constant, so forecasts revert to $V = \omega/(1-\alpha-\beta)$.
4. Persistence $\alpha+\beta$ sets how slowly shocks fade; half-life $\ln 0.5/\ln(\alpha+\beta)$.
5. GJR adds a term for falls (the leverage effect).
6. Parameters come from (quasi-)maximum likelihood.

---

## 3.11 Interview questions

**Q1.** Write down GARCH(1,1) and explain each parameter.

<details><summary>Answer</summary>

$\sigma^2_{t+1} = \omega + \alpha\varepsilon_t^2 + \beta\sigma^2_t$. $\omega$ sets
the long-run level together with the others; $\alpha$ is the reaction to the
latest shock; $\beta$ is the memory of the previous forecast. Constraints:
$\omega \gt  0$, $\alpha, \beta \ge 0$, $\alpha + \beta \lt  1$ for a finite long-run
variance $\omega/(1-\alpha-\beta)$.

</details>

**Q2.** How is EWMA related to GARCH, and what does it miss?

<details><summary>Answer</summary>

EWMA is GARCH(1,1) with $\omega = 0$ and $\alpha + \beta = 1$. It has no long-run
level, so it does not mean-revert: its multi-day forecast is a flat line at
tomorrow's level, which overstates long-horizon variance after a spike.

</details>

**Q3.** GARCH persistence is 0.98. What is the half-life, and what does it
mean?

<details><summary>Answer</summary>

$\ln 0.5 / \ln 0.98 \approx 34$ trading days: half of any shock to variance has
faded after about seven weeks.

</details>

**Q4.** What is the leverage effect and how does GJR-GARCH capture it?

<details><summary>Answer</summary>

Volatility rises more after falls than after rises of the same size. GJR adds
$\gamma\varepsilon_t^2$ only when $\varepsilon_t \lt  0$, so a fall adds
$(\alpha+\gamma)\varepsilon^2$ and a rise only $\alpha\varepsilon^2$.

</details>

**Q5.** Returns are fat-tailed. Is it a problem to fit GARCH with a normal
likelihood?

<details><summary>Answer</summary>

Not for the parameter estimates, if the variance equation is correct: the
quasi-maximum likelihood estimator is still consistent, but standard errors
must use the robust (sandwich) form. A Student-t likelihood can be more
efficient, at the cost of one more parameter.

</details>
