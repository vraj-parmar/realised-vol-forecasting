# Data note 1: time zones and the file clock

Before any volatility can be measured, every price needs the right time
attached. This note builds up from what a time zone is to how I worked out
which clock the HistData files use. It follows the same order as note 1: the
idea, an example, the details, then going deeper.

---

## D1.1 Why the time matters here

### The idea

My daily measure of volatility will be built from the prices **during the US
trading day**: 09:30 to 16:00 New York time. This is called the **cash
session**, because it is when the shares in the index themselves trade on the
exchanges. The CFD trades almost all day and night, but the cash session is
when most of the trading and news happens.

So for every one-minute bar, I must know: **what time was it in New York?** If
I get this wrong by one hour, then:

- the "day" includes an hour of quiet overnight trading and misses an hour of
  the busy session;
- the 16:00 close, the price my forecasts are made from, is the wrong price;
- a forecast could accidentally use a price from **after** the close, which is
  **look-ahead**: using information that would not have been known at the time.

### Example

The US jobs report comes out at 08:30 New York time and often moves the market
sharply. If my clock is one hour out, that jump appears at 09:30, right on the
cash open, and gets counted inside my trading day when it should be part of
the overnight move.

---

## D1.2 UTC: one reference clock for the whole world

### The idea

Every place sets its clocks so that midday is roughly when the sun is highest.
That means clocks in different places disagree. To compare them, there is one
reference clock: **UTC** (Coordinated Universal Time). It is essentially the
time in London in winter, and it **never changes** for summer.

Every local time is UTC plus or minus some hours. That difference is the
**offset**.

### Example

New York in winter is **UTC−5**. When it is 15:00 UTC, it is 10:00 in New York.

---

## D1.3 Summer time (daylight saving time)

### The idea

Many countries move their clocks **forward one hour in spring** and **back one
hour in autumn**, to get more daylight in the evening. This is called **summer
time** or **daylight saving time** (DST).

So New York's offset changes during the year:

| Period | New York's clock | Offset |
|---|---|---|
| Winter | Eastern Standard Time (EST) | UTC−5 |
| Summer | Eastern Daylight Time (EDT) | UTC−4 |

### The catch: the US and Europe change on different dates

| | Clocks go forward | Clocks go back |
|---|---|---|
| **United States** (since 2007) | 2nd Sunday of March | 1st Sunday of November |
| **European Union and UK** | last Sunday of March | last Sunday of October |

So for about **three weeks each year** the two disagree:

- about two weeks in March, when the US has moved forward but Europe has not;
- about one week from late October to early November, when Europe has moved
  back but the US has not.

I call these the **mismatch weeks**. In 2021 they were 14–27 March and
31 October–6 November.

---

## D1.4 Times that do not exist, and times that happen twice

### The idea

When clocks jump forward, an hour of local time is **skipped**. When they go
back, an hour **happens twice**.

### Example (New York)

- On 14 March 2021 the clocks went from 01:59 straight to 03:00. So **02:30 on
  that day never existed** in New York. This is a **non-existent** time.
- On 7 November 2021 the clocks went from 01:59 back to 01:00. So **01:30
  happened twice**: once at UTC−4, then again an hour later at UTC−5. This is an
  **ambiguous** time: from the local time alone I cannot tell which one is
  meant.

### Why this matters for code

If a file holds local times, converting a non-existent or ambiguous time to UTC
has no single right answer. The code must notice these cases and flag them,
not quietly pick one. Luckily, all these clock changes happen in the early
hours of a weekend, when the market is mostly closed.

---

## D1.5 Naive and aware timestamps (a Python idea)

- A **naive** timestamp is just a date and a time, like `2021-03-16 10:00`,
  with no time zone attached. It does not say which clock it was read from.
- An **aware** timestamp carries its time zone, like `2021-03-16 10:00-04:00`
  (New York, summer) or `2021-03-16 14:00+00:00` (UTC). It points to one exact
  instant.

The raw files hold naive timestamps. In my code they sit in a column called
`ts_file`. Converting them means deciding **which clock they were read from**,
then attaching that clock to make them aware. pandas does this with
`tz_localize` (attach a zone to naive times) and `tz_convert` (move aware times
to another zone).

---

## D1.6 How to find out which clock a file uses

### The idea

