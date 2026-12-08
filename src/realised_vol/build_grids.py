"""Stage 1.5: build the 1-, 5- and 10-minute grids for every trading day.

Run with ``uv run python -m realised_vol.build_grids``. Writes, under
``$CVP_DATA_DIR/processed/realised-vol-forecasting/grids/``:

- ``<symbol>_<delta>min.parquet``: one row per grid point (``date``,
  ``grid_time``, ``price``, ``stale_minutes``), for every trading day, usable
  or not;
- ``carried_forward.csv``: per symbol, spacing and day, the number of grid
  points carried forward and the oldest one, with the usable flag;
- ``load_report.csv``: what the bar loader removed.

Only prices and their timing are produced here; no returns.
"""

from __future__ import annotations

import argparse

import pandas as pd

from realised_vol import bars, config, grid

DELTAS = (1, 5, 10)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="*", default=list(config.MAIN_SYMBOLS))
    args = parser.parse_args()

    out = config.processed_dir() / "grids"
    out.mkdir(parents=True, exist_ok=True)
    coverage = pd.read_csv(
        config.processed_dir() / "coverage" / "day_coverage.csv",
        parse_dates=["date"],
    )
    coverage["date"] = coverage["date"].dt.date

    reports, carried = [], []
    for symbol in args.symbols:
        loaded, report = bars.load_bars(symbol)
        reports.append(report.as_dict())
        days = coverage[coverage["symbol"] == symbol]
        for delta in DELTAS:
            g = grid.build_grid(loaded[["ny", "close"]], days, delta)
            g.to_parquet(out / f"{symbol}_{delta}min.parquet", index=False)
            cf = grid.carried_forward(g).merge(
                days[["date", "usable", "split"]], on="date"
            )
            carried.append(cf.assign(symbol=symbol, delta_minutes=delta))
            print(f"{symbol} {delta:>2} min: {len(g):,} grid points")

    pd.DataFrame(reports).to_csv(out / "load_report.csv", index=False)
    carried = pd.concat(carried, ignore_index=True)
    carried.to_csv(out / "carried_forward.csv", index=False)

    usable = carried[carried["usable"]]
    summary = usable.groupby(["symbol", "delta_minutes", "split"]).agg(
        days=("date", "size"),
        share_points_carried=("carried", "sum"),
        points=("points", "sum"),
        max_stale=("max_stale_minutes", "max"),
    )
    summary["share_points_carried"] = (
        summary["share_points_carried"] / summary["points"]
    ).round(4)
    pd.set_option("display.width", 200)
    print("\nUsable days only:")
    print(summary.drop(columns="points").to_string())
    print(f"\nWritten to {out}")


if __name__ == "__main__":
    main()
