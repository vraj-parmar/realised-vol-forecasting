"""Stage 1.6: what the tick samples say about the minute bars.

For each of the six tick months per symbol:

1. **Bar labels and price side.** Rebuild one-minute bars from the ticks and
   compare them with the minute files, labelling each rebuilt bar by the minute
   it starts or the minute it ends, and building it from bid, ask or mid
   prices. The combination that matches tells how the files were made.
2. **Bid against mid.** On usable days, compute cash-session realised variance
   (sum of squared log returns) from previous-tick grids of bid prices and of
   mid prices (halfway between bid and ask), at 1, 5 and 10 minutes. The ratio
   bid / mid shows how much noise quoting on one side adds.

The realised variance here is a plain sum of squares for a data check only;
the project's estimators are written in stage 2.

Run with ``uv run python -m realised_vol.tick_check``. Uses only the tick
months (2012-03, 2015-07, 2018-10, 2020-03, 2022-01, 2023-10); none falls in
the holdout.
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from realised_vol import bars, clock, config, grid, raw

DELTAS = (1, 5, 10)


def load_ticks(path) -> pd.DataFrame:
    """Ticks with New York times, exact duplicates removed, in time order."""
    t = raw.read_tick(path).query("parse_ok")
    ny = clock.utc_to_new_york(clock.file_to_utc(t["ts_file"])).dt.tz_localize(None)
    t = t.assign(ny=ny).dropna(subset=["ny"])
    t = t.drop_duplicates(subset=["ny", "bid", "ask"])
    t = t.sort_values("ny", kind="stable").reset_index(drop=True)
    return t.assign(mid=(t["bid"] + t["ask"]) / 2)


def label_and_side_check(ticks: pd.DataFrame, m1: pd.DataFrame) -> dict:
    """Share of rebuilt bars whose open, high, low and close all match."""
    m1 = m1.set_index("ny")[["open", "high", "low", "close"]]
    out = {}
    start = ticks["ny"].dt.floor("min")
    for label, key in (("start", start), ("end", start + pd.Timedelta(minutes=1))):
        for side in ("bid", "ask", "mid"):
            rebuilt = ticks.groupby(key)[side].agg(
                open="first", high="max", low="min", close="last"
            )
            both = rebuilt.join(m1.add_suffix("_file"), how="inner")
            match = np.ones(len(both), dtype=bool)
            for col in ("open", "high", "low", "close"):
                match &= np.isclose(both[col], both[f"{col}_file"])
            out[f"{label}_{side}"] = round(float(match.mean()), 4)
    out["rebuilt_bars"] = int(start.nunique())
    return out


def _sum_sq_returns(g: pd.DataFrame) -> pd.Series:
    """Per day: sum of squared log returns between neighbouring grid prices."""
    r = np.log(g["price"]).groupby(g["date"]).diff()
    return (r**2).groupby(g["date"]).sum()


def bid_mid_rv(ticks: pd.DataFrame, days: pd.DataFrame) -> pd.DataFrame:
    """Realised variance from bid and mid tick grids, per usable day and delta.

    A tick's price is known at its own timestamp, so the tick times serve as
    the "end times" for previous-tick sampling.
    """
    times = ticks["ny"].to_numpy(dtype="datetime64[ns]")
    rows = []
    for delta in DELTAS:
        g = grid._all_grid_times(days, delta)  # noqa: SLF001 (same package)
        at = g["grid_time"].to_numpy(dtype="datetime64[ns]")
        out = {}
        for side in ("bid", "mid"):
            prices, _ = grid.previous_tick(times, ticks[side].to_numpy(), at)
            out[side] = _sum_sq_returns(g.assign(price=prices))
        df = pd.DataFrame(out).assign(delta_minutes=delta)
        rows.append(df.rename_axis("date").reset_index())
    return pd.concat(rows, ignore_index=True)


def cash_spread(ticks: pd.DataFrame, days: pd.DataFrame) -> float:
    """Median ask minus bid during the cash session on the given days."""
    t = ticks[ticks["ny"].dt.date.isin(set(days["date"]))]
    minutes = t["ny"].dt.hour * 60 + t["ny"].dt.minute
    t = t[minutes.between(9 * 60 + 30, 16 * 60 - 1)]
    return float((t["ask"] - t["bid"]).median())


def run(symbol: str, coverage: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    m1, _ = bars.load_bars(symbol)
    usable = coverage[(coverage["symbol"] == symbol) & coverage["usable"]]
    checks, rv = [], []
    for path in raw.list_files(symbol, "tick"):
        month = path.stem[-6:]
        ticks = load_ticks(path)
        lo, hi = ticks["ny"].min(), ticks["ny"].max()
        m1_month = m1[(m1["ny"] >= lo.floor("min")) & (m1["ny"] <= hi)]
        info = {"symbol": symbol, "month": month, "ticks": len(ticks)}
        info.update(label_and_side_check(ticks, m1_month))

        in_month = pd.to_datetime(usable["date"]).dt.strftime("%Y%m") == month
        days = usable[in_month.to_numpy()]
        info["usable_days"] = len(days)
        info["median_cash_spread"] = cash_spread(ticks, days)
        checks.append(info)
        rv.append(bid_mid_rv(ticks, days).assign(symbol=symbol, month=month))
    return pd.DataFrame(checks), pd.concat(rv, ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="*", default=list(config.MAIN_SYMBOLS))
    args = parser.parse_args()
    coverage = pd.read_csv(config.processed_dir() / "coverage" / "day_coverage.csv")
    coverage["date"] = pd.to_datetime(coverage["date"]).dt.date

    results = [run(s, coverage) for s in args.symbols]
    checks = pd.concat([c for c, _ in results], ignore_index=True)
    rv = pd.concat([r for _, r in results], ignore_index=True)
    rv["ratio"] = rv["bid"] / rv["mid"]

    out = config.processed_dir() / "ticks"
    out.mkdir(parents=True, exist_ok=True)
    checks.to_csv(out / "bar_checks.csv", index=False)
    rv.to_csv(out / "bid_mid_rv.csv", index=False)

    pd.set_option("display.width", 220, "display.max_columns", 30)
    print(checks.to_string(index=False))
    ratios = rv.pivot_table(
        index=["symbol", "month"],
        columns="delta_minutes",
        values="ratio",
        aggfunc="median",
    )
    print("\nMedian daily ratio of bid RV to mid RV:")
    print(ratios.round(3).to_string())
    print(f"\nWritten to {out}")


if __name__ == "__main__":
    main()
