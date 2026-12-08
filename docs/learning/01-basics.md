# 1. Basics: returns, volatility and the stylised facts

This note starts from nothing and builds up. Each idea follows the same order:

1. **The idea** in plain words.
2. **An example** with small, easy numbers.
3. **The maths**, with every symbol explained.
4. **Going deeper**: finer points, worth reading once the first three are clear.

Every later note builds on this one.

---

## 1.1 Prices and what an index is

**The idea.** A **stock index** is one number that tracks a basket of company
shares. The S&P 500 follows 500 large US companies; the Nasdaq-100 follows 100
large companies listed on the Nasdaq exchange, mostly technology firms. When
most of those shares go up, the index goes up.

This project uses **CFD** prices for these indices. A CFD ("contract for
difference") is a contract with a broker that pays the change in the index
price. It is not the index itself, but it moves with it almost exactly, and its
price is quoted almost 24 hours a day.

Each quote has two prices:

- the **bid**: the price someone will pay me if I sell;
- the **ask**: the price I must pay if I buy.

The ask is always a little higher than the bid. The gap is the **spread**, and
it is a cost of trading. My data hold only the bid.

---

## 1.2 Returns: how much did the price move?

### The idea

A price on its own says little. "The index is at 4,000" means nothing until I
compare it with yesterday. What matters is the **change**, and as a percentage,
so that a move in a 4,000-point index can be compared with a move in a 100-point
one. That percentage change is called the **return**.

### Example

The index closes at 100 on Monday and 102 on Tuesday.

- Change: 102 − 100 = 2 points.
- Return: 2 / 100 = 0.02 = **+2%**.

### The maths

Write $P_t$ for the price at time $t$ ("t" just counts the days: day 1, day 2,
…), and $P_{t-1}$ for the price one step earlier. The **simple return** is:

$$R_t = \frac{P_t - P_{t-1}}{P_{t-1}} = \frac{P_t}{P_{t-1}} - 1$$

With the example: $R = 102/100 - 1 = 0.02$.

---

## 1.3 Log returns: returns that add up

### The problem with simple returns

Suppose the price goes **up 10%**, then **down 10%**.

- Start at 100. Up 10% → 110. Down 10% of 110 → 99.
- I have **lost 1%**, but the two returns, +10% and −10%, add up to **0%**.

So simple returns **cannot be added** to get the total return. This is a real
problem for this project: I want to build a day's movement out of many small
5-minute movements, and that only works if the pieces add up.

### The fix: the logarithm

The **natural logarithm**, written $\ln$, is a function that turns
multiplication into addition: $\ln(a \times b) = \ln a + \ln b$. It is the key on a
calculator marked "ln".

Prices **multiply** from one day to the next: $99 = 100 \times 1.1 \times 0.9$. Taking
the logarithm turns those multiplications into additions. So instead of the
simple return, I use the **log return**:

$$r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)$$

(a small $r$ for log returns, a capital $R$ for simple returns).

### Example, again

| Step | Price | Simple return | Log return |
|---|---|---|---|
| Start | 100 | | |
| Day 1 | 110 | +10% | ln(110/100) = ln 1.1 = **+0.0953** (+9.53%) |
| Day 2 | 99 | −10% | ln(99/110) = ln 0.9 = **−0.1054** (−10.54%) |
| **Total** | | adds to 0% ✗ | adds to **−0.0101** ✓ |

And the true total, worked out directly: $\ln(99/100) = \ln 0.99 = -0.0101$. The
log returns add up to exactly the right answer.

### Why the two are almost the same for small moves

For +2%: the simple return is 0.0200 and the log return is ln 1.02 = 0.0198.
Almost identical. The smaller the move, the closer they are. Five-minute moves in
an index are tiny (a few hundredths of a percent), so for them the difference is
negligible. The gap only matters for big moves, like the 10% above.

### Going deeper

**Why they add up, in symbols.** Over $T$ days, the total log return is
$\ln(P_T/P_0)$. The total price ratio is the product of the daily ratios, so:

$$\ln\frac{P_T}{P_0} = \ln\left(\frac{P_1}{P_0} \cdot \frac{P_2}{P_1} \cdots \frac{P_T}{P_{T-1}}\right) = r_1 + r_2 + \cdots + r_T$$

Every middle price cancels out: $P_1$ is on the bottom of one fraction and the
top of the next.

**Why they are close for small moves.** A Taylor expansion (a way of writing a
function as a sum of simpler terms) gives:

$$\ln(1+R) = R - \frac{R^2}{2} + \frac{R^3}{3} - \cdots$$

When $R$ is small, $R^2$ is tiny, so $r \approx R$.

**Symmetry.** A 50% fall followed by a 50% rise leaves 75% of the money. Log
returns show this loss: $\ln 0.5 + \ln 1.5 = -0.288 = \ln 0.75$. Simple returns,
−50% and +50%, wrongly suggest breaking even.

---

## 1.4 Averages and spread

Before volatility, two basic tools from statistics.

### The average (mean)

Add the numbers up and divide by how many there are. The average of 2, 4 and 6
is (2 + 4 + 6) / 3 = 4. Written with symbols, for $n$ numbers $x_1, \dots, x_n$:

$$\bar{x} = \frac{1}{n}\sum_{i=1}^{n} x_i$$

The symbol $\sum$ ("sigma") just means "add up all of these". The bar over $x$
means "average of $x$".

### Spread: two stocks with the same average

Daily returns of two made-up stocks over four days:

| Day | Stock A | Stock B |
|---|---|---|
| 1 | +1% | +3% |
| 2 | −1% | −3% |
| 3 | +1% | +3% |
| 4 | −1% | −3% |
| **Average** | **0%** | **0%** |

Both average 0%, yet B is clearly riskier: it swings three times as far. The
average does not show this. I need a number for **how far the values spread
out around their average**. That number is volatility.

---

## 1.5 Variance and volatility: measuring the spread

### Building it step by step

**Try 1: average distance from the mean.** For stock A the distances from the
average (0) are +1, −1, +1, −1. Their average is 0. The ups and downs cancel,
so this tells me nothing.

**Try 2: square the distances first.** Squaring makes every value positive, so
nothing cancels: $1^2 = 1$, $(-1)^2 = 1$.

- Stock A: squares are 1, 1, 1, 1. Average = **1**.
- Stock B: squares are 9, 9, 9, 9. Average = **9**.

That average of squared distances is the **variance**. It measures spread, and
it has a useful side effect: because big distances are squared, big moves count
much more than small ones, which suits risk measurement.

**Try 3: undo the squaring.** The variance is in "percent squared", an awkward
unit. Taking the square root brings it back to percent:

- Stock A: $\sqrt{1}$ = **1%**.
- Stock B: $\sqrt{9}$ = **3%**.

That square root is the **standard deviation**. In finance, the standard
deviation of returns is called **volatility**. Now the numbers say what I could
see by eye: B is three times as volatile as A.

### The maths

For $n$ returns $r_1, \dots, r_n$ with average $\bar{r}$:

$$\text{variance: } \sigma^2 = \frac{1}{n}\sum_{i=1}^{n}(r_i - \bar{r})^2 \qquad \text{volatility: } \sigma = \sqrt{\sigma^2}$$

$\sigma$ is the Greek letter "sigma" (lower case). By custom, $\sigma$ means
volatility and $\sigma^2$ means variance.

### A simplification used throughout this project

For daily index returns, the average is tiny compared with the typical move:
about 0.03% against about 1%. So in practice the average is treated as 0, and
the variance is just **the average of the squared returns**:

$$\sigma^2 \approx \frac{1}{n}\sum_{i=1}^{n} r_i^2$$

Estimating the average from data would add more noise than it removes. This is
exactly how realised variance (note 2) works: add up the squared 5-minute returns
of a day.

### Why models forecast variance, not volatility

Variances can be added; volatilities cannot. The next section shows why. So the
models forecast variance, and I take the square root only at the end.

### Going deeper

