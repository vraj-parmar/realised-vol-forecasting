# Data quality

Findings from each pipeline stage, with every fault found and how it was
handled. Bad data are flagged, never dropped silently.

## Sources

- HistData 1-minute bars (bid prices) for `spxusd` and `nsxusd`: yearly files
  for 2010–2025, monthly files for January–November 2026.
- HistData tick samples (bid and ask) for six months: 2012-03, 2015-07, 2018-10,
  2020-03, 2022-01 and 2023-10.
- Files are shared and read-only, under `$CVP_DATA_DIR/raw/histdata/`, with
  SHA-256 checksums in `manifest.jsonl`. They are not redistributed.

## Stage 1.1: inventory and integrity (2026-12-08)

Run with `uv run python -m realised_vol.inventory`. Code: `src/realised_vol/raw.py`.
The run writes per-file reports to
`$CVP_DATA_DIR/processed/realised-vol-forecasting/inventory/`. Timestamps below
are file-clock times; the file time zone has not been established yet.

### Checksums

- 66 files checked for `spxusd` and `nsxusd`: 27 minute files and 6 tick files
  each.
- Every file is listed in `manifest.jsonl`, and every file matches its size,
  SHA-256 checksum and zip members. Every file is read-only.
- No unlisted files.

### Parsing

- Every line of every file parsed: no malformed lines, no unparseable
  timestamps or prices.
- Minute bars: volume is 0 on every row, all prices are positive, and every bar
  has high ≥ open, close, low and low ≤ open, close, high.
- Tick rows: no crossed or locked quotes (ask is always above bid).

### Date range

- Both symbols start on **Sunday 2010-11-14 at 18:00** (file clock). The first
  full trading day is therefore Monday 2010-11-15.
- Both symbols end on **Friday 2026-11-13 at 16:13**. The November 2026 file is
  about half the size of the other monthly files, for every symbol downloaded on
  5–8 December, so HistData's published November file appears to stop at
  13 November. **The holdout has no data from 16 to 30 November 2026.**

### Faults found

| ID | Fault | Where | Split | Handling |
|---|---|---|---|---|
| F1 | A repeated hour: the 19:00–19:59 file-clock hour appears twice, the second copy identical to the first, with the timestamps stepping back once | Last Sunday of October, 2019–2025, both symbols (56–60 repeated minutes each year) | Development (2019), validation, holdout | Explained in stage 1.2: a write-out artefact, not a clock shift. The second copy is bar-for-bar identical and the timeline around it has no gap. The second copy is dropped (exact duplicates only); 19:00 file time is 20:00 New York, outside the cash session. |
| F2 | The same repeated-hour pattern in tick data | 2023-10 tick file: 1,244 (`spxusd`) and 10,186 (`nsxusd`) exact duplicate ticks, one step back in time | Validation | As F1. |
| F3 | Conflicting duplicates: the same minute appears twice with different prices, interleaved out of time order | `nsxusd`, 2026-06 to 2026-11 (12–248 extra conflicting rows a month; some minutes have three versions); `spxusd`, 2026-07 and 2026-10 (10 extra rows in all) | Holdout only | Flagged, then examined for faults only before the holdout run. Every conflicting version is dropped and the minute counts as missing (D010). |
| F4 | Sessions with unusual first bars: files for 2012 and 2013 open at 06:00 on 3 and 2 January | Both symbols | Development | To be checked against the trading calendar (stage 1.3). |
| F5 | Quotes on a US market holiday: 2018 opens at 16:30 on Monday 1 January | Both symbols | Development | To be handled by the trading calendar (stage 1.3). |

### Tick spreads (median ask − bid, index points)

| Month | `spxusd` | `nsxusd` |
|---|---|---|
| 2012-03 | 0.25 | 0.25 |
| 2015-07 | 0.25 | 0.30 |
| 2018-10 | 0.25 | 0.50 |
| 2020-03 | 0.52 | 1.62 |
| 2022-01 | 0.52 | 2.44 |
| 2023-10 | 0.51 | 1.56 |

