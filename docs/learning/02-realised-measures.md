# 2. Realised measures: measuring a day's volatility from intraday data

Note 1 defined variance as the average squared return. That needs many
returns. But volatility **changes from day to day**, so I want a separate
measure for **each day**. This note builds up how to get one from intraday
prices, and the refinements used in this project. Same order as before: the
idea, an example, the maths, then going deeper.

---

## 2.1 The problem: one daily return is a poor measure

### The idea

The simplest measure of one day's variance is that day's squared return,
$r_t^2$. It is right **on average**, but on any single day it is very noisy:

- a day can swing wildly and still close where it opened, so $r_t^2 = 0$;
- a quiet day can end with one lucky move and look volatile.

### Example

Six hourly returns in one day (in %): +0.4, −0.3, +0.5, −0.6, +0.2, −0.2.

- The day's return is their sum: **0%**. Squared: **0**. "No volatility."
- But the price clearly moved a lot during the day.

Adding up the **squared** hourly returns instead:
0.16 + 0.09 + 0.25 + 0.36 + 0.04 + 0.04 = **0.94** (in %²). That captures the
swings that cancelled out in the daily return.

### How noisy, in numbers (going deeper)

If a return is normally distributed with variance $\sigma^2$, its square has
variance $2\sigma^4$ (a standard property of the normal distribution). So the
**relative error** of $r_t^2$ as a measure of $\sigma^2$ is
$\sqrt{2\sigma^4}/\sigma^2 = \sqrt{2} \approx 1.41$, that is 141%. One squared return can easily be
off by more than the size of the thing it measures.

Split the day into $M$ equal returns, each with variance $\sigma^2/M$, and add
their squares. Each square has variance $2(\sigma^2/M)^2$, and the $M$ of them
add up (if independent), giving $2\sigma^4/M$. The relative error becomes
$\sqrt{2/M}$:

| Returns per day, $M$ | Relative error |
|---|---|
| 1 (daily return) | 141% |
| 78 (5-minute) | 16% |
| 390 (1-minute) | 7% |

More intraday returns, much more precise measure. That is the whole idea of
realised variance.

---

## 2.2 Realised variance (RV)

### The definition

For day $t$, with intraday log returns $r_{t,1}, r_{t,2}, \dots, r_{t,M}$ on a
grid of spacing $\Delta$ (data note 4):

$$\text{RV}_t = \sum_{i=1}^{M} r_{t,i}^2$$

In words: **add up the squared intraday returns.** On my 5-minute grid,
$M = 78$ on a normal day.

Note there is no average subtracted and no division by $M$. Each squared
return measures the variance of its own little piece of the day, and the pieces
add up to the whole day (variances add, note 1).

### Realised volatility

The square root, $\sqrt{\text{RV}_t}$, is the day's **realised volatility**. To put
it in yearly terms, multiply by $\sqrt{252}$ (note 1): a daily RV of 0.0001
(1% squared) is a realised volatility of 1% a day, about 16% a year.

---

## 2.3 What RV is measuring (going deeper)

### The idea

Imagine the price moving **continuously**, with a volatility that changes
smoothly through the day. The **integrated variance** (IV) is the total amount
of variance that built up over the day: the volatility squared, added up over
every instant. It is the "true" variance of the day that RV tries to estimate.

### The maths, in outline

Write the log price as a continuous process whose instantaneous variance at
time $s$ is $\sigma^2(s)$. Then

$$\text{IV}_t = \int_{t-1}^{t} \sigma^2(s)\ ds$$

where the integral $\int$ is just the continuous version of a sum: add up
$\sigma^2$ over every instant of the day.

As the grid gets finer ($\Delta \to 0$, so $M \to \infty$), RV converges to the
**quadratic variation** of the price: the integrated variance **plus** the
squares of any **jumps** (sudden moves, such as a reaction to news):

$$\text{RV}_t \quad\to\quad \text{IV}_t + \sum_{\text{jumps in day } t} J^2$$

So RV measures **all** the day's variation, smooth and sudden together.

---

## 2.4 Separating jumps: bipower variation

### The idea

Sometimes it helps to know **how much** of a day's RV came from smooth
movement and how much from a jump. A jump is a single large return; smooth
movement is many small ones.