- **Dividing by $n-1$.** Statistics textbooks often divide by $n-1$ instead of $n$
  when the average is also estimated from the same data. That corrects a small
  bias: the data sit a little closer to their own average than to the true one.
  With five numbers the difference is noticeable; with hundreds of days it is
  negligible. When the average is taken as 0 (not estimated), dividing by $n$ is
  the right choice.
- **Expectation.** Books often write variance as $\sigma^2 = \mathbb{E}[(r - \mu)^2]$.
  $\mathbb{E}$ ("expected value") means the long-run average if the situation
  repeated many times, and $\mu$ ("mu") is the true average return. The formula
  above, with $\frac{1}{n}\sum$, is how I estimate it from a sample.

---

## 1.6 From daily to yearly: the square-root-of-time rule

### The idea

Volatility is usually quoted **per year**, so that numbers can be compared. If a
stock moves about 1% a day, how much does it move in a year?

The tempting answer is "1% × 252 trading days = 252%". That is wrong, because
up days and down days partly **cancel**. The real answer grows much more slowly:
with the **square root** of time.

### Example: two days of coin tosses

Each day the price moves +1% or −1% with equal chance, like tossing a coin.
Over two days there are four equally likely outcomes:

| Day 1 | Day 2 | Two-day total | Squared |
|---|---|---|---|
| +1 | +1 | +2 | 4 |
| +1 | −1 | 0 | 0 |
| −1 | +1 | 0 | 0 |
| −1 | −1 | −2 | 4 |

- Average squared total = (4 + 0 + 0 + 4) / 4 = **2**. That is the two-day
  variance.
- Daily variance is $1^2 = 1$. So **variances add up**: 1 + 1 = 2. ✓
- Two-day volatility = $\sqrt{2}$ = **1.41%**, not 2%. Half the time the two
  days cancel.

### The maths

Variances add when the days are independent (one day's move tells nothing about
the next). Over $T$ days:

$$\sigma^2_{T\text{ days}} = T \times \sigma^2_{\text{day}} \qquad\Rightarrow\qquad \sigma_{T\text{ days}} = \sqrt{T} \times \sigma_{\text{day}}$$

A year has about 252 trading days, and $\sqrt{252} \approx 15.87$:

- 1% a day ≈ **16% a year**;
- 20% a year ≈ 20 / 15.87 ≈ **1.26% a day**.

