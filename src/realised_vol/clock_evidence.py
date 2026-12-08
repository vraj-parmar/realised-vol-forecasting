"""Stage 1.2 evidence: what clock do the HistData files use?

The futures market behind these CFDs has a daily break and reopens at 18:00
New York time. If the file clock were New York time, every reopen would sit at
18:00 in the files. This module finds the reopen in file time for every session
and tabulates it against the daylight-saving regime of that date:

- ``both_standard``: neither the US nor Europe is on summer time
- ``both_summer``: both are on summer time
- ``us_only_summer``: the weeks when the US has moved its clocks but Europe has
  not (March, and late October to early November)

Run with ``uv run python -m realised_vol.clock_evidence``. Only timestamps are
used; no prices or returns.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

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
    print(f"\nReports written to {out}")


if __name__ == "__main__":
    main()
