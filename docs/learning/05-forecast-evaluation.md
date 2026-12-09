# 5. Forecast evaluation: how to tell which forecast is better

Nine models will each produce thousands of forecasts. This note explains how to
score them fairly, and how to tell a real difference from luck. Same order as
before: the idea, an example, the maths, then going deeper.

---

## 5.1 The problem: the truth is never seen

### The idea

To score a weather forecast, you compare it with the temperature that
happened. A variance forecast is harder: the day's **true** variance is never
observed. Only a **proxy** is: here, total variance (cash realised variance plus
the squared overnight return, note 2). The proxy is right on average but noisy
on any one day.

So two questions:

1. Which **loss function** (scoring rule) still ranks forecasts correctly when
   it is fed a noisy proxy instead of the truth?
2. When one model scores better, is the gap **real** or **luck**?

---

## 5.2 Two loss functions: MSE and QLIKE

A **loss** is a penalty for each forecast; lower is better. Average it over all
days to score a model.

### MSE (mean squared error)

$$L^{\text{MSE}} = (\text{RV} - \hat\sigma^2)^2$$

The squared gap between proxy and forecast. Familiar, but dominated by the few
most volatile days: one crash day with a huge gap can outweigh a year of calm
days.

### QLIKE

$$L^{\text{QLIKE}} = \frac{\text{RV}}{\hat\sigma^2} - \ln\frac{\text{RV}}{\hat\sigma^2} - 1$$

It depends only on the **ratio** of proxy to forecast, so a 50% miss costs the
same on a calm day as on a wild day. It is zero when the forecast equals the
proxy and positive otherwise. It is the **primary** loss in this project.

### Example: under- against over-forecasting

The proxy is 1.0. One forecast is half of it (0.5), the other double (2.0).

| Forecast | QLIKE | MSE |
|---|---|---|
| 0.5 (too low) | 2 − ln 2 − 1 = **0.307** | 0.25 |
| 2.0 (too high) | 0.5 + ln 2 − 1 = **0.193** | 1.00 |

QLIKE punishes the **under**-forecast more. That suits risk management: being
caught with too little capital is worse than holding too much. MSE does the
opposite here, punishing the larger absolute gap.

---

## 5.3 Why these two are "robust" (Patton 2011)

### The idea

With a noisy proxy, some losses can **reward the wrong forecast**: the best
forecast on paper may be one that is biased towards whatever quirks the proxy
has. Patton (2011) proved that MSE and QLIKE are **robust**: if the proxy is
right on average, then on average they rank forecasts in the same order as if
the true variance were known. Many tempting alternatives, such as the absolute
error or errors in volatility rather than variance, are not robust.

### Going deeper

The reason: for these two losses, the expected loss given today's information
depends on the proxy only through its **expected value**. Noise in the proxy
adds the same amount to every model's expected loss, so it shifts all scores
but does not change their order.

---

## 5.4 Is the forecast unbiased? The Mincer–Zarnowitz regression

### The idea

Regress what happened on what was forecast:

$$\text{RV}_{t+1} = a + b \hat\sigma^2_{t+1} + e_{t+1}$$

A perfect forecast gives $a = 0$ and $b = 1$: on average, the outcome equals
the forecast. $b \lt  1$ means forecasts swing too much (high forecasts are too
high, low ones too low); $a \gt  0$ with $b = 1$ means forecasts are too low across
the board. The test is a joint check of $a = 0$ and $b = 1$, with Newey–West
standard errors (note 4).

---

## 5.5 Is model A really better than model B? The Diebold–Mariano test

### The idea

Take each day's **loss difference**, $d_t = L_t(A) - L_t(B)$. If the models are
equally good, the average of $d_t$ should be close to zero. The
**Diebold–Mariano** (DM) test asks whether the average is far enough from zero
that luck is an unlikely explanation.

### The maths

$$\text{DM} = \frac{\bar d}{\sqrt{\widehat{\text{LRV}}(d)/T}}$$

- $\bar d$: average loss difference over the $T$ test days;
- $\widehat{\text{LRV}}(d)$: the **long-run variance** of $d_t$, which is the
  variance allowing for autocorrelation, estimated with Newey–West (note 4).

DM is compared with the standard normal distribution: beyond ±1.96 means the
difference is significant at the 5% level.

### Why the long-run variance

Loss differences are **autocorrelated**: in a volatile month both models make
big errors day after day. Treating the days as independent would overstate how
much information there is and make differences look more significant than they
are. For $h$-day forecasts, the targets overlap too, so the Newey–West lag must
be at least $h - 1$.

---

## 5.6 Comparing many models at once: the Model Confidence Set

### The idea

With nine models, pairwise DM tests give 36 comparisons and an awkward
picture. The **Model Confidence Set** (MCS; Hansen, Lunde and Nason 2011) asks
instead: **which models cannot be told apart from the best?**

The procedure:

1. Start with all models.
2. Test "all remaining models have the same expected loss".
3. If the test rejects, **remove the worst** model and go back to step 2.
4. When the test no longer rejects, stop. The survivors are the MCS.

The **90% MCS** contains the best model with 90% confidence, the same way a 90%
confidence interval contains the true value. A small set means the data
separate the models clearly; a large set means they cannot.

### Going deeper

The test in step 2 uses the largest standardised loss difference between any
two surviving models (the "range" statistic). Its distribution is found with a
**block bootstrap** (section 5.7), because the losses are autocorrelated. The
`arch` package implements it (`arch.bootstrap.MCS`).

---

## 5.7 The bootstrap and the block bootstrap

### The idea

The **bootstrap** estimates how much a statistic would vary in other samples,
using only the sample you have: draw a new sample of the same size **with
replacement** from your data, recompute the statistic, repeat thousands of
times, and look at the spread of results.