The same rule gives the volatility over a week ($\sqrt{5} \approx 2.24$ days' worth)
and a month ($\sqrt{22} \approx 4.69$ days' worth), the horizons the models forecast.

### Going deeper: when the rule is wrong

The rule assumes each day is independent and equally volatile. In reality:

- if returns tend to **continue** (a rise followed by more rises), the yearly
  spread is **wider** than the rule says; if they tend to **reverse**, it is
  narrower;
- volatility **changes** over time (section 1.8), so "the daily volatility" is
  only an average;
- a Monday return covers a whole weekend, but counts as one trading day. Prices
  move mainly when markets trade and news arrives, so counting trading days, not
  calendar days, works better.

In this project I annualise only to report numbers in familiar units and to set
the volatility target in stage 5. All forecasts and scores use daily variance.

---

## 1.7 Two more statistical tools

The stylised facts in the next section need two more ideas.

### Correlation and autocorrelation

**Correlation** measures how two things move together, on a scale from −1 to +1:

- **+1**: when one is above its average, the other always is too;
- **0**: no straight-line relationship;
- **−1**: they always move in opposite directions.

**Autocorrelation** is the correlation of a series **with its own past**. "Does
today's value tell me anything about tomorrow's?" Autocorrelation at **lag 1**
compares each day with the next day; at **lag 5**, each day with the day five
days later.

### The normal distribution (the "bell curve")

Many quantities scatter around their average in a bell shape: most values near
the middle, fewer far out. For a **normal distribution**:

| Range | Share of values inside |
|---|---|
| within 1 standard deviation of the average | about 68% |
| within 2 standard deviations | about 95% |
| within 3 standard deviations | about 99.7% |

Moves beyond 4 or 5 standard deviations ("4σ", "5σ") should be **extremely**
rare. Section 1.8 shows that markets do not obey this.

---

## 1.8 The stylised facts: how volatility behaves in real markets

"Stylised facts" are patterns seen in almost every market and every period. A
good volatility model has to reproduce them. There are five that matter here.

### Fact 1: volatility clustering

**The idea.** Calm days tend to follow calm days, and wild days follow wild
days. Turbulence comes in spells.

**Example.** The size of daily moves, ignoring direction, in two made-up weeks:

| | Mon | Tue | Wed | Thu | Fri |
|---|---|---|---|---|---|
| Calm week | 0.3% | 0.5% | 0.2% | 0.4% | 0.3% |
| Stormy week | 2.5% | 3.1% | 1.8% | 2.9% | 2.2% |

Calm weeks and stormy weeks each hang together, though the **direction** (up or
down) of each day is still unpredictable.

**Why it matters most of all.** It explains why volatility can be forecast when
prices cannot. The direction of tomorrow's move is close to a coin toss, so the
autocorrelation of returns is near 0. But the **size** of moves persists, so the
autocorrelation of squared returns is clearly positive. If today was wild,
tomorrow will probably be wild too. All the models in this project exploit that.

### Fact 2: fat tails

**The idea.** Extreme days happen much more often than the bell curve predicts.

**Example.** If daily returns were normal, a fall of 5 standard deviations or
more would happen about **once in 14,000 years**. Stock indices have had several
in each decade (October 1987, 2008, March 2020).

**Going deeper.** The measure is **kurtosis**: the average of the fourth power of
the distances from the mean, divided by $\sigma^4$. It is 3 for a normal
distribution and often 5 to 20 or more for daily index returns. Part of the
reason is clustering itself: a mix of calm days (small spread) and stormy days
(big spread) has fatter tails than any single bell curve. If each day's return
is divided by a good forecast of that day's volatility, the result looks much
more normal. That is one way to check a volatility model.

### Fact 3: the leverage effect (bad news raises volatility more)

**The idea.** After a **fall**, volatility tends to rise more than after a rise of
the same size. Markets get nervous on the way down, not on the way up.

**Why it happens.** The name comes from an old explanation: when a company's
share price falls, its debt becomes larger relative to its value (higher
"leverage"), so its shares become riskier. That effect is real but far too
small. More of it comes from behaviour in sell-offs: investors rush to buy
protection, funds cut risk and are forced to sell, and fear spreads.

**In this project.** Models M5 (GJR-GARCH) and M9 (SHAR) have a separate term
for falls, to capture this.

### Fact 4: mean reversion

**The idea.** Volatility does not drift away for ever. After a spike it falls
back towards a normal, long-run level; after a long calm, it tends to pick up.

**In this project.** This is why a forecast for 22 days ahead is closer to the
long-run average than a forecast for tomorrow: over a month, today's unusual
level has time to fade.

### Fact 5: long memory

**The idea.** Volatility "remembers" for a long time. The autocorrelation of
squared returns is still positive 100 or more days apart. A stormy period
affects volatility for months, not just days.

**Going deeper.** There are two shapes of fading memory:

- **exponential decay**: the link shrinks by the same fraction each day, for
  example halving every 10 days, so after 100 days almost nothing is left;
- **hyperbolic decay**: the link shrinks quickly at first, then very slowly,
  so a little remains for a long time.

Real volatility looks hyperbolic. The classic GARCH model (note 3) produces
exponential decay, so it forgets too fast. The HAR model (note 4) mixes a daily,
a weekly and a monthly average, which together imitate the slow, hyperbolic
fade. This is the main reason HAR is expected to forecast better, and testing
that is the point of the project.

---

## 1.9 Putting it together: a worked example

Five days of made-up closing prices:

| Day | Price | Simple return | Log return | Log return squared |
|---|---|---|---|---|
| 0 | 4000 | | | |
| 1 | 4040 | +1.0000% | +0.9950% | 0.000099 |
| 2 | 3990 | −1.2376% | −1.2453% | 0.000155 |
| 3 | 4010 | +0.5013% | +0.5000% | 0.000025 |
| 4 | 4030 | +0.4988% | +0.4975% | 0.000025 |
| 5 | 4000 | −0.7444% | −0.7472% | 0.000056 |

Step by step:

1. **Returns add up only in logs.** The price ends where it started. The log
   returns add up to exactly **0**, which is right. The simple returns add up to
   **+0.018%**, which is wrong.
2. **Variance.** Taking the average as 0, the variance is the average squared
   log return: (0.000099 + 0.000155 + 0.000025 + 0.000025 + 0.000056) / 5 ≈
   **0.0000719**.
3. **Daily volatility.** $\sqrt{0.0000719} = 0.00848$ = **0.848%** a day.
4. **Yearly volatility.** 0.848% × √252 = 0.848% × 15.87 =
   **13.5%** a year.
5. **The $n-1$ version.** Dividing by 4 instead of 5 gives a daily volatility of
   0.948%. With five days the choice matters; with hundreds, it does not.

---

## 1.10 Where this appears in the project

- Log returns on intraday grids: `src/realised_vol/grid.py` and
  `src/realised_vol/estimators.py` (stage 2).
- Annualisation: `src/realised_vol/voltarget.py` (stage 5).
- The stylised facts are checked on the development data once the daily table
  exists (stage 2), with plots in `reports/`.

---

## 1.11 Summary in five lines

1. A return is the percentage change in price. Log returns are used because they
   add up over time.
2. Variance is the average squared move; volatility is its square root.
3. Variances add over independent days, so volatility grows with the square root
   of time: × √252 for a year.
4. Volatility comes in spells (clustering), so it can be forecast even though
   prices cannot.
5. Real markets also have fat tails, a leverage effect, mean reversion and long
   memory. The models in this project differ in how well they capture these.

---

## 1.12 Interview questions

Try each one out loud before opening the answer.

**Q1.** Why use log returns rather than simple returns?

<details><summary>Answer</summary>

Log returns add up over time: the total return over several periods is the sum
of the individual log returns. That lets me build a day's measure from many
5-minute returns. Simple returns compound instead, so they do not add (+10% then
−10% is a 1% loss, not 0%). For small moves the two are almost identical, so
little is lost by switching.

</details>

**Q2.** What is the difference between variance and volatility, and why do
forecasting models work with variance?

<details><summary>Answer</summary>

Variance is the average squared deviation of returns from their mean; volatility
is its square root, which puts it back in percent. Models work with variance
because variances of independent periods add up, so a 5-day forecast is the sum
of daily forecasts. Volatilities do not add.

</details>

**Q3.** A stock has a daily volatility of 2%. What is its yearly volatility, and
what are you assuming?

<details><summary>Answer</summary>

About 2% × √252 ≈ 31.7%. I am assuming the daily returns are
independent and equally volatile, so their variances add up. If returns trend,
the true figure is higher; if they reverse, lower. Since volatility changes over
time, 2% is only an average anyway.

</details>

**Q4.** Returns are almost impossible to predict. Why can volatility be
forecast?

<details><summary>Answer</summary>

Because of volatility clustering. The direction of tomorrow's move is close to a
coin toss, so returns have almost no autocorrelation. But the size of moves
persists: squared returns are strongly autocorrelated, so a wild day is likely
to be followed by another. Mean reversion helps too, because unusual volatility
tends to drift back to its normal level.

</details>

**Q5.** What is long memory, and why does it matter when choosing between GARCH
and HAR?

<details><summary>Answer</summary>

Long memory means the autocorrelation of squared returns fades very slowly and
is still positive months later (hyperbolic decay). GARCH(1,1) implies the link
fades by a fixed fraction each day (exponential decay), so it forgets too fast.
HAR combines daily, weekly and monthly averages of realised variance, which
together imitate the slow fade with only a few parameters. That is a main reason
HAR is expected to forecast better.

</details>
