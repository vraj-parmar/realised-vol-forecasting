# 6. Using volatility forecasts

A volatility forecast is only worth something if it changes a decision. This
note covers the three most common uses: sizing positions to a risk target,
spreading risk across assets, and measuring how much could be lost. Same order
as before: the idea, an example, the maths, then going deeper.

---

## 6.1 Volatility targeting

### The idea

Instead of holding a fixed amount of an asset, hold an amount that keeps the
position's **risk** steady. When volatility is high, hold less; when it is low,
hold more. The result is a position whose day-to-day swings stay roughly the
same size.

### The maths

With a target annual volatility $\sigma^{\ast}$ and a forecast annual volatility
$\hat\sigma_{t+1}$ for tomorrow:

$$w_t = \frac{\sigma^{\ast}}{\hat\sigma_{t+1}}$$

The position's volatility is then about $w_t \times \sigma_{t+1} \approx \sigma^{\ast}$,
if the forecast is right. In practice a **cap** stops the position growing
without limit in very calm markets.

### Example

Target 10% a year. The forecast is 20%, so the weight is $10/20 = 0.5$: hold half
of the capital in the asset. If the forecast falls to 8%, the weight is
$10/8 = 1.25$, which needs leverage. This project caps the weight at 2.

### Why it can improve returns, not just risk

- **Volatility clusters** (note 1), so today's forecast says a lot about the next
  few weeks: cutting the position when volatility rises avoids much of the
  turbulent period.
- **The leverage effect**: falls tend to come with rising volatility. Scaling
  down as volatility rises means holding less exactly when prices tend to be
  falling.

Moreira and Muir (2017) found that volatility-managed versions of many
factor portfolios had higher Sharpe ratios. Cederburg, O'Doherty, Wang and Yan
(2020) questioned how much of that survives out of sample and after costs:
the gains are fragile and differ a lot across strategies.

### What this project found

GARCH kept a trend position closer to 10% than HAR, although HAR scored better
on QLIKE. Targeting rewards getting the **average level** right, because every
position is divided by the forecast. A forecast that is good at timing but sits
too low on average makes every position too large. Lesson: the right loss
function depends on how the forecast will be used.

---

## 6.2 Risk parity

### The idea

A portfolio of 60% shares and 40% bonds looks balanced by money, but shares are
about three times as volatile, so almost all of the **risk** comes from the
shares. **Risk parity** sizes each asset so that each contributes the same risk.

### Example (two assets, no correlation)

Shares with 16% volatility and bonds with 5%. Weight each in proportion to
$1/\sigma$:

- shares: $1/16 = 0.0625$; bonds: $1/5 = 0.2$; total 0.2625;
- weights: shares $0.0625 / 0.2625 = 0.238$ (23.8%), bonds $0.2/0.2625 = 0.762$ (76.2%).

Each now contributes the same volatility: $0.238 \times 16 = 0.762 \times 5 \approx 3.8$
percentage points. With correlations, the exact solution needs the full
covariance matrix, but the idea is the same.

### Why forecasts matter here

The weights depend directly on the volatility forecasts, so a better forecast
of each asset's volatility gives better-balanced risk. Many funds rebalance
these weights monthly.

---

## 6.3 Value at risk (VaR)

### The idea

**Value at risk** answers: "what is the loss that I will not exceed on, say, 99%
of days?" A 1-day 99% VaR of £28,000 means that on about 1 day in 100 the loss
should be larger than £28,000.

### The maths (normal returns)

If tomorrow's return is normal with mean about 0 and volatility $\sigma$, the 99%
VaR for a position of value $V$ is

$$\text{VaR}_{0.99} = z_{0.99} \times \sigma \times V \qquad z_{0.99} \approx 2.326$$

where $z_{0.99}$ is the point that the standard normal distribution exceeds with
1% probability.

### Example

Position £1,000,000, forecast daily volatility 1.2%:

- 1-day 99% VaR $= 2.326 \times 0.012 \times 1{,}000{,}000 \approx$ **£27,900**.
- 10-day VaR, with the square-root-of-time rule (note 1): $27{,}900 \times \sqrt{10} \approx$ **£88,300**.

### Going deeper: weaknesses of VaR

- It says nothing about **how bad** the loss is beyond the threshold.
- Returns have **fat tails** (note 1), so the normal $z$ understates extreme
  losses. Alternatives are a Student-t distribution, historical simulation
  (the actual distribution of past returns), or **filtered historical
  simulation**: past returns divided by their own volatility forecast, then
  multiplied by today's forecast.
