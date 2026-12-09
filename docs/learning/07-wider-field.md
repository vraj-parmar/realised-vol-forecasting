# 7. The wider volatility field

This project measures and forecasts volatility from **past prices**. Most of the
volatility business works with volatility **implied by option prices**, and
trades volatility directly. This note covers what an interviewer for a
volatility role will expect: options and implied volatility, the volatility
surface, the VIX, the variance risk premium, variance swaps, what a volatility
desk does, and the models beyond GARCH. Same order as before: the idea, an
example, the maths, then going deeper.

---

## 7.1 Options in one page

### The idea

An **option** is the right, but not the obligation, to trade an asset at a fixed
price (the **strike**, $K$) on or before a date (the **expiry**, $T$).

- A **call** pays $\max(S_T - K, 0)$: it gains if the price ends above the strike.
- A **put** pays $\max(K - S_T, 0)$: it gains if the price ends below the strike.

An option's value depends heavily on **how much the price is likely to move**
before expiry. More volatility means a better chance of a large payoff, while
the loss is capped at the price paid. So options are, above all, bets on
volatility.

---

## 7.2 Black–Scholes and implied volatility

### The idea

The Black–Scholes model (1973) gives a price for a European option if the asset
follows a random walk in log price with **constant** volatility $\sigma$. Every
input is observable except $\sigma$.

### The maths

For a call, with interest rate $r$ and time to expiry $T$ in years:

$$C = S N(d_1) - K e^{-rT} N(d_2) \qquad d_1 = \frac{\ln(S/K) + (r + \sigma^2/2)T}{\sigma\sqrt{T}} \qquad d_2 = d_1 - \sigma\sqrt{T}$$

$N$ is the standard normal cumulative distribution.

### Implied volatility

Turn the formula round: take the **market price** of the option and solve for
the $\sigma$ that reproduces it. That number is the **implied volatility**: the
market's price of future volatility, quoted in the same units as realised
volatility.

### Example

At-the-money call ($S = K = 100$), one month ($T = 1/12$), $r = 0$, $\sigma = 0.20$:
the price is about **2.30**. A handy rule of thumb for at-the-money options is
$0.4 \times S \times \sigma\sqrt{T} = 0.4 \times 100 \times 0.2 \times 0.289 \approx 2.31$.
If the market charged 2.88 instead, the implied volatility would be about 25%.

### The Greeks

| Greek | Sensitivity of the option value to… | Example above |
|---|---|---|
| Delta | the asset price | 0.51 |
| Gamma | delta itself, as the price moves | 0.069 per point |
| Vega | implied volatility | 0.115 per vol point |
| Theta | the passage of time | negative for a bought option |

---

## 7.3 The volatility surface

### The idea

If Black–Scholes were exactly right, every option on the same index would have
the same implied volatility. They do not. Plotting implied volatility by strike
and expiry gives the **volatility surface**.

- **Skew (or smile) across strikes.** For equity indices, low-strike puts have
  much higher implied volatility than high-strike calls: the **skew**. Investors
  pay up for crash protection, and the leverage effect (note 1) means falls come
  with higher volatility. Single currencies often show a more symmetric
  **smile**.
- **Term structure across expiries.** In calm markets longer-dated implied
  volatility is usually **higher** than short-dated (upward sloping,
  "contango"). In a crisis short-dated volatility jumps above long-dated
  (**inverted**, "backwardation"), because the turmoil is expected to fade:
  mean reversion again.

### Why it matters

Traders quote and risk-manage the whole surface, not single numbers. A model
that cannot reproduce the skew misprices the products traded most.

---

## 7.4 The VIX

### The idea

The **VIX** (Cboe) measures the 30-day implied volatility of the S&P 500. Since
2003 it is computed **model-free**: from a whole strip of out-of-the-money S&P
500 puts and calls, not from Black–Scholes.

### The maths, in outline

$$\sigma^2_{\text{VIX}} = \frac{2}{T}\sum_i \frac{\Delta K_i}{K_i^2} e^{rT} Q(K_i) - \frac{1}{T}\left(\frac{F}{K_0} - 1\right)^2 \qquad \text{VIX} = 100 \times \sigma_{\text{VIX}}$$