HistData's documentation says the files use a fixed UTC−5 all year (New York
winter time, never changing). The earlier project found that this is false. I
should not trust either claim; I should **test it against the data**.

The trick is to find an event that always happens at a **known New York time**,
then see what time the file says it happened. If the file clock were New York
time, the event would always appear at the same file time. If the file clock
follows some other rule, the event will shift in particular weeks of the year.

My event: **the daily reopen**. The futures market behind these CFDs closes
each afternoon and reopens at **18:00 New York time**. In the data, this shows
up as a gap in the bars followed by the first new bar.

### What each possible clock would show

| If the file clock is… | Reopen in normal weeks | Reopen in mismatch weeks |
|---|---|---|
| New York time (changes on US dates) | 18:00 | 18:00 |
| Fixed UTC−5 (never changes) | 18:00 in winter, **17:00 all summer** | 17:00 |
| UTC−5, but changes on **European** dates | 18:00 | **17:00** |

The last row needs a moment's thought. In a mismatch week, New York has already
moved to UTC−4, but this clock is still on UTC−5, one hour behind. So 18:00 in
New York is 22:00 UTC, which this clock shows as **17:00**.

### What my data show

I measured the reopen for every session from 2010 to 2026
(`src/realised_vol/clock_evidence.py`). The most common reopen time:

| Years | Winter (both standard) | Summer (both on summer time) | Mismatch weeks |
|---|---|---|---|
| 2010–2018 | 18:00 | 18:00 | **18:00** |
| 2019–2026 | 18:00 | 18:00 | **17:00** |

The same holds for both indices. So:

- **Up to 2018, the file clock is New York time.**
- **From 2019, the file clock is New York time but switches on European dates.**
  Put another way: UTC−5 when Europe is on winter time, UTC−4 when Europe is on
  summer time.
- **Fixed UTC−5 is ruled out**: the summer reopen would be at 17:00, and it
  is not.

The switch happened between November 2018 (last mismatch week at 18:00) and
March 2019 (first at 17:00). Between those dates both regions are on winter
time, so both rules give the same answer there, and any switch date in that
window gives identical results.

The earlier project called 2010–2011 "irregular". My check says that, at least
for the reopen, they behave like New York time: every weekend reopen in 2010,
and 95% in 2011, falls between 18:00 and 18:10. The early years just have
fewer quotes, so the first bar after a break often arrives a minute or two late.

---

## D1.7 Worked examples

| File time | Rule | Offset | UTC | New York |
|---|---|---|---|---|
| 2015-07-15 10:00 | New York | UTC−4 (US summer) | 14:00 | 10:00 |
| 2015-03-10 10:00 | New York | UTC−4 (US summer, a mismatch week) | 14:00 | 10:00 |
| 2021-07-15 10:00 | European dates | UTC−4 (EU summer) | 14:00 | 10:00 |
| 2021-01-15 10:00 | European dates | UTC−5 (EU winter) | 15:00 | 10:00 |
| 2021-03-16 10:00 | European dates | UTC−5 (EU still winter) | 15:00 | **11:00** |
| 2021-03-14 17:00 | European dates | UTC−5 | 22:00 | **18:00**, the reopen |

The fifth row is the one that matters. A bar labelled 10:00 in the file during
a 2021 mismatch week really happened at 11:00 in New York. If I took the file
time at face value, the 09:30 open would be off by an hour for those weeks.

---

## D1.8 Going deeper: converting under the European rule

For files up to 2018, conversion is one step: attach the New York zone, then
convert to UTC.

From 2019 it is trickier, because whether Europe is on summer time depends on
the **instant**, which is what I am trying to find. One way round this:

1. Try both offsets: UTC = file time + 4 hours (if EU summer), and UTC = file
   time + 5 hours (if EU winter).
2. For each candidate, check whether Europe really was on summer time at that
   UTC instant. Keep the candidates that agree with themselves.
3. Usually exactly **one** candidate survives. If **none** does, the file time
   cannot exist under this clock. If **both** do, it is ambiguous.

Europe changes its clocks at 01:00 UTC on the last Sunday of March and of
October. Under this clock that is Saturday evening, around 20:00 file time,
when the market is closed. So non-existent and ambiguous times should never
appear in real trading data, and the code should flag them if they do.