**Bipower variation** (BV) multiplies **neighbouring** absolute returns,
instead of squaring each return. A single jump $|J|$ then only appears
multiplied by a **small** neighbouring return, so its effect shrinks, whereas
smooth movement, where neighbours are similar in size, is still counted.

### The definition

$$\text{BV}_t = \mu_1^{-2} \sum_{i=2}^{M} |r_{t,i}| \cdot |r_{t,i-1}| \qquad \text{with } \mu_1 = \sqrt{2/\pi} \approx 0.798$$

**Why the $\mu_1^{-2}$?** For a standard normal variable $Z$, the average of
$|Z|$ is $\mu_1 = \sqrt{2/\pi}$. So the average of $|r_i||r_{i-1}|$ for two
independent returns of variance $v$ is $\mu_1^2 v$, not $v$. Dividing by
$\mu_1^2$ (multiplying by $\mu_1^{-2} = \pi/2 \approx 1.571$) corrects this, so
that without jumps BV estimates the same thing as RV.

### Jump and continuous parts

$$J_t = \max(\text{RV}_t - \text{BV}_t,\ 0) \qquad C_t = \text{RV}_t - J_t$$

$J_t$ is the jump part (never negative, hence the $\max$), $C_t$ the continuous
part. Model M8 (HAR-CJ) uses $C$ and $J$ separately (Barndorff-Nielsen and
Shephard 2004; Andersen, Bollerslev and Diebold 2007).

### Example

Six returns (%), with one jump: +0.1, −0.1, +0.1, **+2.0**, −0.1, +0.1.

- $\text{RV} = 5 \times 0.01 + 4.00 = 4.05$. The smooth part alone is 0.05.
- Neighbouring products: 0.01, 0.01, **0.20**, **0.20**, 0.01; sum 0.43.
- $\text{BV} = 1.571 \times 0.43 = 0.675$.
- $J = 4.05 - 0.675 = 3.375$; $C = 0.675$.

BV has removed most of the jump (4.05 down to 0.675), but **not all of it**: the
jump still leaks in through its two neighbours (the two products of 0.20). With
more, smaller returns the leak shrinks, and it disappears as $\Delta \to 0$. In
practice, small "jumps" from $\text{RV} - \text{BV}$ are often just noise, which is
why jump **tests** exist that only count $J$ when it is statistically
significant. In this project M8 uses the simple split without a test
(pre-registration, section 10), a known weakness.

---

## 2.5 Good and bad volatility: realised semivariances

### The idea

Split RV into the part from **falling** returns and the part from **rising**
returns:

$$\text{RS}^-_t = \sum_{i} r_{t,i}^2 \mathbf{1}\lbrace r_{t,i} \lt  0 \rbrace \qquad \text{RS}^+_t = \sum_{i} r_{t,i}^2 \mathbf{1}\lbrace r_{t,i} \gt  0 \rbrace$$

The symbol $\mathbf{1}\lbrace \cdot \rbrace$ is an **indicator**: 1 when the condition in the
braces is true, 0 otherwise. So $\text{RS}^-$ adds up the squares of only the
negative returns. Together, $\text{RS}^- + \text{RS}^+ = \text{RV}$ (a return of exactly zero
adds nothing to either).

### Example

From the six returns in 2.1 (+0.4, −0.3, +0.5, −0.6, +0.2, −0.2):

- $\text{RS}^+ = 0.16 + 0.25 + 0.04 = 0.45$
- $\text{RS}^- = 0.09 + 0.36 + 0.04 = 0.49$
- Sum: 0.94 = RV ✓

### Why it matters

The **leverage effect** (note 1, fact 3) says falls raise future volatility more
than rises. Patton and Sheppard (2015) found that "bad" volatility,
$\text{RS}^-$, predicts future volatility much better than "good" volatility,
$\text{RS}^+$. Model M9 (SHAR) uses them as separate inputs.

---

## 2.6 Microstructure noise and the signature plot

### The idea

The prices I observe are not exactly the "true" price. Quotes update late, jump
between price levels and back, and move in fixed steps (ticks). Call the
difference between the observed and true price **microstructure noise**.

Noise is tiny compared with a day's move, but it is added to **every** price. A
return is the difference of two prices, so each return carries **two** noise
terms. RV adds up $M$ squared returns, so the noise adds up $M$ times. The finer
the grid, the more the noise piles up, and RV becomes **too high**.

### The maths