$Q(K_i)$ is the price of the out-of-the-money option at strike $K_i$, $F$ the
forward price and $K_0$ the first strike below it. Two expiries around 30 days
are combined to hit exactly 30 days. The $1/K^2$ weights come from the
replication of a variance swap (section 7.6).

### Reading it

- VIX 20 means the market prices about 20% annualised volatility over the next
  30 days, or about $20/\sqrt{252} \approx 1.26$, that is 1.26% a day.
- $\text{VIX}^2/12$ approximates the expected variance over the next month in
  %²: VIX 20 gives about 33, a monthly volatility of about 5.8%.
- It rises sharply in sell-offs, which is why it is called the "fear gauge".

---

## 7.5 The variance risk premium (VRP)

### The idea

Compare implied variance (what options charge) with the variance that is then
realised. On average, **implied is higher than realised**:

$$\text{VRP}_t = \text{implied variance}_t - \mathbb{E}_t[\text{realised variance}_{t \to t+30}]$$

### Why it is usually positive

- Investors want protection against crashes, when volatility spikes and
  everything else falls together. Insurance is worth more than its expected
  payout to the buyer, so sellers can charge a premium.
- Volatility sellers take on large, sudden losses in crises (short gamma, short
  vega), and need paying for that risk.

### What it means for this project

