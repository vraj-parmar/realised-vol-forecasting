# Data note 2: trading days, holidays and early closes

Once every bar has the right New York time (data note 1), I need to decide
which bars belong to which **day**. This note explains what a trading day is
in this project, how the US market calendar works, and how I checked my
calendar against the data. Same order as before: the idea, an example, the
details, then going deeper.

---

## D2.1 What is a "trading day"?

### The idea

The S&P 500 and Nasdaq-100 are made of US shares. Those shares trade on US
exchanges such as the NYSE (New York Stock Exchange) from **09:30 to 16:00 New
York time**, Monday to Friday. That window is the **cash session**.

The CFD I use trades almost around the clock, but most trading, and most news,
happens in the cash session. So the project defines each **trading day** as two
parts:

1. **the overnight period**: from the previous trading day's 16:00 close to
   09:30 this morning;
2. **the cash session**: 09:30 to 16:00 today.

Together they cover exactly the time from one 16:00 close to the next.

### Example

For Wednesday 13 March 2019:

- overnight period: Tuesday 12 March 16:00 → Wednesday 09:30 (17½ hours);
- cash session: Wednesday 09:30 → 16:00 (6½ hours = 390 one-minute bars).

### Why split the day this way

- The **cash session** has plenty of bars, so I can measure its volatility
  precisely from 5-minute returns (realised variance, note 2).
- The **overnight period** is quieter and the CFD data there are less reliable,
  so I treat it as **one single return**: the price at 09:30 against the price
  at the previous 16:00.

The forecast target is then the day's total variance:

$$\text{TV}_t = \text{RV}^{\text{cash}}_t + r_{\text{overnight},t}^2$$

the cash-session realised variance plus the squared overnight return. That
covers all the risk from one close to the next.

---

## D2.2 Weekends and holidays

### The idea

The exchanges close at weekends and on about nine or ten **public holidays** a
year. Those days are simply **not trading days**. The next trading day's
overnight period stretches back to the last close, so the gap is not lost: any
price move over the weekend or holiday shows up in the next overnight return.

### Example

Thanksgiving is a Thursday and the market is shut. For Friday, the overnight
period runs from **Wednesday 16:00** to Friday 09:30: 41½ hours.

A Monday's overnight period runs from Friday 16:00: 65½ hours (64½ if the US
clocks went forward that weekend, because one hour is skipped).

### The US holiday rules (NYSE)

| Holiday | Rule |
|---|---|
| New Year's Day | 1 January |
| Martin Luther King Jr. Day | 3rd Monday of January |
| Washington's Birthday | 3rd Monday of February |
| Good Friday | the Friday before Easter Sunday |
| Memorial Day | last Monday of May |
| Juneteenth | 19 June, from 2022 only |
| Independence Day | 4 July |
| Labor Day | 1st Monday of September |
| Thanksgiving Day | 4th Thursday of November |
| Christmas Day | 25 December |

**Weekend rule.** A holiday that falls on a Saturday is taken on the Friday
before; one on a Sunday, on the Monday after. One exception: when 1 January is a
Saturday, the market does **not** close on Friday 31 December, so as not to
disrupt the end of the financial year.

**One-off closures** in my period:

- 29–30 October 2012: Hurricane Sandy;
- 5 December 2018: day of mourning for President George H. W. Bush;
- 9 January 2025: day of mourning for President Jimmy Carter.

### Going deeper: Easter

Good Friday moves every year because Easter does. Easter Sunday is the first
Sunday after the first full moon on or after 21 March (using a fixed table of
"church" moons, not the real Moon). There is a well-known arithmetic recipe for
it, the "anonymous Gregorian algorithm", which is what `easter_sunday` in the
code uses. For example it gives 21 April 2019, so Good Friday was 19 April 2019.

---

## D2.3 Early closes

### The idea

On a few days a year the exchanges close at **13:00 instead of 16:00**:

| Day | When |
|---|---|
| Day before Independence Day | 3 July, if 4 July falls Tuesday to Friday |
| Day after Thanksgiving | always (a Friday) |
| Christmas Eve | 24 December, if it falls Monday to Thursday |

So two or three days a year have a cash session of only **210 minutes** instead
of 390.

### Why they matter for volatility

Realised variance adds up squared returns over the session. A session that is
about half as long will usually have **lower** realised variance, simply because
there is less time for the price to move, not because the market was calmer.
How to treat these days needs a deliberate decision. See D2.5.

---

## D2.4 How I checked the calendar against the data

### The idea