Observed log price = true log price + noise: $p_i^{\text{obs}} = p_i + u_i$, with
the noise $u_i$ independent, average zero and variance $\sigma_u^2$. Then each
observed return is $r_i + u_i - u_{i-1}$, and on average

$$\mathbb{E}\big[(r_i^{\text{obs}})^2\big] = \mathbb{E}[r_i^2] + 2\sigma_u^2$$

Adding up $M$ of them:

$$\mathbb{E}[\text{RV}^{\text{obs}}] \approx \text{IV} + 2M\sigma_u^2$$

The bias $2M\sigma_u^2$ **grows with $M$**, so it is worst on the finest grids.

### Example

Take a day with true variance $\text{IV} = 0.0001$ (1% a day) and noise of
$\sigma_u = 0.0001$ (0.01% of the price, about 1 index point at 10,000):

| Grid | $M$ | Noise bias $2M\sigma_u^2$ | As a share of IV |
|---|---|---|---|
| 1-minute | 390 | 0.0000078 | **+7.8%** |
| 5-minute | 78 | 0.0000016 | +1.6% |
| 10-minute | 39 | 0.0000008 | +0.8% |

So the 1-minute grid gives the most precise estimate in theory (section 2.1)
but the biggest noise bias. That is a **trade-off**: fine grids, precise but
biased; coarse grids, unbiased but noisier.

### The volatility signature plot

The tool for choosing $\Delta$. Plot the **average RV** over many days against the
grid spacing $\Delta$, from 1 to 30 minutes. If noise matters, the line **rises**
as $\Delta$ gets small. Where it **flattens**, noise no longer matters. The rule
fixed in advance: choose the **smallest** $\Delta$ at which the plot is flat,
using **development data only**, and freeze it before any model comparison. In
the literature this is very often 5 minutes, and Liu, Patton and Sheppard
(2015) found that 5-minute RV is hard to beat across many assets.

Data note 5 showed that quoting on the **bid** adds almost no noise compared with
the mid. The signature plot catches the other kinds of noise.

---

## 2.7 Subsampling: using all the data on a coarse grid

### The idea

A 5-minute grid starting at 09:30 uses only one price in five from the minute
data. But I could equally start the grid at 09:31, 09:32, 09:33 or 09:34. Each
**offset** grid gives a slightly different RV. **Averaging** the RVs from all
five offset grids uses every minute's price while keeping the 5-minute spacing,
so it keeps the low noise bias but cuts the estimation error.

$$\text{RV}^{\text{sub}}_t = \frac{1}{K}\sum_{k=0}^{K-1} \text{RV}^{(k)}_t$$

where $\text{RV}^{(k)}_t$ is RV on the grid shifted by $k$ minutes and $K = 5$.

### Going deeper

The shifted grids do not line up exactly with the 09:30 open and the close: a
grid starting at 09:32 has a first return from 09:32 and a last one ending
before 16:00. The rule used here (`aggregate_returns` in the code): always cover
the whole session, so a shifted grid has a **shorter first block** from 09:30
to the first cut, and a **shorter last block** up to the close. Every offset
grid then adds up to the same day's return, and none of the day is left out.

Example with six one-minute returns 1, 2, 3, 4, 5, 6 (in units of 0.1%), using
3-minute blocks instead of 5 to keep it short:

| Offset | Blocks | Returns | RV (units squared) |
|---|---|---|---|
| 0 | [1, 2, 3], [4, 5, 6] | 6, 15 | 261 |
| 1 | [1], [2, 3, 4], [5, 6] | 1, 9, 11 | 203 |
| 2 | [1, 2], [3, 4, 5], [6] | 3, 12, 6 | 189 |

Subsampled RV = (261 + 203 + 189) / 3, about 217.7. The three grids disagree a
lot; averaging them gives a steadier number.

---

## 2.8 Measures not used here (going deeper)

More advanced estimators remove microstructure noise directly, instead of
avoiding it with a coarse grid:

- **Realised kernels** (Barndorff-Nielsen, Hansen, Lunde and Shephard 2008) add
  weighted products of returns at different lags, which cancel the noise.
- **Two-scale RV** (Zhang, Mykland and Aït-Sahalia 2005) combines a fine and a
  coarse grid to remove the noise bias.