These agree with the earlier project's reported spreads: the spread widened
after 2018, sharply for `nsxusd`.

### Earlier findings re-checked so far

- Exact duplicate 19:00 hours on the last Sunday of October, 2019–2025:
  **confirmed**.
- Interleaved conflicting duplicates in 2026, holdout only: **confirmed**, mostly
  in `nsxusd`.
- Spread levels: **confirmed**.
- Time zone, bid-only bars, coverage, missing sessions and jumps: not yet
  re-checked.

## Stage 1.2: the file clock (evidence, 2026-12-08)

Run with `uv run python -m realised_vol.clock_evidence`. Code:
`src/realised_vol/clock_evidence.py`. Background: `docs/learning/data-1-time-zones.md`.

**Method.** The market reopens daily at 18:00 New York time. For every session,
the first bar after a break of at least 30 minutes was found in file time, and
tabulated by year and by summer-time regime (both regions on winter time, both
on summer time, or the mismatch weeks when only the US is on summer time).

**Result.** Most common reopen time, both indices:

| Years | Both winter | Both summer | Mismatch weeks |
|---|---|---|---|
| 2010–2018 | 18:00 | 18:00 | 18:00 |
| 2019–2026 | 18:00 | 18:00 | 17:00 |

- Up to 2018 the file clock is New York local time.
- From 2019 it is UTC−5 while Europe is on winter time and UTC−4 while Europe is
  on summer time (New York time, but switching on European dates).
- HistData's documented fixed UTC−5 is **rejected**: it would put the summer
  reopen at 17:00.
- The switch falls between November 2018 (last mismatch week at 18:00) and
  March 2019 (first at 17:00). Both regions are on winter time throughout that
  window, so any switch date inside it gives identical conversions.
- 2010–2011 are **not** irregular for the reopen: all 2010 weekend reopens and
  95% of 2011 ones fall between 18:00 and 18:10 file time. The lower share at
  exactly 18:00 is sparse quoting (the first bar arrives a minute or two late).
- Check of the proposed rule: converting weekend reopens with it places 97–98%
  of them between 18:00 and 18:10 New York time in every regime. The rest are
  late openings (missing data, such as February–July 2023), holiday sessions,
  and a few quotes a few minutes before 18:00 in 2011. None shows a one-hour
  shift.

**Earlier findings re-checked:** the New York rule to 2018 and the European-date
rule from 2019 are **confirmed**. "2010–2011 irregular" is **not confirmed** for
the reopen; their other features are checked in later stages.

**Fault F1 explained.** On the Sunday after the European clock change, the
session opens at 17:00 file time (18:00 New York, as the rule predicts) and runs
without a gap to 19:59. The file then repeats 19:00–19:59, bar for bar
identical, and carries on from 20:00. Checked for both indices in 2019, 2021
and 2025. A real clock shift would bring new prices and leave a gap or overlap
in the timeline; an identical replay of an hour does neither. So F1 is an
artefact of how the hour was written out, the rule is unaffected, and the fix
is to drop the second, identical copy. The repeated hour is 20:00–20:59 New
York time, outside the cash session.

**Conversion on the real data.** `src/realised_vol/clock.py` converted every
row of all 54 minute files. **No row** falls on a non-existent or ambiguous time.

**Weekend reopens after conversion.** 93–98% fall between 18:00 and 18:10 New
York time in every regime. The 25 that look one hour out (17:0x or 19:0x) all
sit after a weekend break of unusual length, so they are late or early
openings, not clock errors:

- 23 late openings at 19:00: 20 from February to July 2023 (one of them the
  session after the 4 July holiday), matching the earlier project's report of
  missing hours in that period, plus 7 January 2024 (both indices) and
  3 November 2024 (the US clock-change Sunday);
