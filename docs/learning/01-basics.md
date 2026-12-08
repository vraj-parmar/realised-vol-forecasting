# 1. Basics: returns, volatility and the stylised facts

The building blocks for everything else in the project. Every later note
assumes these.

## 1.1 Returns and log returns

A **return** is the percentage change in price from one time to the next.

**Simple return:**

$$R_t = \frac{P_t - P_{t-1}}{P_{t-1}} = \frac{P_t}{P_{t-1}} - 1$$

**Log return** (also called the continuously compounded return):

$$r_t = \ln P_t - \ln P_{t-1} = \ln\!\left(\frac{P_t}{P_{t-1}}\right) = \ln(1 + R_t)$$

Why I use log returns in this project:

1. **They add up over time.** The log return over several periods is the sum of
   the one-period log returns, because the logarithm turns a product into a sum:

   $$\ln\frac{P_T}{P_0} = \ln\frac{P_1}{P_0} + \ln\frac{P_2}{P_1} + \dots + \ln\frac{P_T}{P_{T-1}} = \sum_{t=1}^{T} r_t$$

   This is what lets me build a daily measure out of intraday returns: the
   day's return is the sum of its 5-minute log returns. Simple returns do not
   add up; they compound: $1 + R_{0\to T} = \prod_t (1 + R_t)$.

2. **They are symmetric.** A fall of 50% followed by a rise of 50% leaves me at
   75% of where I started. In log returns that is $\ln 0.5 + \ln 1.5 = -0.693 + 0.405 = -0.288$,
   which correctly says I lost money. The simple returns, −50% and +50%, would
   suggest I broke even.

3. **For small moves the two are nearly equal.** A Taylor expansion gives
   $\ln(1+R) = R - R^2/2 + R^3/3 - \dots$, so $r \approx R$ when $R$ is small.
   For one-minute or five-minute index returns (a few hundredths of a percent)
   the difference is negligible. For daily returns the gap is still small (about
   0.005 percentage points on a 1% move), but it grows quickly with large moves.

## 1.2 Volatility and variance

**Variance** measures how spread out returns are around their mean: the average
squared deviation.

$$\sigma^2 = \mathbb{E}\big[(r_t - \mu)^2\big]$$

**Volatility** is the square root of variance, $\sigma$. It is in the same units
as returns (percent), which makes it easier to talk about: "the S&P moves about
1% a day".

Two points matter for this project:

- **Variance adds up; volatility does not.** If daily returns are independent,
  the variance of a sum is the sum of the variances. So the variance of a
  5-day return is 5 times the daily variance, but its volatility is only
  $\sqrt{5}$ times the daily volatility. This is why models forecast
  **variance** and only convert to volatility at the end.
- **At short horizons the mean is close to zero.** A typical daily mean return
  for an index is around 0.03%, while daily volatility is around 1%. So
  practitioners usually skip demeaning and estimate variance as the average
  squared return, $\hat\sigma^2 = \frac{1}{n}\sum r_t^2$. Estimating the mean
  adds more noise than it removes. Realised variance (note 2) uses exactly this
  idea: it sums squared intraday returns without subtracting a mean.

## 1.3 Annualisation with √252

Volatility is usually quoted **per year**, so that numbers from different
horizons can be compared. There are about 252 trading days in a year.

If daily returns are independent with the same variance $\sigma^2_{\text{day}}$,
the yearly log return is the sum of 252 daily ones, so:

$$\sigma^2_{\text{year}} = 252\,\sigma^2_{\text{day}} \qquad\Rightarrow\qquad \sigma_{\text{year}} = \sqrt{252}\,\sigma_{\text{day}} \approx 15.87\,\sigma_{\text{day}}$$

Rules of thumb: 1% a day is about 16% a year; 20% a year is about 1.26% a day.

**When the √252 rule is wrong.** It assumes returns are uncorrelated and have
the same variance every day. Neither is quite true:

- if returns are positively autocorrelated (trending), the true yearly variance is
  larger than 252 × daily; if they mean-revert, it is smaller;
- variance changes over time (section 1.4), so "the" daily variance is really an
  average;
- weekends and holidays: a Monday return covers three calendar days but is
  treated as one trading day. Volatility is driven mainly by trading and news,
  not calendar time, so counting trading days works better.

In this project I annualise only to report numbers in familiar units and in the
volatility-targeting step. Forecasts and losses are computed on daily variance.

## 1.4 The stylised facts of volatility

"Stylised facts" are patterns found in almost every financial market and period.
Any volatility model has to reproduce them.

1. **Volatility clustering.** "Large changes tend to be followed by large
   changes, of either sign" (Mandelbrot, 1963). Calm periods and turbulent
   periods each persist. Returns themselves are almost uncorrelated, but
   **squared or absolute returns are strongly positively autocorrelated**. This
   is the fact that makes volatility forecastable at all, even though returns are
   not.

2. **Fat tails.** Large moves happen far more often than a normal distribution
   predicts. The measure is **kurtosis**, $\mathbb{E}[(r-\mu)^4]/\sigma^4$: it is 3
   for a normal distribution and often 5–20 or more for daily index returns. A
   normal distribution would put a daily fall of 5σ or more at about once in 14,000 years;
   indices have several per decade. Part of the fat tail comes from clustering:
   a mixture of calm and wild days has fatter tails than any single normal
   distribution. Returns scaled by a good volatility forecast, $r_t/\hat\sigma_t$,
   are much closer to normal.

