# Data note 4: sampling grids and previous-tick prices

Realised variance adds up squared returns measured at **regular times** through
the day, for example every 5 minutes. The data do not arrive that neatly: bars
are sometimes missing, and each bar covers a whole minute. This note explains
how I turn the minute bars into a clean, regular series of prices, called a
**sampling grid**, without ever using a price from the future. Same order as
before: the idea, an example, the details, then going deeper.

---

## D4.1 What a grid is

### The idea

A **grid** is a list of evenly spaced times. For a 5-minute grid on a normal
day:

09:30, 09:35, 09:40, …, 15:55, 16:00

That is 79 times, so **78 five-minute returns**. For each grid time I need one
price. The return between two neighbouring grid times is then the log return
from note 1, and realised variance is the sum of their squares.

| Grid spacing (written Δ, "delta") | Grid times on a normal day | Returns |
|---|---|---|
| 1 minute | 391 | 390 |
| 5 minutes | 79 | 78 |
| 10 minutes | 40 | 39 |

On an early-close day (09:30 to 13:00), the 5-minute grid has 43 times and 42
returns.

### Why evenly spaced

Each return then covers the same length of time, so each contributes on the
same footing. It also makes days comparable: every normal day has exactly 78
five-minute returns, however many bars the data happen to have.

---

## D4.2 When is a price known? (bar timestamps)

### The idea

A one-minute bar labelled **09:30** summarises trading from 09:30:00 to
09:30:59. Its **close** is the last price in that minute, so it is only known at
the **end** of the minute, just before 09:31.

So "the price at 09:30" is the close of the bar labelled **09:29**, not the bar
labelled 09:30. Using the 09:30 bar's close would mean using a price from up to
a minute in the future.

To avoid mistakes, my code gives each bar an **end time** = label + 1 minute.
Then the rule is simple: **the price at time T is the close of the latest bar
whose end time is at or before T.**

### Example

| Bar label | Bar end time | Close |
|---|---|---|
| 09:28 | 09:29 | 4000.0 |
| 09:29 | 09:30 | 4001.5 |
| 09:30 | 09:31 | 4003.0 |

The price at 09:30 is **4001.5** (the bar that ended at 09:30). The 4003.0 close
was only known at 09:31.

### Going deeper

HistData labels each bar by the minute it starts. I am treating that as an
assumption until stage 1.6, where I rebuild minute bars from the tick data and
check which labelling matches.

---

## D4.3 Previous-tick sampling

### The idea

When the bar that should give the price at a grid time is missing, I use the
**last price available at or before that time**: the latest bar end time that
is not after the grid time. This is called **previous-tick sampling** (each
price update is a "tick"). It has one essential property: **it never uses a
future price.** It is exactly the price a trader watching the screen at that
moment would have seen.

### Example

Bars (by end time) on part of a morning, with the 09:40 bar missing:

| Bar end | 09:34 | 09:35 | 09:36 | 09:37 | 09:38 | 09:39 | 09:40 | 09:41 |
|---|---|---|---|---|---|---|---|---|
| Close | 4002 | 4004 | 4003 | 4005 | 4006 | 4006 | — | 4009 |

5-minute grid prices:

- 09:35: the 09:35 bar exists → **4004**, fresh (0 minutes old);
- 09:40: no bar ends at 09:40; the latest one before it ended at 09:39 →
  **4006**, **1 minute old**: this point is **carried forward**.

### Why not draw a straight line instead (interpolation)?

An alternative is **linear interpolation**: estimate the missing price by
drawing a straight line between the prices either side. Here: halfway between
4006 (09:39) and 4009 (09:41) is 4007.5.

Two problems:

1. **It uses the future.** The 09:41 price was not known at 09:40. Any value
   built from it is look-ahead.
2. **It makes prices too smooth.** A straight line has no wiggles, so returns
   computed across interpolated points are smaller than real ones, and realised
   variance comes out **too low**. Previous-tick keeps the full move: it simply
   puts it in the next return (the "bridging" in data note 3), which on average
   leaves realised variance unbiased.

So the project uses previous-tick only, and never interpolates (decision D004).

---

## D4.4 Recording how much was carried forward

### The idea

Every carried-forward price is a small approximation. I record, for every grid
point, **how old its price is** in minutes (its **staleness**): 0 when the bar
ending exactly then exists, 1 or more when the price was carried forward.

Then for each day I can report how many grid points were carried forward and
the oldest one. A usable day (rule R3, decision D008) never has a gap over 15
minutes, so no grid price on a usable day is more than 15 minutes old.

---

## D4.5 The end points: open, close and overnight

### The idea

The first grid time each day is **09:30** and the last is the **close** (16:00,
or 13:00 on early-close days). These two prices also define the **overnight
return** (data note 2):

$$r_{\text{overnight}, t} = \ln P_{t}(09{:}30) - \ln P_{t-1}(\text{close})$$

the log price at today's 09:30 minus the log price at the previous trading
day's close.

The **close-to-close return** is the overnight return plus all the cash-session
returns, because log returns add up (note 1):

$$r_{\text{close-to-close}, t} = r_{\text{overnight}, t} + \sum_{i} r_{t,i}$$

This is a useful check on any grid: the two ways of computing the day's return
must agree exactly.

---

## D4.6 Going deeper: why several grid spacings?