They are not used because: the data are one-minute bid bars, not trades, so
the noise is small at 5 minutes (data note 5); 5-minute RV is the standard
benchmark that is hard to beat; and simpler estimators are easier to check and
explain. They are worth knowing for interviews.

---

## 2.9 The forecast target: total daily variance

My RV covers only the **cash session** (09:30 to 16:00). The day's full risk,
from one 16:00 close to the next, also includes the overnight move (data note
2). The forecast target is therefore

$$\text{TV}_t = \text{RV}^{\text{cash}}_t + r_{\text{overnight},t}^2$$

the total variance: cash-session realised variance plus the squared overnight
return. The overnight move is one return, so it is noisy (section 2.1), but it
is a large part of daily risk and leaving it out would understate it.

An alternative, which can be logged as a variant, is to **scale up** cash RV to
cover the whole day (Hansen and Lunde 2005), by the ratio of average
close-to-close variance to average cash RV.

Only days with `target_ok` (decision D011) count as targets.

---

## 2.10 Where this goes in the code

`src/realised_vol/estimators.py` (stage 2; section 2.13 walks through it): RV, BV with the jump split,
the semivariances and subsampled RV. Input: the lists of cash-session returns
in the daily tables (`r_cash_1min`, `r_cash_5min`, `r_cash_10min`, stage 1.7).

---

## 2.11 Summary in six lines

1. One squared daily return measures a day's variance with about 141% error;
   78 five-minute returns cut that to about 16%.
2. Realised variance adds up the squared intraday returns; it converges to the
   integrated variance plus squared jumps.
3. Bipower variation multiplies neighbouring absolute returns, so it mostly
   ignores jumps; RV − BV estimates the jump part.
4. Semivariances split RV into falling and rising returns; "bad" variance
   predicts better.
5. Microstructure noise adds $2M\sigma_u^2$ to RV, so fine grids are biased up;
   the signature plot picks the smallest unbiased spacing.
6. The target is total variance: cash RV plus the squared overnight return.

---

## 2.12 Interview questions

**Q1.** Why use realised variance instead of the squared daily return as a
measure of daily variance?

<details><summary>Answer</summary>

The squared daily return is unbiased but extremely noisy: with normal returns
its relative error is about 141%, and a day with big intraday swings can close
flat. Realised variance sums $M$ squared intraday returns, which cuts the
relative error to about $\sqrt{2/M}$, around 16% with 78 five-minute returns.

</details>

**Q2.** What does realised variance converge to as the sampling interval
shrinks, and what spoils this in practice?

<details><summary>Answer</summary>

To the quadratic variation of the log price: integrated variance plus the sum of
squared jumps. In practice microstructure noise spoils it: each observed price
has noise, which adds about $2\sigma_u^2$ per return, so the bias $2M\sigma_u^2$ grows
as the interval shrinks and RV is overstated on very fine grids.

</details>

**Q3.** How does bipower variation separate jumps from continuous movement?

<details><summary>Answer</summary>

It sums products of neighbouring absolute returns, scaled by $\pi/2$. A jump
appears only multiplied by a small neighbouring return, so its contribution
shrinks to zero as the grid gets finer, while continuous variation is still
measured. RV minus BV, floored at zero, estimates the jump part. With a finite
grid some of the jump leaks through the neighbours, so jump tests are used to
decide whether a jump is significant.

</details>

**Q4.** What is a volatility signature plot and how do you use it?

<details><summary>Answer</summary>

A plot of average realised variance against the sampling interval. Noise makes
RV rise at short intervals, so the plot curves up on the left. You pick the
smallest interval at which the plot has flattened, which balances precision
(more returns) against noise bias. It should be chosen on in-sample data and
fixed before any forecast comparison.

</details>

**Q5.** What are realised semivariances, and why are they useful for
forecasting?

<details><summary>Answer</summary>

They split realised variance into the sum of squared negative returns
($\text{RS}^-$) and of squared positive returns ($\text{RS}^+$). Because of the leverage
effect, negative-return variance predicts future volatility more strongly than
positive-return variance, so a HAR model with the two parts separate (SHAR) can
forecast better.

</details>

---

## 2.13 How `estimators.py` works

Each function takes one day's returns as a NumPy array.

- **`realised_variance`**: `np.sum(r**2)`. An empty day gives NaN, because
  "no data" is not the same as "no volatility" (which would be 0).