- two at 17:05 on 23 January 2011 (both indices), a quote before the open,
  matching the earlier report of stray quotes before the Sunday open in 2011.

**Independent check: the US jobs report.** The monthly jobs report is released
at 08:30 New York time, usually on the first Friday of the month. For each
first Friday from 2011 to 2023 (153 days; the holdout is excluded), I found the
New York minute with the largest one-minute move between 07:00 and 10:00:

| Minute of largest move | `spxusd` | `nsxusd` |
|---|---|---|
| 07:30–07:32 | 0% | 0% |
| **08:30–08:32** | **56%** | **44%** |
| 09:30–09:32 (cash open) | 7% | 10% |

A one-hour clock error would move the release to 07:30 or 09:30. It is at 08:30
in both eras (2011–2018: 42–59%; 2019–2023: 48–52%). In the mismatch weeks from
2019, where taking the file time at face value would put the release at 07:30,
the largest move is at 08:30–08:39 on every first Friday. The share is below
100% because not every first Friday is a release day and some releases move the
market little.

**Conclusion.** The clock rule is confirmed by two independent anchors (the
18:00 reopen and the 08:30 release). Decision D006.

## Stage 1.3: US trading calendar (2026-12-08)

Code: `src/realised_vol/calendar.py` (rules) and
`src/realised_vol/calendar_check.py` (check against the data, run with
`uv run python -m realised_vol.calendar_check`). Background:
`docs/learning/data-2-trading-days.md`.

**Calendar.** Generated from the NYSE rules for 2010–2026 plus three one-off
closures. Trading days per year match the published NYSE counts (tests for
2011–2013, 2015, 2017–2024). 2026 is generated from the rules; any closure
announced after mid-2026 would not be included, but the data to 13 November
2026 show none.

**Check against the data.** For every weekday: bars in the 09:30–16:00 New York
window, and the start of the first pause of 30 minutes or more after 10:00.