3. **The leverage effect.** Volatility tends to rise more after a price fall than
   after a rise of the same size. So returns and future volatility are
   **negatively correlated**. The original explanation is financial leverage: a
   falling share price raises a firm's debt-to-equity ratio, making its equity
   riskier. That explains only a small part of it. Most of the rest is
   "volatility feedback" and fear: sell-offs trigger hedging, deleveraging and
   forced selling. GJR-GARCH (model M5) and the semivariances in SHAR (model M9)
   are built to capture this asymmetry.

4. **Mean reversion.** Volatility does not wander off forever. After a spike it
   drifts back towards a long-run level. This is why forecasts for 22 days
   ahead are closer to the long-run average than forecasts for tomorrow.

5. **Long memory.** The autocorrelation of absolute or squared returns decays
   **very slowly**: it is still clearly positive after 100 days or more. A
   GARCH(1,1) model implies the autocorrelation decays **exponentially**, like
   $\rho_k \propto (\alpha+\beta)^k$, which is too fast. The data look more like
   **hyperbolic** decay, $\rho_k \propto k^{-d}$. HAR (note 4) approximates this
   slow decay by combining daily, weekly and monthly averages. This fact is the
   main reason HAR is expected to beat GARCH.

## 1.5 Worked example

Five days of made-up closing prices for an index:

| Day | Price | Simple return | Log return | Squared log return (×10⁴) |
|---|---|---|---|---|
| 0 | 4000 | | | |
| 1 | 4040 | +1.0000% | +0.9950% | 0.9901 |
| 2 | 3990 | −1.2376% | −1.2453% | 1.5509 |
| 3 | 4010 | +0.5013% | +0.5000% | 0.2500 |
| 4 | 4030 | +0.4988% | +0.4975% | 0.2475 |
| 5 | 4000 | −0.7444% | −0.7472% | 0.5583 |

- The price ends where it started. The log returns sum to exactly **0**, which
  is correct. The simple returns sum to **+0.018%**, which is wrong: they do not
  add up.
- Average squared log return: $(0.9901 + 1.5509 + 0.2500 + 0.2475 + 0.5583)/5 \times 10^{-4} = 0.719 \times 10^{-4}$.
- Daily volatility: $\sqrt{0.719 \times 10^{-4}} = 0.848\%$.
- Annualised: $0.848\% \times \sqrt{252} = 13.5\%$.
- The textbook sample variance, which subtracts the mean and divides by
  $n-1 = 4$, gives a daily volatility of 0.948% instead. The mean here is zero,
  so all of the difference is $n$ against $n-1$. With five observations that
  matters; with the hundreds of days the models use, it does not.

## 1.6 Where this appears in the project

- Log returns on intraday grids: `src/realised_vol/grid.py` and
  `src/realised_vol/estimators.py` (stage 2).
- Annualisation: `src/realised_vol/voltarget.py` (stage 5).
- Stylised facts: checked on the development data once the daily table exists
  (stage 2). The plots go in `reports/`.

## 1.7 Interview questions

Try each one before opening the answer.

**Q1.** Why do volatility models usually work with log returns rather than simple
returns?

<details><summary>Answer</summary>

Log returns add up over time, so a day's return is the sum of its intraday
returns and a multi-day return is the sum of daily ones. This is what lets
realised variance be built from intraday returns. They are also symmetric
(a fall and an equal-sized log rise cancel out), and for small moves they are
almost equal to simple returns, so little is lost.

</details>

**Q2.** A stock has daily volatility of 2%. What is its annualised volatility,
and what assumption are you making?

<details><summary>Answer</summary>

About $2\% \times \sqrt{252} \approx 31.7\%$. The assumption is that daily
returns are uncorrelated and have the same variance each day, so that variances
add. If returns trend (positive autocorrelation), the true figure is higher; if
they mean-revert, it is lower. Changing volatility also means the 2% is only an
average.

</details>

**Q3.** Returns are close to unpredictable. Why, then, can volatility be
forecast?

<details><summary>Answer</summary>

Because of volatility clustering. The sign of tomorrow's return is close to a
coin toss, so returns show almost no autocorrelation. But the size of returns
persists: squared and absolute returns are strongly autocorrelated. A turbulent
day is likely to be followed by another one. Models exploit that persistence.
Mean reversion also helps, because extreme volatility tends to move back towards
its long-run level.

</details>

**Q4.** What is the leverage effect, and is financial leverage the real cause?

<details><summary>Answer</summary>

It is the negative correlation between returns and future volatility: falls
raise volatility more than rises of the same size. The name comes from the idea
that a falling share price raises a firm's debt-to-equity ratio and so the risk
of its equity. That mechanism is too small to explain the effect, which is also
strong in indices. Volatility feedback (higher risk raises the required return,
pushing prices down), hedging demand and forced deleveraging in sell-offs
explain more of it.

</details>

**Q5.** What does "long memory" in volatility mean, and why does it matter for
the choice between GARCH and HAR?

<details><summary>Answer</summary>

The autocorrelation of squared or absolute returns decays very slowly, roughly
hyperbolically, and stays positive for months. GARCH(1,1) implies an exponential
decay at rate $\alpha+\beta$, which is too fast, so it forgets old shocks too
quickly. HAR combines daily, weekly and monthly averages of realised variance.
That mixture of short and long components gives a slow, nearly hyperbolic decay
with only a few parameters, which is a main reason it usually forecasts better.

</details>