A calendar built from rules can contain mistakes (a wrong rule, a forgotten
one-off closure). The data can catch them, because the futures market behind
the CFD behaves differently on those days:

- on a **normal day** it trades through the cash session and pauses at 17:00;
- on an **early-close day** it stops at about **13:15**;
- on a **holiday** it either does not trade at all, or trades for a short
  morning and stops, usually around 13:00 (around 11:30 in the early years).

So for every weekday I measured two things from the data: how many bars there
are in 09:30–16:00, and when the first long pause after 10:00 begins.

### What the check found

| Calendar says | Data agree? |
|---|---|
| Holiday (about 150 days per index) | **all** show no cash session or an early stop |
| Early close (34 days per index) | **all** stop early, almost all at 13:14–13:16 |
| Normal day (about 3,990 per index) | 97% look normal |

- **No calendar holiday or early close looks like a normal day** in the data, so
  the rules are right, including the three one-off closures.
- The **13:15 stop on early-close days** is exactly the futures market's
  published early close. That is also one more confirmation of the clock rule
  from data note 1.
- **No extra closures** turn up: the ordinary days that look odd are explained
  by **missing data**, not by closures the calendar forgot:
  - 21–24 February 2017 and 30 November 2020: no cash bars at all (known data
    faults);
  - February to July 2023: about 107 days per index with hours missing in the
    middle of the session (another known fault);
  - a handful of other days (2010-12-31, 2015-08-21, a few in 2024 and 2026)
    with shorter gaps.

These missing-data days are the subject of the next stage: **coverage**.

---

## D2.5 Decision needed: early-close days

The options:

| Option | What happens | Downside |
|---|---|---|
| **A. Keep, and flag** | Treat them as normal trading days with a 210-minute session. Coverage is judged against 210 minutes. A flag column marks them. | Their cash realised variance is lower for a mechanical reason. About 2–3 days a year. |
| B. Mark as not usable | Leave them out of model fitting and evaluation. | Leaves holes in the daily series, which the HAR averages (5-day, 22-day) then have to work around. |
| C. Scale up | Multiply their realised variance by 390/210. | Assumes the afternoon would have been as volatile as the morning, which is invented data. |

**Decision: A** (decision D007). The day's total variance still covers the full
close-to-close risk: the afternoon that did not trade falls into the **next**
day's overnight return, so nothing is lost or double-counted. The flag allows a
robustness check later (for example, results with and without these days).

---

## D2.6 Summary in five lines

1. A trading day = the overnight period (previous 16:00 to 09:30) + the cash
   session (09:30 to 16:00 New York time).
2. Weekends and holidays are not trading days; the next day's overnight period
   stretches back over them.
3. The NYSE holiday rules, plus three one-off closures, generate the calendar
   from 2010 to 2026.
4. Early closes cut the cash session to 13:00; they need a deliberate decision.
5. The data confirm every holiday and early close, and show no missing ones; odd
   ordinary days are data gaps, handled in the coverage stage.

---

## D2.7 Interview questions

**Q1.** Why split each day into an overnight return and a cash session, instead
of computing realised variance over the full 24 hours?

<details><summary>Answer</summary>

Most trading and information arrive during the cash session, and the
intraday data there are dense and reliable, so realised variance from 5-minute
returns is precise. Overnight trading in the CFD is thin and noisier, so summing
many small overnight returns would add more noise than signal. Treating the
overnight move as one return, and adding its square, still captures the full
close-to-close risk.

</details>

**Q2.** What happens to the price move over a weekend or a holiday in this
set-up?

<details><summary>Answer</summary>

It goes into the next trading day's overnight return, because the overnight
period runs from the last cash close (for example Friday 16:00) to the next
09:30 open. Nothing is lost; the overnight period is just longer.

</details>

**Q3.** Why might early-close days distort a volatility model, and how would you
handle them?

<details><summary>Answer</summary>

Their cash session is 210 minutes instead of 390, so cash realised variance is
mechanically lower, which could look like a calm day to the model. Options are
to flag and keep them, drop them, or scale their variance up. Keeping and
flagging is the cleanest: total close-to-close variance is still measured
because the missing afternoon falls into the next overnight return, and the flag
supports a robustness check.

</details>

**Q4.** How would you check that a holiday calendar is correct?

<details><summary>Answer</summary>

Compare it with what the market data actually did: on real holidays there is no
cash session or only a short morning; on early-close days trading stops early at
a known time. Every calendar holiday should look closed in the data, and no
ordinary day should look closed unless there is a data fault, which can be
confirmed separately.

</details>