- VaR is not **sub-additive**: the VaR of two positions together can exceed the
  sum of their separate VaRs, which contradicts the idea that diversification
  reduces risk.

### Backtesting VaR

Count the **exceedances**: days when the loss was bigger than the VaR. A correct
99% VaR is exceeded on about 1% of days, so 2–3 times in a year of 250 days.
The **Kupiec test** checks whether the count is too far from that; the
**Christoffersen test** also checks that exceedances do not cluster, which they
will if the volatility forecast reacts too slowly.

---

## 6.4 Expected shortfall (ES)

### The idea

**Expected shortfall** asks: "on the days that are worse than the VaR, what is
the **average** loss?" It looks into the tail instead of stopping at its edge.
Banking rules (the Basel framework's Fundamental Review of the Trading Book)
moved market-risk capital from 99% VaR to 97.5% expected shortfall for this
reason.

### The maths (normal returns)

$$\text{ES}_{\alpha} = \sigma \times \frac{\varphi(z_\alpha)}{1 - \alpha} \times V$$

where $\varphi$ is the standard normal density. At 99% the multiplier is about
2.665, against 2.326 for VaR.

### Example

Same position: 99% ES $= 2.665 \times 0.012 \times 1{,}000{,}000 \approx$ **£32,000**.
On the worst 1% of days, the average loss is about £32,000.

---

## 6.5 Position sizing more generally

- **Fixed fractional**: risk a fixed share of capital per trade, sized by the
  stop distance or by the forecast volatility.
- **Kelly criterion**: the growth-maximising fraction is about expected excess
  return divided by variance, $\mu/\sigma^2$. In practice traders use a fraction
  of it ("half Kelly"), because $\mu$ is estimated badly.
- **Volatility-adjusted stops**: place stop-losses a multiple of the forecast
  volatility away, so they are not hit by ordinary noise.

All of them need a volatility forecast, and all of them are hurt by a forecast
whose average level is wrong.

---

## 6.6 Summary in five lines

1. Volatility targeting holds $\sigma^{\ast}/\hat\sigma$ of the asset, so risk stays steady.
2. Risk parity weights assets so that each contributes equal risk.
3. VaR is the loss not exceeded with a given probability; with normal returns
   it is $z \times \sigma \times V$.
4. Expected shortfall is the average loss beyond the VaR; it is now the
   regulatory standard.
5. Every use depends on the forecast's average level as well as its timing.

---

## 6.7 Interview questions

**Q1.** How does volatility targeting work, and why might it raise a Sharpe
ratio?

<details><summary>Answer</summary>

Hold target volatility divided by forecast volatility of the asset, so the
position's risk stays roughly constant. Because volatility clusters and tends
to rise when prices fall, cutting exposure when volatility rises avoids part of
the turbulent, often falling periods, which can raise risk-adjusted returns. The
evidence is mixed out of sample once costs are included.

</details>

**Q2.** A £1m position has a forecast daily volatility of 1.2%. What is its
1-day 99% VaR under normality, and what are the problems with that number?

<details><summary>Answer</summary>

About 2.326 × 1.2% × £1m ≈ £27,900. Problems: returns have fat tails, so the
normal assumption understates extreme losses; VaR says nothing about losses
beyond it; and it is not sub-additive. Expected shortfall addresses the second
point, and fat-tailed or historical methods the first.

</details>

**Q3.** What is the difference between VaR and expected shortfall?

<details><summary>Answer</summary>

VaR is a threshold: the loss exceeded with a given small probability.
Expected shortfall is the average loss on the days beyond that threshold, so it
measures how bad the tail is. It is sub-additive and is the basis of current
market-risk capital rules.

</details>

**Q4.** How would you check whether a VaR model is any good?

<details><summary>Answer</summary>

Backtest it: count the days the loss exceeded the VaR. A 99% VaR should be
exceeded on about 1% of days (Kupiec test), and exceedances should not cluster
together (Christoffersen test). Clustered exceedances point to a volatility
forecast that reacts too slowly.

</details>

**Q5.** In this project HAR forecast better on QLIKE but GARCH targeted
volatility better. What does that teach you?

<details><summary>Answer</summary>

That the evaluation should match the use. QLIKE mainly rewards following the
ups and downs of variance; position sizing divides by the forecast, so a
forecast that is too low on average makes every position too large. A forecast
used for sizing should be judged on its level and calibration as well as its
timing.

</details>