Finer grids (1 minute) use more data, so in theory they measure the day's
variance more precisely. But very short returns are dominated by
**microstructure noise**: tiny jumps between bid prices that are not real
changes in value (covered properly in note 2, on realised measures). Noise inflates realised variance on fine grids.
Coarser grids (10 minutes) avoid the noise but throw information away.

Stage 2 picks the spacing with a **volatility signature plot** on development
data: average realised variance plotted against Δ, choosing the smallest Δ at
which the plot flattens. Building the 1-, 5- and 10-minute grids now makes that
possible.

---

## D4.7 How `grid.py` works

The code is in `src/realised_vol/grid.py`; the cleaned bars come from
`src/realised_vol/bars.py`.

**1. `grid_times`: the grid for one day.** It checks that the spacing divides
the session exactly (390 minutes, or 210 on an early close), then lists the
times from 09:30 in steps of Δ. Five-minute steps on a normal day: 78 steps, so
79 times, the last at 16:00. A 7-minute spacing is refused, because 390 / 7 is
not a whole number and the last grid time would miss the close.

**2. `previous_tick`: the core lookup.** Given the sorted bar end times, their
closes, and the grid times, it finds every grid price at once with
`np.searchsorted(end_times, at, side="right") - 1`.

`searchsorted` answers: "where would this grid time slot into the sorted list
of end times?" With `side="right"`, a bar ending **exactly** at T slots in
**before** T, so after subtracting one it is the bar chosen. In the D4.3
example, for the grid time 09:40:

| End times | 09:34 | 09:35 | 09:36 | 09:37 | 09:38 | 09:39 | 09:41 |
|---|---|---|---|---|---|---|---|
| Position | 0 | 1 | 2 | 3 | 4 | 5 | 6 |

09:40 slots in at position 6 (before 09:41); minus one gives position 5, the
bar ending 09:39, so the price is 4006 and it is 1 minute old. A grid time
before the first bar gives position −1: no price (NaN).

**3. `build_grid`: every day at once.**

- It refuses repeated bar labels; the loader must resolve duplicates first.
- It turns each label into an end time (label + 1 minute) and sorts them.
- It lists every day's grid times in one long column (early-close days get
  their shorter grid) and calls `previous_tick` once for the whole column.
  One call for 1.5 million grid points takes a fraction of a second.
- Times are converted to the same unit first: pandas 3 stores times in
  microseconds by default, NumPy arrays here are in nanoseconds, and comparing
  the two without converting would give wrong answers.

**4. `carried_forward`: the bookkeeping.** For each day it counts the grid
points with staleness above zero and the oldest one.

**The bar loader (`bars.py`)** applies the cleaning rules once, for every stage:
it converts the clock, keeps exact duplicates once (fault F1), and drops every
version of a minute that appears with different prices (fault F3, holdout
only), so that minute counts as missing.

### What the grids show

Built for both indices at 1, 5 and 10 minutes, for every trading day from
15 November 2010 to 13 November 2026. On **usable** days:

| | Development | Validation | Holdout |
|---|---|---|---|
| `nsxusd`, 5-min points carried forward | 0.15% | 0.02% | 0.20% |
| `spxusd`, 5-min points carried forward | 4.2% | 0.12% | 0.06% |
| Oldest carried price (either index) | 15 min | 10 min | 15 min |

So `nsxusd` almost never needs a carried price. `spxusd` needs one at about 1 in
24 five-minute points before 2018, which matches its scattered missing minutes
(data note 3). No usable-day price is more than 15 minutes old, as rule R3
guarantees.

---

## D4.8 Summary in five lines

1. A grid is a list of evenly spaced times (every 1, 5 or 10 minutes from 09:30
   to the close), with one price per time.
2. A bar's close is known only at the end of its minute; the price at T comes
   from the latest bar ending at or before T.
3. Missing bars are filled by previous-tick sampling: the last known price. It
   never uses the future.
4. Interpolation is ruled out: it uses future prices and makes realised variance
   too low.
5. Each grid price's staleness is recorded, and the overnight return plus the
   cash returns must equal the close-to-close return.

---

## D4.9 Interview questions

**Q1.** What is previous-tick sampling, and why is it preferred to linear
interpolation for realised variance?

<details><summary>Answer</summary>

At each grid time, use the last price observed at or before that time.
Interpolation draws a line between the prices on either side of the grid time,
which uses a future price (look-ahead) and smooths the path, biasing realised
variance down. Previous-tick uses only past information and keeps the full price
move, which just lands in the next return.

</details>

**Q2.** A one-minute bar is labelled 10:15. At what time is its close known, and
what is the price "at 10:15"?

<details><summary>Answer</summary>

If bars are labelled by their start, the 10:15 bar covers 10:15:00–10:15:59, so
its close is known only at about 10:16. The price at 10:15 is the close of the
bar labelled 10:14. Using the 10:15 bar's close would be look-ahead of up to a
minute.

</details>

**Q3.** How many 5-minute returns does a normal trading day have, and why does
that matter?

<details><summary>Answer</summary>

78: the 6½ hours from 09:30 to 16:00 are 390 minutes, divided into 5-minute
steps. A fixed number of equally spaced returns makes every day's realised
variance comparable, whatever the number of raw bars.

</details>

**Q4.** How can you check that a day's grid and overnight return are built
consistently?

<details><summary>Answer</summary>

Log returns add up, so the overnight return plus the sum of the cash-session
grid returns must equal the close-to-close log return computed directly from the
two closes. Any difference points to a bug, such as a missing grid point or a
wrong close.

</details>
