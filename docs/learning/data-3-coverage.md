# Data note 3: missing data and the usable-day rule

Before measuring any volatility, I need to know how complete each day's data
are, and decide which days are good enough to use. This note explains why gaps
matter, what I measured, and the choice of rule. Same order as before: the idea,
an example, the details, then going deeper.

---

## D3.1 Why missing minutes matter

### The idea

Realised variance (note 2) adds up the squared returns over the day: for
example the 78 five-minute returns between 09:30 and 16:00. Each return needs a
price at both ends. If the data have a hole, some of those prices are missing.

What happens then depends on **how** the hole is handled.

### Example: a 15-minute hole

Five-minute prices (index points), with the 10:05 and 10:10 prices missing:

| Time | 10:00 | 10:05 | 10:10 | 10:15 |
|---|---|---|---|---|
| True price | 4000 | 4004 | 3998 | 4002 |
| In the data | 4000 | — | — | 4002 |

True five-minute moves: +4, −6, +4. Sum of squares: 16 + 36 + 16 = **68**.

- **Skip the returns that are missing.** Nothing is added for these 15
  minutes: **0**. Realised variance is **too low**. Skip many such holes and the
  day looks calmer than it was.
- **Bridge the hole with one return.** One move from 4000 to 4002: +2, squared
  **4**. Here it is too low, but it could equally be too high. If the price had
  gone 4000 → 4006 → 4010 → 4012, the true sum of squares is 36 + 16 + 4 = 56,
  and the bridged one is 12² = **144**.

### Going deeper: bridging is noisy, not biased

If price moves are independent from one period to the next, the variance of a
sum equals the sum of the variances (note 1, section 1.6). So **on average**,
one bridged return squared is about the same as the sum of the squared returns
it replaces. Bridging a hole inside the session therefore adds **noise** but not
a systematic **bias**. Skipping returns, or losing time at the start or end of
the session, does create a bias: the day's measure simply covers less time, so
it is too low.

That is why the measurements below look at **both** how much is missing and
**how long the longest hole is**: many tiny holes are mostly harmless; a few
long holes are not.

---

## D3.2 Two kinds of missing minutes

### The idea

A minute can be missing from a one-minute bar file for two very different
reasons:

1. **An outage**: the data feed stopped, so hours of prices are lost. The
   market moved, and I cannot see how.
2. **No new quote**: the feed was working, but no new price arrived in that
   minute, so no bar was written. The price simply had not changed. Carrying
   the last price forward is then **exactly right**.

The first kind shows up as **long** holes. The second shows up as **scattered
single minutes**. The share of minutes present, on its own, cannot tell them
apart; the length of the longest hole can.

### What my data show

For each trading day I measured (code: `src/realised_vol/coverage.py`):

- **coverage**: the share of the 390 cash-session minutes (210 on early-close
  days) that have a bar;
- **longest gap**: the longest run of missing minutes;
- **open and close staleness**: how many minutes old the last price is at 09:29
  and at the close, because the overnight return needs a price at both ends.

Typical day, by index (median over the days in each year):

| | `nsxusd` coverage | `nsxusd` longest gap | `spxusd` coverage | `spxusd` longest gap |
|---|---|---|---|---|
| 2012–2014 | 100% | 0 min | 92–95% | 2–3 min |
| 2017 | 100% | 0 min | 94% | 2 min |
| 2018–2022 | 100% | 0 min | 100% | 0–1 min |
| 2023 | 100%, but the worst tenth of days below 47% | 0, but 120+ min on the worst tenth | same | same |

- `nsxusd` is close to complete in every year except 2023.
- `spxusd` before 2018 misses about 5–10% of minutes, but in **scattered single
  minutes**, mostly gaps of 1–3 minutes. That is the "no new quote" kind: the
  S&P quote updated less often than the Nasdaq-100 one.
- 2023 has real outages in both: on about 44% of the days, hours are missing
  from February to July (fault F7).

---

## D3.3 Candidate rules

A **usable-day rule** says which days are complete enough to compute realised
variance and use in the models. Every rule below also requires a price within 5
minutes of 09:29 and of the close, so that the overnight return exists.

| Rule | Minimum coverage | Longest gap at most |
|---|---|---|
| R1 (from the brief) | 95% | 15 minutes |
| R2 | 80% | 10 minutes |
| **R3** | **80%** | **15 minutes** |
| R4 | 80% | 30 minutes |

Share of trading days that pass:

| | Development (2,297 days) | Validation (1,006) | Holdout (721) |
|---|---|---|---|
| `nsxusd`, R1 | 98.7% | 88.3% | 99.3% |
| `nsxusd`, R3 | 99.2% | 88.3% | 99.3% |
| `spxusd`, R1 | **63.8%** | 88.3% | 99.4% |
| `spxusd`, R3 | **93.8%** | 88.4% | 99.4% |

- For `nsxusd` the choice of rule makes almost no difference.
- For `spxusd`, R1's 95% coverage threshold throws away a third of the
  development days, mostly days whose only problem is scattered single
  minutes without a new quote. R2, R3 and R4 keep them but still reject real
  outages.
- Validation loses about 12% of days for **both** indices, entirely because of
  the 2023 outages. No rule can rescue those.

### My choice and why

**R3**: at least 80% of minutes, no gap longer than 15 minutes, and a fresh
price at both ends (decision D008). The gap limit is what protects against real
outages; a high coverage threshold would mostly punish minutes where the price
simply did not change. I fixed the rule before computing any realised variance,
so it could not be tuned to make the results look better.

---

## D3.4 The main index

The other stage 1 decision is which index is the **main series** for the model
comparison, with the other as a robustness check.

| | `nsxusd` (Nasdaq-100) | `spxusd` (S&P 500) |
|---|---|---|
| Completeness | near-complete all years except 2023 | scattered missing minutes before 2018 |
| Quote updates | frequent | less frequent before 2018 |
| Median spread (bid–ask) | 0.25–0.5 points to 2018, then 1.6–2.4 | 0.25 to 2018, then about 0.5 |
| Relevance | tech-heavy index | the benchmark most quoted for volatility (VIX is on the S&P 500) |

The wider `nsxusd` spread after 2020 means more "bounce" noise in bid prices,
which the tick-data check in stage 1.6 will measure. The S&P 500 is the more
standard index for interviews, but its early data are thinner.

---

## D3.5 Interview questions

**Q1.** Does a missing minute bias realised variance?

<details><summary>Answer</summary>

It depends on the handling. If the return across the gap is skipped, realised
variance is biased down because less time is covered. If the gap is bridged by
one longer return, then, with independent price moves, its squared value equals
on average the sum of the squared returns it replaces, so there is no bias, only
extra noise. Missing time at the start or end of the session is always a
downward bias.

</details>

**Q2.** Why is the share of missing minutes not enough to judge a day?

<details><summary>Answer</summary>

Because it mixes two causes: outages, which lose real information, and minutes
with no new quote, where the price did not change and carrying it forward is
exact. Scattered single missing minutes are mostly the second kind; long runs
are the first. The longest gap separates them.

</details>

**Q3.** Why must the usable-day rule be fixed before computing any realised
variance?

<details><summary>Answer</summary>

Otherwise the rule could be chosen, consciously or not, to make the volatility
series or the model results look better, for example by dropping awkward days.
Fixing it on data-quality grounds alone, before seeing any volatility numbers,
keeps the later comparison honest.

</details>