**The repeated hour (fault F1), explained.** The data show a repeated 19:00
hour on the last Sunday of October: the European change date, but on Sunday
evening rather than at the Saturday-evening change instant. Looking closely,
the session opens at 17:00 file time (18:00 New York, as the rule says), runs
without a break to 19:59, then the same hour is written out again, bar for bar
identical, before carrying on from 20:00. A real clock change would bring new
prices and leave a gap or overlap in time; an exact replay does neither. So it
is a copying fault in the file, not a different clock, and dropping the second
copy fixes it.

---

## D1.8b How `clock.py` works

The code is in `src/realised_vol/clock.py`. Four steps:

1. **`eu_summer_time`** answers "is Europe on summer time at this instant?".
   London's clock reads the same as UTC in winter and one hour ahead in summer.
   So I convert each UTC instant to London time, remove the zone labels from
   both, and check whether the difference is one hour.
2. **`_new_york_rule_to_utc`** handles files to 2018. pandas' `tz_localize`
   attaches the New York zone; `ambiguous="NaT"` and `nonexistent="NaT"` turn
   the repeated and skipped times into NaT instead of guessing. `tz_convert`
   then moves the instants to UTC.
3. **`_european_rule_to_utc`** handles files from 2019, using the "try both"
   method from D1.8. For a file time *f*:
   - summer candidate: UTC = *f* + 4 h, valid if Europe **is** on summer time
     then;
   - winter candidate: UTC = *f* + 5 h, valid if Europe is **not**.

   Exactly one valid candidate: use it. Two (the repeated hour) or none (the
   skipped hour): NaT. Everything is done on whole columns at once, which is
   fast enough for millions of rows.
4. **`file_to_utc`** sends each row to the right rule by its date (before or
   from 1 January 2019) and puts the results back in the original order.
   **`utc_to_new_york`** is one `tz_convert` call.

Worked through by hand, for 2021-10-30 20:30 (the Saturday evening Europe puts
its clocks back):

- summer candidate: 20:30 + 4 h = 00:30 UTC on 31 October. Europe changes at
  01:00 UTC, so it is still summer time: **valid**;
- winter candidate: 20:30 + 5 h = 01:30 UTC. That is after the change, so
  Europe is on winter time: **also valid**;
- two valid answers, so the time is ambiguous: NaT.

The tests in `tests/test_clock.py` cover every row of the D1.7 table, both
clock changes under each rule, and the 18:00 reopen.

---

## D1.9 Summary in five lines

1. UTC is the one reference clock; every local time is UTC plus an offset.
2. New York is UTC−5 in winter and UTC−4 in summer; the US and Europe change on
   different dates, giving about three mismatch weeks a year.
3. Clock changes create non-existent and ambiguous local times, which code must
   flag.
4. A file's clock can be tested against an event at a known New York time; I
   used the 18:00 daily reopen.
5. The files use New York time up to 2018, then New York time switched on
   European dates.

---

## D1.10 Interview questions

**Q1.** Why does a one-hour clock error matter for daily realised volatility?

<details><summary>Answer</summary>

The day is defined as the 09:30–16:00 New York cash session. A one-hour shift
swaps an hour of the busy session for an hour of quiet overnight trading,
moves the 16:00 close to the wrong price, and can let a forecast use prices from
after the close, which is look-ahead bias. It can also move news like the 08:30
jobs report into or out of the day.

</details>

**Q2.** What are non-existent and ambiguous local times, and how should code
handle them?

<details><summary>Answer</summary>

When clocks go forward, an hour of local time is skipped, so times in it never
existed. When clocks go back, an hour happens twice, so a local time in it could
mean two different instants. Code should detect both and flag them (for
example as missing), never silently guess, and the number of such cases should
be reported.

</details>

**Q3.** How would you check which time zone a data vendor really uses?

<details><summary>Answer</summary>

Find events that happen at a known local time, such as the daily market reopen
or scheduled economic releases, and see what time the data put them at, across
the year. Look especially at the weeks when the US and Europe are on different
summer-time settings, because different candidate clocks disagree there. The
pattern of shifts identifies the rule.

</details>

**Q4.** Why not just trust the vendor's documentation?

<details><summary>Answer</summary>

Documentation can be wrong or out of date, and here it was: HistData says fixed
UTC−5, but the data contradict that. A clock error silently corrupts every
downstream number, so it is cheap insurance to test it against the data.

</details>
