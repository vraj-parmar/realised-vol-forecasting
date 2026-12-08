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
| F1 | A repeated hour: the 19:00–19:59 file-clock hour appears twice, the second copy identical to the first, with the timestamps stepping back once | Last Sunday of October, 2019–2025, both symbols (56–60 repeated minutes each year) | Development (2019), validation, holdout | Flagged. To be explained by the clock stage (1.2), since the last Sunday of October is the European clock change. Exact copies carry no new information; they will be kept once, and the fact recorded. |
| F2 | The same repeated-hour pattern in tick data | 2023-10 tick file: 1,244 (`spxusd`) and 10,186 (`nsxusd`) exact duplicate ticks, one step back in time | Validation | As F1. |
| F3 | Conflicting duplicates: the same minute appears twice with different prices, interleaved out of time order | `nsxusd`, 2026-06 to 2026-11 (12–248 extra conflicting rows a month; some minutes have three versions); `spxusd`, 2026-07 and 2026-10 (10 extra rows in all) | Holdout only | Flagged. To be examined later for faults only, without computing returns, before the holdout run. |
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

**Still open.** Fault F1 (a repeated 19:00 hour on the last Sunday of October,
2019–2025) sits on the European change date but on Sunday evening, not at the
Saturday-evening change instant. To be explained before the conversion is
signed off.

**Status.** Conversion code (`src/realised_vol/clock.py`) to be written by the
owner; tests are in `tests/test_clock.py`.

## Stages

1. Inventory and integrity: done (2026-12-08).
2. Clock (file time zone): evidence done; conversion code in progress.
3. US trading calendar: not started.
4. Coverage and the usable-day rule: not started.
5. Sampling grids: not started.
6. Noise check against tick data: not started.
7. Daily outputs: not started.
