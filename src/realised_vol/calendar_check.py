"""Stage 1.3: check the trading calendar against the data.

On a normal weekday the CFD trades through the cash session and pauses only at
17:00 New York time. On a US holiday or an early-close day, the futures market
behind it stops around 13:00 (or does not trade at all). So every weekday is
classed by what the data show, and compared with the calendar:

- ``cash_bars``: bars between 09:30 and 15:59 New York time
- ``stop``: start of the first break of 30 minutes or more after 10:00 New
  York time (for example 11:30 or 13:00 on a holiday, 17:00 on a normal day)

A stop before 15:00 is classed ``stops_early``; fewer than 30 cash bars is
``no_cash_session``. Data gaps also cause early stops, so disagreements on
ordinary days are coverage questions for stage 1.4, not calendar errors.

Run with ``uv run python -m realised_vol.calendar_check``. Timestamps only.
"""

from __future__ import annotations

import argparse

import pandas as pd

from realised_vol import calendar as cal
from realised_vol import clock, config, raw

MIN_BREAK = pd.Timedelta(minutes=30)
MIN_CASH_BARS = 30  # fewer than this: treat the cash session as absent


def new_york_bars(symbol: str) -> pd.Series:
    """All bar times of one symbol in naive New York time, sorted and unique."""
    parts = []
    for path in raw.list_files(symbol, "m1"):
        ts = raw.read_m1(path).query("parse_ok")["ts_file"]
        ny = clock.utc_to_new_york(clock.file_to_utc(ts)).dt.tz_localize(None)
        parts.append(ny.dropna())
    return pd.concat(parts).drop_duplicates().sort_values().reset_index(drop=True)


def daily_profile(ny: pd.Series) -> pd.DataFrame:
    """Per New York weekday: bars in the cash session and the first stop."""
    df = pd.DataFrame({"ny": ny})
    df["date"] = df["ny"].dt.date
    minutes = df["ny"].dt.hour * 60 + df["ny"].dt.minute
    df["cash"] = minutes.between(9 * 60 + 30, 16 * 60 - 1)
    nxt = df["ny"].shift(-1)
    df["break_after"] = (nxt - df["ny"]) >= MIN_BREAK
    late = minutes >= 10 * 60
    stops = (
        df[df["break_after"] & late]
        .groupby("date")["ny"]
        .min()
        .rename("stop")
        .apply(lambda t: t + pd.Timedelta(minutes=1))  # break starts after bar
    )
    prof = df.groupby("date")["cash"].sum().rename("cash_bars").to_frame()
    prof = prof.join(stops)
    return prof


def compare(symbol: str) -> pd.DataFrame:
    ny = new_york_bars(symbol)
    first, last = ny.min().date(), ny.max().date()
    weekdays = [d.date() for d in pd.bdate_range(first, last)]
    prof = daily_profile(ny).reindex(weekdays)
    prof.index.name = "date"
    prof["cash_bars"] = prof["cash_bars"].fillna(0).astype(int)

    years = range(first.year, last.year + 1)
    hols = {d: n for y in years for d, n in cal.holidays(y).items()}
    early = {d: n for y in years for d, n in cal.early_closes(y).items()}
    prof["calendar"] = [
        "holiday" if d in hols else "early_close" if d in early else "normal"
        for d in prof.index
    ]
    prof["calendar_name"] = [hols.get(d) or early.get(d, "") for d in prof.index]

    stop_min = prof["stop"].dt.hour * 60 + prof["stop"].dt.minute
    prof["data_says"] = "normal"
    prof.loc[stop_min < 15 * 60, "data_says"] = "stops_early"
    prof.loc[prof["cash_bars"] < MIN_CASH_BARS, "data_says"] = "no_cash_session"
    prof["symbol"] = symbol
    return prof.reset_index()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="*", default=list(config.MAIN_SYMBOLS))
    args = parser.parse_args()
    res = pd.concat([compare(s) for s in args.symbols], ignore_index=True)
    out = config.processed_dir() / "calendar"
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "calendar_check.csv", index=False)

    pd.set_option("display.width", 200, "display.max_rows", 400)
    print(pd.crosstab([res["symbol"], res["calendar"]], res["data_says"]))
    odd = res[
        ((res["calendar"] != "normal") & (res["data_says"] == "normal"))
        | ((res["calendar"] == "normal") & (res["data_says"] != "normal"))
    ]
    print(f"\nDisagreements: {len(odd)}")
    print(
        odd[
            [
                "symbol",
                "date",
                "calendar",
                "calendar_name",
                "data_says",
                "cash_bars",
                "stop",
            ]
        ].to_string(index=False)
    )
    print(f"\nReport written to {out}")


if __name__ == "__main__":
    main()