### Why blocks

Plain resampling picks days one by one, which destroys the autocorrelation in
the losses: volatile weeks get chopped up and scattered. The bootstrap then
thinks the data are more informative than they are, and intervals come out
**too narrow**.

A **block bootstrap** resamples **runs of consecutive days**, so each block
keeps its internal pattern. The **stationary bootstrap** (Politis and Romano
1994) uses blocks of random length, with an average length $b$; the
**Politis–White rule** picks $b$ from the data's autocorrelation.

### Example of a 95% interval

1. Compute the loss difference $d_t$ for every test day.
2. Draw 10,000 block-bootstrap samples; compute $\bar d$ in each.
3. The 2.5th and 97.5th percentiles of those 10,000 values form the 95%
   interval for the true average difference.

If the interval excludes zero, the difference is significant.

---

## 5.8 Multiple testing and data snooping

### The idea

Try enough models and one will look good by luck. With nine models and three
horizons, a few "significant" results are expected even if all models were
equally good. This is **data snooping**: the more you look, the more you find.

The project's defences:

- **Pre-registration:** models, horizons, losses and success criteria are
  written down and frozen **before** any forecast is scored.
- **Counting trials:** every variant tried is logged, and the total is
  reported.
- **The MCS**, which accounts for comparing many models at once.
- **One holdout run:** after everything is frozen, the 2024–2026 data are used
  once, as a final check that nothing was tuned to the validation period.

### Going deeper

White's **Reality Check** (2000) and Hansen's **SPA test** (2005) test whether the
best of many models really beats a benchmark, allowing for the search. With
several hypotheses tested, p-values can also be adjusted, for example with the
**Holm** method: sort the p-values, and compare the smallest with α/m, the next
with α/(m−1), and so on.

---

## 5.9 Looking at different conditions

Average losses can hide where a model wins. The results are also reported:

- in **calm** and **stressed** periods (for example the most volatile 10% of
  days against the rest);
- for the **Covid crash** (spring 2020) on its own.

These are reported, not used to decide the winner.

---

## 5.10 Summary in six lines

1. The true variance is never observed; forecasts are scored against a noisy
   proxy.
2. QLIKE and MSE are robust: they rank forecasts correctly on average despite
   the noise. QLIKE is primary and punishes under-forecasting more.
3. Mincer–Zarnowitz checks for bias: outcome on forecast, ideally intercept 0
   and slope 1.
4. Diebold–Mariano tests whether two models' average losses differ, using a
   long-run variance because losses are autocorrelated.
5. The Model Confidence Set keeps the models that cannot be told apart from the
   best.
6. Block bootstraps respect autocorrelation; pre-registration and trial counts
   guard against data snooping.

---

## 5.11 Interview questions

**Q1.** Why can't you simply compare volatility forecasts with the true
volatility?

<details><summary>Answer</summary>

True volatility is never observed. Forecasts are compared with a proxy such as
realised variance, which is unbiased but noisy, so the loss function must be
robust to that noise.

</details>

**Q2.** What is QLIKE and why is it the primary loss?

<details><summary>Answer</summary>

$\text{RV}/\hat\sigma^2 - \ln(\text{RV}/\hat\sigma^2) - 1$. It is robust to proxy
noise (Patton 2011), depends only on the ratio of proxy to forecast so calm and
volatile days count alike, and punishes under-forecasting more than
over-forecasting, which suits risk management.

</details>

**Q3.** How does the Diebold–Mariano test work, and why does it need a long-run
variance?

<details><summary>Answer</summary>

It tests whether the average loss difference between two models is zero, by
dividing the average difference by its standard error. Loss differences are
autocorrelated (errors cluster in volatile periods, and multi-day targets
overlap), so the standard error must use a Newey–West long-run variance;
otherwise it is too small and differences look too significant.

</details>

**Q4.** Explain the Model Confidence Set in two sentences.

<details><summary>Answer</summary>

Starting from all models, repeatedly test whether the remaining models have
equal expected loss, and remove the worst one whenever the test rejects. The
models left when the test stops rejecting form a set that contains the best
model with the chosen confidence, such as 90%.

</details>

**Q5.** Why would plain bootstrap resampling of daily losses be wrong?

<details><summary>Answer</summary>

It resamples days independently, which destroys the autocorrelation in the
losses. The bootstrap samples then look more informative than the real data, so
the intervals are too narrow. A block bootstrap resamples runs of consecutive
days to keep the dependence.

</details>

---

## 5.12 How the evaluation code works

`src/realised_vol/losses.py` has the two losses, as one line each; QLIKE refuses
any zero or negative value rather than returning a silent NaN.

`src/realised_vol/evaluate.py`, per horizon:

1. **Common sample:** keep only origins where all nine models forecast and the
   target exists, so every model is scored on the same days.
2. **Losses:** QLIKE and MSE per origin and model.
3. **Newey–West lag:** $L = h - 1 + \lfloor 4(T/100)^{2/9} \rfloor$, which is 7 at
   1 day with about 1,000 origins.
4. **Diebold–Mariano:** for each pair, the mean loss difference divided by
   $\sqrt{\text{LRV}/T}$, with the long-run variance from the Bartlett weights.
5. **MCS:** `arch.bootstrap.MCS` with the range statistic, a stationary
   bootstrap and a Politis–White block length.
6. **Intervals:** a stationary bootstrap of each loss difference, taking the
   2.5th and 97.5th percentiles of the resampled means.
7. **Mincer–Zarnowitz:** OLS of the target on the forecast, and a Wald test of
   $a = 0, b = 1$ using the Newey–West covariance from `har.py`.
8. **Verdict:** the three pre-registered criteria, with Holm-adjusted p-values.