| Calendar | Days per index | What the data show |
|---|---|---|
| Holiday | 151 | all: no cash session (53–54) or an early stop (97–98), three-quarters of them at 12:45–13:30 and most of the rest around 11:30 (2010–2014) |
| Early close | 34 | all stop early, 31 of them at 13:14–13:16 (the futures' 13:15 early close) |
| Normal | 3,990 | 3,872 normal; 118 odd, all explained below as data gaps |

No calendar holiday or early close looks like a normal day, and no unlisted
closure appears. The 13:15 stop on early-close days is one more confirmation of
the clock rule (D006).

**Ordinary days that look odd (data faults, passed to stage 1.4):**

| ID | Fault | Days | Split |
|---|---|---|---|
| F6 | No cash session at all | 21–24 February 2017; 30 November 2020 (both indices) | Development, validation |
| F7 | Cash session stops early, hours missing | 107 days per index, February to July 2023 | Validation |
| F8 | Shorter gaps in the cash session | `spxusd`: 2010-12-31 (the 2010 file ends at 14:57), 2015-08-21, 2024-01-08, 2024-01-12, 2024-01-22, 2026-11-05; `nsxusd`: 2015-08-21, 2024-08-12, 2024-10-24, 2024-10-28, 2024-11-14, 2026-03-12 | Development, holdout |

F6 and F7 **confirm** the earlier project's reports of days with no cash
session and of missing hours in 2023.

**Early-close days:** kept and flagged (decision D007, option A).

## Stage 1.4: coverage and the usable-day rule (2026-12-08)

Run with `uv run python -m realised_vol.coverage`. Code:
`src/realised_vol/coverage.py`. Background: `docs/learning/data-3-coverage.md`.

For every trading day: coverage (share of the 390 cash minutes, or 210 on early
closes, that have a bar), the longest run of missing minutes, and the staleness
of the last price at 09:29 and at the close.

**Findings.**

- `nsxusd`: median coverage 100% in every year; longest gap 0–1 minutes on a
  typical day. Earlier report of 98–100% usable days: **confirmed**.
- `spxusd`, 2010–2017: median coverage 85–99%, but the typical longest gap is
  only 1–4 minutes. The missing minutes are scattered single minutes without a
  new quote, not outages. The earlier report (33–64% of days at ≥ 95% coverage
  in 2011–2014, 43% in 2017) is **confirmed**, but its reading as a data loss is
  **not**: most of those days have no gap longer than 6 minutes.
- 2023, both indices: about 44% of days have hours missing (fault F7); the
  worst tenth have under 47% coverage and gaps of 120 minutes or more.
  **Confirmed.**
- Price staleness at 09:29 or the close above 5 minutes: 84 (`nsxusd`) and 93
  (`spxusd`) days, mostly in 2023.

**Share of trading days passing candidate rules** (each also needs a price within
5 minutes of 09:29 and of the close):

| Index, rule | Development | Validation | Holdout |
|---|---|---|---|
| `nsxusd`, R1 (≥ 95%, gap ≤ 15) | 98.7% | 88.3% | 99.3% |
| `nsxusd`, R3 (≥ 80%, gap ≤ 15) | 99.2% | 88.3% | 99.3% |
| `spxusd`, R1 | 63.8% | 88.3% | 99.4% |
| `spxusd`, R3 | 93.8% | 88.4% | 99.4% |

R2 (≥ 80%, gap ≤ 10) and R4 (≥ 80%, gap ≤ 30) are within one percentage point
of R3. Full table by year: `processed/realised-vol-forecasting/coverage/`.

**Rule fixed: R3** (decision D008). Usable days: `nsxusd` 99.2% / 88.3% / 99.3%
and `spxusd` 93.8% / 88.4% / 99.4% of development / validation / holdout days.

**Main index:** `nsxusd`, with `spxusd` as the robustness check (decision D009).

## Stage 1.5: sampling grids (2026-12-08)

Run with `uv run python -m realised_vol.build_grids`. Code:
`src/realised_vol/grid.py`, `src/realised_vol/bars.py`. Background:
`docs/learning/data-4-sampling-grids.md`.

**Bar loading (all stages now read bars this way).** Rows read: 4,699,036
(`spxusd`) and 5,334,518 (`nsxusd`). No unparseable rows and no
non-existent or ambiguous times. Exact duplicates kept once: 415 and 420 rows
(fault F1). Conflicting duplicates dropped: 20 rows over 10 minutes (`spxusd`)
and 1,138 rows over 540 minutes (`nsxusd`), all in 2026 (fault F3, decision
D010). Coverage and usable-day counts were recomputed with this
loader and are unchanged.

**Grids.** Previous-tick prices at 1, 5 and 10 minutes from 09:30 to the close
(16:00, or 13:00 on early closes) for every trading day from 2010-11-15 to
2026-11-13: 1,567,264 one-minute points per index. No grid price is missing.
Bar labels are treated as the start of the minute (confirmed with tick data in
stage 1.6).

**Carried-forward points on usable days (5-minute grid):**

| | Development | Validation | Holdout |
|---|---|---|---|
| `nsxusd` | 0.15% | 0.02% | 0.20% |
| `spxusd` | 4.16% | 0.12% | 0.06% |

The oldest carried price on a usable day is 15 minutes, the limit set by rule
R3. The 1- and 10-minute grids give similar shares. Per-day counts:
`processed/realised-vol-forecasting/grids/carried_forward.csv`.

## Stage 1.6: tick samples (2026-12-08)

Run with `uv run python -m realised_vol.tick_check`. Code:
`src/realised_vol/tick_check.py`. Background:
`docs/learning/data-5-ticks-bid-mid.md`. Six tick months per index (2012-03,
2015-07, 2018-10, 2020-03, 2022-01, 2023-10); none in the holdout. The tick
files use the same file clock as the minute files.

**How the bars were made.** Minute bars rebuilt from the ticks match the minute
files exactly (open, high, low and close, 100% of bars, all 12 months) when they
are built from **bid** prices and labelled by the **minute they start**. Every
other combination matches at most 6% of bars. The earlier project's finding
that the bars are bid-only is **confirmed**, and the start-of-minute label
assumed by the grids (stage 1.5) is **confirmed**.

**Bid against mid.** On usable days, realised variance (sum of squared log
returns) from bid-tick grids divided by the same from mid-tick grids:

| | Days | 5th pct | Median | 95th pct | Max |
|---|---|---|---|---|---|
| `nsxusd`, 1 min | 125 | 0.997 | 1.001 | 1.012 | 1.039 |
| `nsxusd`, 5 min | 125 | 0.995 | 1.000 | 1.009 | 1.036 |
| `nsxusd`, 10 min | 125 | 0.993 | 1.000 | 1.008 | 1.020 |
| `spxusd`, 1 min | 121 | 0.999 | 1.000 | 1.004 | 1.019 |
| `spxusd`, 5 min | 121 | 0.998 | 1.000 | 1.003 | 1.007 |
| `spxusd`, 10 min | 121 | 0.998 | 1.000 | 1.003 | 1.031 |

Quoting on the bid alone adds almost no noise: the spread is nearly constant,
so bid and mid move together. This holds after 2020 too, when the `nsxusd`
cash-session spread widened from 0.25–0.3 to about 1.4 points; the concern
noted in decision D009 is resolved. Median cash-session spreads: `spxusd` 0.25
to 2018, about 0.50 from 2020; `nsxusd` 0.25–0.30 to 2018, about 1.41–1.42 from
2020. The all-hours medians in stage 1.1 (1.56–2.44 for `nsxusd` from 2020) are
higher because spreads are wider outside the cash session.

**Not covered here:** microstructure noise common to bid and mid (stale or
bouncing quotes). That is measured with the signature plot on development data
in stage 2.

## Stage 1.7: daily tables (2026-12-08)

Run with `uv run python -m realised_vol.daily`. Code: `src/realised_vol/daily.py`.
Output: `$CVP_DATA_DIR/processed/realised-vol-forecasting/daily/<symbol>.parquet`.

One row per trading day, 2010-11-15 to 2023-12-29 (3,303 days per index):
date, split, `usable`, `early_close`, open and close prices, the lists of
cash-session log returns on the 1-, 5- and 10-minute grids (390, 78 and 39 on
a normal day; 210, 42 and 21 on an early close), carried-forward counts, the
overnight return, the close-to-close return, and `overnight_ok` (both the
previous close and today's open price are no more than 5 minutes old).

**Holdout kept out.** Holdout days are removed before any return is computed.
`--include-holdout` writes them to a separate file, for stage 6 only.

**Checks.**

- Overnight return + sum of cash returns = close-to-close return on every day,
  for all three grids (largest difference 0).
- Close-to-close returns agree exactly with an independent calculation from the
  5-minute grid's closes.

**Days with a complete target** (usable and `overnight_ok`):

| | Development | Validation |
|---|---|---|
| `nsxusd` | 2,274 of 2,297 | 885 of 1,006 |
| `spxusd` | 2,153 of 2,297 | 887 of 1,006 |

7 (`nsxusd`) and 4 (`spxusd`) usable days have a stale previous close, because
the day before was unusable; their overnight return is unreliable. Decision
D011: only days with `target_ok` (usable and `overnight_ok`) count as targets.

## Stages

1. Inventory and integrity: done (2026-12-08).
2. Clock (file time zone): done (2026-12-08).
3. US trading calendar: done (2026-12-08).
4. Coverage and the usable-day rule: done (2026-12-08).
5. Sampling grids: done (2026-12-08).
6. Noise check against tick data: done (2026-12-08).
7. Daily outputs: done (2026-12-08).