- **`bipower_variation`**: `a = np.abs(r)`, then `a[1:] * a[:-1]`. That lines
  up every return with the one before it: for returns $r_1, r_2, r_3$, `a[1:]`
  is $|r_2|, |r_3|$ and `a[:-1]` is $|r_1|, |r_2|$, so the products are
  $|r_2||r_1|$ and $|r_3||r_2|$. The sum is multiplied by `MU1**-2`, which is
  $\pi/2$.
- **`jump_split`**: $J = \max(\text{RV} - \text{BV}, 0)$ and $C = \text{RV} - J$.
  When BV is above RV (it happens by chance on calm days), $J = 0$ and
  $C = \text{RV}$.
- **`semivariances`**: `r < 0` and `r > 0` are true/false masks; `squares[r < 0]`
  keeps only the squares of the falling returns. Zero returns are in neither
  mask, so the two parts add up to RV exactly.
- **`aggregate_returns`**: builds the list of block **starts** (0, then the
  offset, then every `delta` minutes after it) and calls `np.add.reduceat`,
  which adds up the returns from each start to the next, and from the last
  start to the end. For one-minute returns 1–6, `delta = 3`, `offset = 1`: the
  starts are 0, 1, 4, so the blocks are [1], [2, 3, 4], [5, 6].
- **`subsampled_rv`**: RV of the aggregated returns for each offset
  0, 1, …, `delta − 1`, then the average.

---

## 2.14 What my data show: the signature plot

Development data (2010–2019), normal-session days with a valid target: 2,252
days for `nsxusd`, 2,134 for `spxusd`. Figure: `reports/figures/signature_plot.png`.

Average realised variance at each interval, as the **excess over the flat part**
of the plot (the average of the 10- to 30-minute values), in % of variance:

| Interval (minutes) | 1 | 2 | 3 | 5 | 6 | 10 | 15 | 30 |
|---|---|---|---|---|---|---|---|---|
| `nsxusd`, subsampled | +2.9 | +1.4 | +1.0 | **+0.3** | +0.3 | 0.0 | −0.3 | +0.3 |
| `nsxusd`, one grid | +2.7 | +1.4 | +1.5 | +0.4 | +1.4 | 0.0 | +0.4 | −0.5 |
| `spxusd`, subsampled | +7.0 | +5.0 | +4.0 | **+2.5** | +2.0 | +0.7 | −0.1 | −0.3 |
| `spxusd`, one grid | +6.8 | +5.0 | +4.5 | +2.2 | +3.5 | +0.3 | −0.1 | −1.4 |

What it shows:

- **Noise is there, but small.** At 1 minute, `nsxusd` realised variance is
  about 3% too high; in volatility terms (the square root) that is about 1.3%,
  13.28% against 13.11% a year.
- **`nsxusd` is flat from 5 minutes.** From 5 minutes on, the subsampled values
  stay within ±0.3% of the plateau, the same size as the wobble between the
  coarser intervals. The same holds in both halves of the period (2010–14:
  −0.1%; 2015–19: +0.6%).
- **`spxusd` is noisier** and flattens only around 10 minutes (+2.5% at 5
  minutes). Its quotes updated less often before 2018 (data note 3), and its
  excess is larger in 2010–14 (+3.3%) than in 2015–19 (+1.7%).
- **Subsampling helps.** The one-grid line wobbles by up to ±1.5% between
  neighbouring intervals (for example 5 against 6 minutes); the subsampled line
  is smooth. Same bias, less noise, as section 2.7 predicted.

### The choice (decision D013) and the measures table

**Decided: Δ = 5 minutes, subsampled.** The cash-session measure everywhere is
subsampled 5-minute RV; bipower variation, the jump split and the semivariances
use the single 5-minute grid from 09:30. Frozen from here.

The measures table (`src/realised_vol/measures.py`, development and validation
only) has every measure for every day. Two facts from the development data that
matter for the models (stage 3):

- **Overnight moves are a large part of daily risk:** the squared overnight
  return is 36% (`nsxusd`) and 39% (`spxusd`) of total variance. A target
  without it would badly understate close-to-close risk.
- **RV − BV is above zero on about 3 days in 4** (74% and 77%). Real jumps are
  far rarer than that, so most of these "jumps" are chance differences between
  two noisy estimates (section 2.4). A jump **test** would fix this; the
  pre-registration kept the simple split for M8, so its jump input is noisy.
