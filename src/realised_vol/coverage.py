"""Stage 1.4: how complete is each trading day's cash session?

For every trading day in the calendar, measured on New York time:

- ``expected``: minutes in the cash session (390, or 210 on early closes);
  minute labels run from 09:30 to the minute before the close;
- ``present``: how many of those minutes have a bar;
- ``coverage``: present / expected;
- ``longest_gap``: the longest run of consecutive missing minutes, counting
  runs that touch the open or the close;
- ``open_stale`` / ``close_stale``: minutes between the last bar at or before
  09:29 (or before the close) and that minute. 0 means the bar is there. These
  matter for the overnight return, which needs a price at both ends.

The ``usable`` column applies the fixed usable-day rule (decision D008):
coverage of at least 80%, no gap longer than 15 minutes, and a price no more
than 5 minutes old at 09:29 and at the close.

Run with ``uv run python -m realised_vol.coverage``.
Timestamps only.
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from realised_vol import calendar as cal
from realised_vol import config
from realised_vol.calendar_check import new_york_bars

NS_PER_MIN = 60 * 1_000_000_000


def _minute_numbers(ts: pd.Series) -> np.ndarray:
    """Naive timestamps as whole minutes since 1970, sorted and unique."""
    return np.unique(
        ts.dt.floor("min").to_numpy().astype("datetime64[ns]").astype(np.int64)
        // NS_PER_MIN
    )


def _longest_run(missing: np.ndarray) -> int:
    """Length of the longest run of True values."""
    if not missing.any():
        return 0
    padded = np.concatenate(([0], missing.astype(np.int8), [0]))
    edges = np.flatnonzero(np.diff(padded))
    return int((edges[1::2] - edges[::2]).max())


def _staleness(have: np.ndarray, minute: int, limit: int = 24 * 60) -> float:
    """Minutes from the last bar at or before ``minute`` (NaN if none in limit)."""
    i = np.searchsorted(have, minute, side="right") - 1
    if i < 0 or minute - have[i] > limit:
        return float("nan")
    return float(minute - have[i])


def day_coverage(ny_bars: pd.Series, days: pd.DataFrame) -> pd.DataFrame:
    """Coverage measures for each trading day in ``days`` (from the calendar)."""
    have = _minute_numbers(ny_bars)
    rows = []
    for d in days.itertuples(index=False):
        open_min = int(pd.Timestamp.combine(d.date, cal.CASH_OPEN).value // NS_PER_MIN)
        close_time = cal.EARLY_CLOSE if d.early_close else cal.CASH_CLOSE
        close_min = int(pd.Timestamp.combine(d.date, close_time).value // NS_PER_MIN)
        expected = np.arange(open_min, close_min)
        present = np.isin(expected, have)
        rows.append(
            {
                "date": d.date,
                "early_close": d.early_close,
                "expected": len(expected),
                "present": int(present.sum()),
                "longest_gap": _longest_run(~present),
                "open_stale": _staleness(have, open_min - 1),
                "close_stale": _staleness(have, close_min - 1),
            }
        )
    out = pd.DataFrame(rows)
    out["coverage"] = out["present"] / out["expected"]
    return out


def run(symbol: str) -> pd.DataFrame:
    ny = new_york_bars(symbol)
    first, last = ny.min().date(), ny.max().date()
    # The first full trading day is the one after the first Sunday reopen.
    days = cal.trading_days(first, last)
    days = days[days["date"] > first]
    cov = day_coverage(ny, days)
    cov["symbol"] = symbol
    cov["split"] = cov["date"].map(config.split_of_or_none)
    return cov


# The usable-day rule, fixed by the owner before any realised variance was
# computed (decision D008): rule R3.
MIN_COVERAGE = 0.80
MAX_GAP_MINUTES = 15
MAX_END_STALENESS = 5  # minutes, at 09:29 and at the close


def candidate_rules() -> dict[str, tuple[float, int]]:
    """The rules compared in stage 1.4: (minimum coverage, maximum gap)."""
    return {
        "R1 (95%, gap <= 15)": (0.95, 15),
        "R2 (80%, gap <= 10)": (0.80, 10),
        "R3 (80%, gap <= 15)": (MIN_COVERAGE, MAX_GAP_MINUTES),
        "R4 (80%, gap <= 30)": (0.80, 30),
    }


def passes(cov: pd.DataFrame, min_cov: float, max_gap: int) -> pd.Series:
    """Coverage and gap limits, plus a fresh price at both ends of the session."""
    fresh_ends = (cov["open_stale"] <= MAX_END_STALENESS) & (
        cov["close_stale"] <= MAX_END_STALENESS
    )
    return (cov["coverage"] >= min_cov) & (cov["longest_gap"] <= max_gap) & fresh_ends


def add_usable(cov: pd.DataFrame) -> pd.DataFrame:
    """Add the ``usable`` flag from the fixed rule (D008)."""
    return cov.assign(usable=passes(cov, MIN_COVERAGE, MAX_GAP_MINUTES))


def rule_table(cov: pd.DataFrame) -> pd.DataFrame:
    """Share of trading days passing each candidate rule, by symbol and year."""
    year = pd.to_datetime(cov["date"]).dt.year
    out = {"days": cov.groupby([cov["symbol"], year]).size()}
    for name, (min_cov, max_gap) in candidate_rules().items():
        ok = passes(cov, min_cov, max_gap)
        out[name] = ok.groupby([cov["symbol"], year]).mean().round(3)
    table = pd.DataFrame(out)
    table.index.names = ["symbol", "year"]
    return table


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="*", default=list(config.MAIN_SYMBOLS))
    args = parser.parse_args()
    cov = add_usable(pd.concat([run(s) for s in args.symbols], ignore_index=True))
    out = config.processed_dir() / "coverage"
    out.mkdir(parents=True, exist_ok=True)
    cov.to_csv(out / "day_coverage.csv", index=False)
    table = rule_table(cov)
    table.to_csv(out / "rule_table.csv")
    pd.set_option("display.width", 200, "display.max_rows", 100)
    print(table.to_string())
    print(f"\nReports written to {out}")


if __name__ == "__main__":
    main()