The realised forecasts here are forecasts of $\mathbb{E}[\text{realised variance}]$. Subtracting
one from the VIX gives an estimate of the VRP; Bollerslev, Tauchen and Zhou
(2009) found the VRP helps predict stock returns. This was the project's
optional extension (VIX data, subject to Cboe's terms of use).

---

## 7.6 Variance swaps

### The idea

A **variance swap** pays the difference between realised variance over a period
and a strike fixed today:

$$\text{payoff} = N_{\text{var}} \times (\sigma^2_{\text{realised}} - K_{\text{var}})$$

It is a pure bet on volatility: no delta hedging needed by the buyer.

### Quoting

Strikes are quoted in volatility points; the size in **vega notional**, with
$N_{\text{var}} = N_{\text{vega}} / (2 K_{\text{vol}})$, so that for small moves a
1-point rise in volatility gains about $N_{\text{vega}}$.

### Example

Strike 20, vega notional £10,000, so $N_{\text{var}} = 10{,}000/40 = 250$ per variance point; realised
volatility 25:

payoff $= 250 \times (25^2 - 20^2) = 250 \times 225 =$ **£56,250**.

A 5-point move earned more than $5 \times 10{,}000$, because the payoff is in
variance (convex in volatility).

### Replication

A variance swap can be replicated by a static strip of out-of-the-money options
weighted by $1/K^2$, plus a delta hedge (Demeterfi, Derman, Kamal and Zou 1999).
That is exactly why the VIX formula has $1/K^2$ weights.

---

## 7.7 What a volatility trading desk does

- **Market making** in options and variance products: quoting prices, then
  hedging the risk.
- **Delta hedging**: offsetting the option's sensitivity to the index with the
  index itself, so that what is left is mostly a position in volatility.
- **Gamma scalping**: a delta-hedged long option gains when the index moves
  (it rebalances by buying low and selling high), and loses theta each day.
  Its profit over a short period is about

  $\tfrac{1}{2} \Gamma S^2(\sigma^2_{\text{realised}} - \sigma^2_{\text{implied}}) \Delta t$

  so it makes money when **realised** volatility beats **implied**. Forecasting
  realised volatility is exactly what tells a desk whether options are cheap or
  dear.
- **Relative value**: trading one part of the surface against another (skew,
  term structure, index against single stocks, which is dispersion trading).
- **Risk management** of vega, gamma, skew and the surface as a whole.

### Example of gamma scalping

The one-month at-the-money call above has gamma 0.069. If one day's realised
volatility is 30% against 20% implied, the delta-hedged profit for that day is
about $\tfrac{1}{2} \times 0.069 \times 100^2 \times (0.30^2 - 0.20^2) / 252 \approx 0.07$
per option, against a price of 2.30.

---

## 7.8 Volatility as an asset class

Volatility can be bought and sold through options, variance swaps, VIX futures
and options, and exchange-traded products. Key features: it is **negatively
correlated** with equities (a hedge), it **mean-reverts**, and selling it earns
the VRP most of the time but loses heavily in crises (February 2018 and March
2020 are standard examples).

---

## 7.9 Beyond GARCH: stochastic and rough volatility (further reading)

- **Stochastic volatility** treats volatility as its own random process. In the
  **Heston model** (1993) the variance $v_t$ mean-reverts to a level $\theta$ at
  speed $\kappa$, with its own noise of size $\xi$:

  $dv_t = \kappa(\theta - v_t) dt + \xi\sqrt{v_t} dW_t$

  A negative correlation $\rho$ between price and variance shocks produces the
  equity skew, and there is a near-closed-form option price.
- **Rough volatility** (Gatheral, Jaisson and Rosenbaum 2018): log-volatility
  behaves like a fractional Brownian motion with a Hurst exponent of about 0.1,
  much "rougher" than a standard random walk (0.5). It fits realised volatility
  data and the short-dated skew remarkably well, and links to the long memory
  that HAR approximates.

---

## 7.10 Summary in six lines

1. Options are bets on volatility; implied volatility is the volatility that
   makes Black–Scholes match the market price.
2. The volatility surface has an equity skew (puts dearer) and a term structure
   that inverts in crises.
3. The VIX is a model-free 30-day implied volatility of the S&P 500.
4. The variance risk premium (implied above realised) is usually positive:
   investors pay for crash insurance.
5. Variance swaps pay realised minus strike variance and are replicated with
   $1/K^2$-weighted options.
6. Desks delta-hedge and gamma-scalp: they profit when realised beats implied,
   which is why realised forecasts matter.

---

## 7.11 Interview questions

**Q1.** What is implied volatility, and how does it differ from realised
volatility?

<details><summary>Answer</summary>

Implied volatility is the volatility that makes a pricing model such as
Black–Scholes reproduce an option's market price: the market's forward-looking
price of volatility. Realised volatility is measured afterwards from actual
price moves. Implied is usually above realised on average, the variance risk
premium.

</details>

**Q2.** Why do equity index options have a skew?

<details><summary>Answer</summary>

Low-strike puts trade at higher implied volatility than high-strike calls
because investors pay for crash protection, and because volatility rises when
prices fall (the leverage effect), so large falls are more likely than a
constant-volatility model assumes.

</details>

**Q3.** How is the VIX calculated, and what does a VIX of 20 mean?

<details><summary>Answer</summary>

From a strip of out-of-the-money S&P 500 puts and calls weighted by $1/K^2$, the
model-free replication of a 30-day variance swap, interpolated to exactly 30
days. VIX 20 means about 20% annualised implied volatility over the next 30
days, roughly 1.26% a day.

</details>

**Q4.** Why is the variance risk premium usually positive?

<details><summary>Answer</summary>

Because volatility spikes in crashes, when investors' wealth falls; protection
against that state is valuable, so buyers pay more than the expected payout.
Sellers are compensated for bearing large, sudden losses in crises.

</details>

**Q5.** You are long a delta-hedged option. When do you make money?

<details><summary>Answer</summary>

When realised volatility exceeds the implied volatility paid. Gamma gains from
rebalancing (about $\tfrac{1}{2}\Gamma S^2 \sigma^2_{\text{realised}}$ per unit time)
then exceed the theta lost (set by implied volatility).

</details>

**Q6.** What is a variance swap and why is its payoff convex in volatility?

<details><summary>Answer</summary>

A contract paying realised variance minus a fixed strike, scaled by a variance
notional. Because it pays on variance, the square of volatility, a rise in
volatility gains more than an equal fall loses. It is replicated with a static
$1/K^2$ strip of options plus a delta hedge.

</details>
