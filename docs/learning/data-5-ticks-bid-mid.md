# Data note 5: what the tick data tell us (bid against mid)

The minute bars are a summary. The **tick data** are the raw material: every
single quote update. I have six sample months of ticks per index. This note
explains what they were used to check, and what they showed. Same order as
before: the idea, an example, the details, then going deeper.

---

## D5.1 Ticks, bids, asks and the mid

### The idea

A **tick** is one quote update: a timestamp (to the millisecond), a bid and an
ask. Many ticks can arrive in one minute, or none.

- The **bid** is what a buyer will pay; the **ask** is what a seller wants.
- The **spread** is ask minus bid.
- The **mid** is halfway between them: (bid + ask) / 2. It is the usual best
  guess of the "true" price, because it sits in the middle of where people are
  willing to trade.

### Example

| Time | Bid | Ask | Spread | Mid |
|---|---|---|---|---|
| 10:00:05.123 | 4000.00 | 4000.50 | 0.50 | 4000.25 |
| 10:00:40.456 | 4000.50 | 4001.00 | 0.50 | 4000.75 |

---

## D5.2 Check 1: how were the minute bars made?

### The idea

A one-minute bar could be built in several ways: from the bid, the ask or the
mid, and labelled by the minute it **starts** or the minute it **ends**. Two
earlier steps rely on the answer:

- the grids (data note 4) assume the label is the **start** of the minute, so a
  bar's close is known one minute after its label;
- the whole project assumes the prices are **bids**.

So I rebuilt minute bars from the ticks in all six ways and compared each with
the minute files: open, high, low and close must all match.

### Result

| Built from | Labelled by start | Labelled by end |
|---|---|---|
| **bid** | **100%** match in all 12 months | under 6% |
| ask | 0% | under 6% |
| mid | 0% | under 1% |

So the bars are built from **bid prices** and labelled by the **minute they
start**. Both assumptions are confirmed, and the earlier project's finding that
the bars are bid-only is confirmed with this project's own code.

---

## D5.3 Check 2: does quoting on the bid alone add noise?

### The idea

Using only the bid could, in principle, add fake movement. Suppose the "true"
price does not move, but the spread widens: the bid drops and the ask rises.
The bid series shows a fall that never happened. When the spread narrows again,
it shows a rise. Each of these fake moves adds a squared return to realised
variance, so the bid series would look **more volatile** than the mid.

### Example

| Time | Bid | Ask | Mid | Bid return | Mid return |
|---|---|---|---|---|---|
| 10:00 | 4000.00 | 4000.50 | 4000.25 | | |
| 10:05 | 3999.50 | 4001.00 | 4000.25 | −0.0125% | 0 |
| 10:10 | 4000.00 | 4000.50 | 4000.25 | +0.0125% | 0 |

The mid never moved, but the bid series has two moves, so its realised variance
is above zero.

**But:** if the spread stays the **same**, the bid and the mid move by exactly
the same amount, and quoting on the bid adds nothing. The question is how often
the spread changes.

### What I measured

On every usable day in the tick months, I built 1-, 5- and 10-minute grids from
the **bid** ticks and from the **mid** ticks, and computed the day's sum of
squared returns for each. Then I took the ratio bid / mid. A ratio of 1 means
the bid adds no noise.

| | Days | 5th percentile | Median | 95th percentile | Largest |
|---|---|---|---|---|---|
| `nsxusd`, 1 min | 125 | 0.997 | 1.001 | 1.012 | 1.039 |
| `nsxusd`, 5 min | 125 | 0.995 | 1.000 | 1.009 | 1.036 |
| `spxusd`, 1 min | 121 | 0.999 | 1.000 | 1.004 | 1.019 |
| `spxusd`, 5 min | 121 | 0.998 | 1.000 | 1.003 | 1.007 |

On 90% of days the bid and mid measures are within about **1%** of each other.
The spread of these CFD quotes is almost always fixed, so it rarely changes
and the bid moves in step with the mid.

This also settles the worry from decision D009: the `nsxusd` spread is **wider**
from 2020 (median 1.4 points in the cash session, against 0.25–0.3 before), but
a wide spread that does not change adds no noise to returns. The bid-to-mid
ratio is 1.000 in 2020, 2022 and 2023 too.

---

## D5.4 Going deeper: what this check does not cover

This check compares two ways of reading the **same quotes**. It does not
measure all **microstructure noise**: the gap between quoted prices and the
underlying value, caused by things like quotes that update late (stale quotes)
or prices that jump between levels and back. That kind of noise affects bid and
mid alike, so it cannot show up in a bid / mid ratio.

The tool for that is the **volatility signature plot** (stage 2): average
realised variance against the grid spacing, on development data. If noise
matters, realised variance rises as the spacing shrinks. The spacing for the
whole project is chosen from that plot, and frozen.

---

## D5.5 Summary in four lines

1. A tick is one quote update; the mid is halfway between bid and ask.
2. Rebuilding bars from ticks confirms the minute bars use **bid** prices and
   are labelled by the **start** of the minute.
3. Bid and mid realised variance agree within about 1% on 90% of days, because
   the spread rarely changes; quoting on the bid alone adds almost no noise.
4. Other microstructure noise is measured separately with the signature plot.

---

## D5.6 Interview questions

**Q1.** Why can using bid prices instead of mid prices inflate realised
variance, and when does it not?

<details><summary>Answer</summary>

If the spread widens or narrows, the bid moves even though the mid, the best
guess of value, does not. Those fake moves add squared returns. If the spread
is constant, bid and mid move by the same amount, so their returns are the same
and there is no extra variance.

</details>

**Q2.** How would you check how a vendor built its minute bars?

<details><summary>Answer</summary>

Rebuild bars from the vendor's tick data under each candidate convention
(bid, ask or mid; labelled by the start or the end of the minute) and compare
open, high, low and close with the vendor's bars. The convention that matches
exactly is the one used.

</details>

**Q3.** The Nasdaq-100 CFD spread widened a lot after 2020. Does that make its
realised variance noisier?

<details><summary>Answer</summary>

Not by itself. What matters for returns is whether the spread changes, not its
size. In this data the spread is nearly constant, so bid and mid realised
variance agree to within about 1%. A wider spread matters for trading costs,
which enter the volatility-targeting step, but not for measuring volatility.

</details>
