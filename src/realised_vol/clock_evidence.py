"""Stage 1.2 evidence: what clock do the HistData files use?

The futures market behind these CFDs has a daily break and reopens at 18:00
New York time. If the file clock were New York time, every reopen would sit at
18:00 in the files. This module finds the reopen in file time for every session
and tabulates it against the daylight-saving regime of that date:

- ``both_standard``: neither the US nor Europe is on summer time
- ``both_summer``: both are on summer time
- ``us_only_summer``: the weeks when the US has moved its clocks but Europe has
  not (March, and late October to early November)

It also checks the timing of the largest move on first Fridays (the usual US
jobs-report day, released at 08:30 New York time), for 2011-2023 only.

Run with ``uv run python -m realised_vol.clock_evidence``. The reopen check uses
timestamps only; the jobs-report check uses the timing of one-minute moves.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from realised_vol import config, raw

NEW_YORK = ZoneInfo("America/New_York")
LONDON = ZoneInfo("Europe/London")  # EU-wide change dates, same instant in UTC

MIN_BREAK = pd.Timedelta(minutes=30)


def is_summer(day: pd.Timestamp, zone: ZoneInfo) -> bool:
    """Is ``zone`` on summer time at noon on this date?"""
    noon = datetime(day.year, day.month, day.day, 12, tzinfo=zone)
    return noon.dst() != timedelta(0)


def dst_regime(day: pd.Timestamp) -> str:
    us, eu = is_summer(day, NEW_YORK), is_summer(day, LONDON)
    if us and eu:
        return "both_summer"
    if not us and not eu:
        return "both_standard"
    return "us_only_summer" if us else "eu_only_summer"


def reopen_times(ts: pd.Series) -> pd.DataFrame:
    """First bar after every break of at least 30 minutes, in file time."""
    ts = ts.drop_duplicates().sort_values().reset_index(drop=True)
    gap = ts.diff()
    idx = gap[gap >= MIN_BREAK].index
    out = pd.DataFrame({"reopen": ts[idx].to_numpy(), "gap": gap[idx].to_numpy()})
    out["break_start"] = out["reopen"] - out["gap"]
    return out


def evidence(symbol: str) -> pd.DataFrame:
    frames = [
        reopen_times(raw.read_m1(p).query("parse_ok")["ts_file"])
        for p in raw.list_files(symbol, "m1")
    ]
    df = pd.concat(frames, ignore_index=True)
    # Keep only reopens in the evening (the daily or weekend reopen), not
    # intraday outages.
    df = df[df["reopen"].dt.hour.between(15, 21)].copy()
    df["date"] = df["reopen"].dt.normalize()
    df["year"] = df["reopen"].dt.year
    df["regime"] = df["date"].map(dst_regime)
    df["reopen_hhmm"] = df["reopen"].dt.strftime("%H:%M")
    df["weekend"] = df["gap"] > pd.Timedelta(hours=24)
    df["symbol"] = symbol
    return df


def summarise(df: pd.DataFrame) -> pd.DataFrame:
    """Most common reopen time, and its share, by year and regime."""

    rows = []
    for (symbol, year, regime), s in df.groupby(["symbol", "year", "regime"]):
        counts = s["reopen_hhmm"].value_counts()
        rows.append(
            {
                "symbol": symbol,
                "year": year,
                "regime": regime,
                "sessions": int(counts.sum()),
                "most_common": counts.index[0],
                "share": round(counts.iloc[0] / counts.sum(), 3),
                "second": counts.index[1] if len(counts) > 1 else "",
            }
        )
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# Second, independent check: the US jobs report at 08:30 New York time
# --------------------------------------------------------------------------

LAST_RELEASE_CHECK_YEAR = 2023  # development and validation only, no holdout


def first_fridays(start: int, end: int) -> list[pd.Timestamp]:
    """First Friday of each month: the usual (not universal) jobs-report day."""
    days = pd.date_range(f"{start}-01-01", f"{end}-12-31", freq="D")
    fridays = days[(days.weekday == 4) & (days.day <= 7)]
    return list(fridays)


def biggest_move_minute(symbol: str, start: int = 2011) -> pd.DataFrame:
    """For each first Friday, the New York minute with the largest one-minute
    move between 07:00 and 10:00. Only the timing is used, not the size.

    If the clock is right, most of these land at 08:30 New York time; a
    one-hour error would move them to 07:30 or 09:30.
    """
    from realised_vol import clock  # local import: clock is checked here

    fridays = set(first_fridays(start, LAST_RELEASE_CHECK_YEAR))
    rows = []
    for path in raw.list_files(symbol, "m1"):
        year = int(path.stem[-4:]) if path.stem[-4:].isdigit() else None
        if year is None or year < start or year > LAST_RELEASE_CHECK_YEAR:
            continue
        df = raw.read_m1(path).query("parse_ok")
        df = df.drop_duplicates(subset=["ts_file", "close"])
        ny = clock.utc_to_new_york(clock.file_to_utc(df["ts_file"]))
        df = df.assign(ny=ny.dt.tz_localize(None)).dropna(subset=["ny"])
        df = df.sort_values("ny")
        df["move"] = np.log(df["close"]).diff().abs()
        df["gap"] = df["ny"].diff()
        df = df[df["gap"] == pd.Timedelta(minutes=1)]  # consecutive bars only
        df["day"] = df["ny"].dt.normalize()
        window = df[df["day"].isin(fridays) & df["ny"].dt.hour.between(7, 9)]
        for day, g in window.groupby("day"):
            top = g.loc[g["move"].idxmax()]
            rows.append(
                {
                    "symbol": symbol,
                    "day": day,
                    "regime": dst_regime(day),
                    "minute": top["ny"].strftime("%H:%M"),
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="*", default=list(config.MAIN_SYMBOLS))
    args = parser.parse_args()
    detail = pd.concat([evidence(s) for s in args.symbols], ignore_index=True)
    summary = summarise(detail)
    out = config.processed_dir() / "clock"
    out.mkdir(parents=True, exist_ok=True)
    detail.to_csv(out / "reopen_detail.csv", index=False)
    summary.to_csv(out / "reopen_summary.csv", index=False)
    pd.set_option("display.width", 200, "display.max_rows", 500)
    print(summary.to_string(index=False))

    releases = pd.concat(
        [biggest_move_minute(s) for s in args.symbols], ignore_index=True
    )
    releases.to_csv(out / "jobs_report_minute.csv", index=False)
    minutes = releases["minute"].str.slice(0, 2).astype(int) * 60 + releases[
        "minute"
    ].str.slice(3, 5).astype(int)
    print("\nFirst Fridays: share whose biggest 07:00-10:00 move is at")
    for label, start in (
        ("07:30-07:32", 450),
        ("08:30-08:32", 510),
        ("09:30-09:32", 570),
    ):
        hit = minutes.between(start, start + 2)
        print(f"  {label}: {hit.groupby(releases['symbol']).mean().round(3).to_dict()}")
    print(f"\nReports written to {out}")


if __name__ == "__main__":
    main()
