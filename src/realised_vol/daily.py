"""Stage 1.7: one daily table per symbol, the input to every later stage.

Run with ``uv run python -m realised_vol.daily``. Reads the grids (stage 1.5)
and the coverage table (stage 1.4), and writes
``$CVP_DATA_DIR/processed/realised-vol-forecasting/daily/<symbol>.parquet``.

One row per trading day, with:

- ``date``, ``split``, ``usable`` (rule R3, D008), ``early_close`` (D007);
- ``open_price`` (09:30) and ``close_price`` (16:00 or 13:00), from the grid;
- ``r_cash_1min``, ``r_cash_5min``, ``r_cash_10min``: lists of the day's
  cash-session log returns on each grid (390, 78 and 39 on a normal day);
- ``carried_1min`` and so on: grid points carried forward that day;
- ``r_overnight``: log price at 09:30 minus log price at the previous trading
  day's close;
- ``overnight_ok``: the previous day's close price is fresh (no more than 5
  minutes old) and today's open price is fresh, so ``r_overnight`` is sound;
- ``r_close_to_close``: log close minus the previous trading day's log close;
- ``target_ok``: ``usable`` and ``overnight_ok`` together; only these days
  count as forecast targets (decision D011).

**Holdout.** By default the table stops at the end of the validation split
(2023-12-31): holdout returns are not computed until stage 6. Passing
``--include-holdout`` writes the holdout rows to a separate file; it is to be
used once, after the method is frozen.
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from realised_vol import config, coverage

DELTAS = (1, 5, 10)


def day_returns(grid: pd.DataFrame) -> pd.DataFrame:
    """Per day from one grid: the list of log returns, open, close, carried."""
    g = grid.sort_values("grid_time")
    logp = np.log(g["price"].to_numpy())
    dates = g["date"].to_numpy()
    rows = []
    # Days are contiguous blocks in time order; split at each change of date.
    starts = np.flatnonzero(np.r_[True, dates[1:] != dates[:-1]])
    ends = np.r_[starts[1:], len(dates)]
    stale = g["stale_minutes"].to_numpy()
    for s, e in zip(starts, ends, strict=True):
        lp = logp[s:e]
        rows.append(
            {
                "date": dates[s],
                "open_price": float(np.exp(lp[0])),
                "close_price": float(np.exp(lp[-1])),
                "returns": np.diff(lp),
                "carried": int((stale[s:e] > 0).sum()),
            }
        )
    return pd.DataFrame(rows)


def build_daily(grids: dict[int, pd.DataFrame], cov: pd.DataFrame) -> pd.DataFrame:
    """Combine the grids for one symbol with its coverage rows."""
    base = None
    wanted = set(cov["date"])
    for delta, grid in grids.items():
        # Only the days in ``cov`` are used, so no other day's returns are
        # ever computed (this keeps holdout returns untouched by default).
        d = day_returns(grid[grid["date"].isin(wanted)])
        d = d.rename(
            columns={"returns": f"r_cash_{delta}min", "carried": f"carried_{delta}min"}
        )
        if base is None:
            base = d
        else:
            base = base.merge(
                d.drop(columns=["open_price", "close_price"]), on="date", how="outer"
            )

    cols = ["date", "split", "usable", "early_close", "open_stale", "close_stale"]
    daily = cov[cols].merge(base, on="date", how="inner")
    daily = daily.sort_values("date").reset_index(drop=True)

    prev_close = daily["close_price"].shift(1)
    prev_close_stale = daily["close_stale"].shift(1)
    daily["r_overnight"] = np.log(daily["open_price"]) - np.log(prev_close)
    daily["r_close_to_close"] = np.log(daily["close_price"]) - np.log(prev_close)
    daily["overnight_ok"] = (
        (prev_close_stale <= coverage.MAX_END_STALENESS)
        & (daily["open_stale"] <= coverage.MAX_END_STALENESS)
    ).fillna(False)
    # Decision D011: the day's total-variance target is valid only if both hold.
    daily["target_ok"] = daily["usable"] & daily["overnight_ok"]
    return daily.drop(columns=["open_stale", "close_stale"])


def identity_error(daily: pd.DataFrame, delta: int) -> pd.Series:
    """Overnight + sum of cash returns - close-to-close; zero if consistent."""
    cash = daily[f"r_cash_{delta}min"].map(np.sum)
    return daily["r_overnight"] + cash - daily["r_close_to_close"]


def load_daily(
    symbol: str, include_holdout: bool = False, columns: list[str] | None = None
) -> pd.DataFrame:
    """The daily table, with the holdout rows appended only when asked for."""
    folder = config.processed_dir() / "daily"
    parts = [pd.read_parquet(folder / f"{symbol}.parquet", columns=columns)]
    if include_holdout:
        path = folder / f"{symbol}_holdout.parquet"
        if not path.exists():
            raise FileNotFoundError(
                f"{path} is missing: run `daily --include-holdout` first (stage 6)"
            )
        parts.append(pd.read_parquet(path, columns=columns))
    out = pd.concat(parts, ignore_index=True)
    return out.sort_values("date").reset_index(drop=True)


def _load_grids(symbol: str) -> dict[int, pd.DataFrame]:
    folder = config.processed_dir() / "grids"
    out = {}
    for delta in DELTAS:
        g = pd.read_parquet(folder / f"{symbol}_{delta}min.parquet")
        g["date"] = pd.to_datetime(g["date"]).dt.date
        out[delta] = g
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="*", default=list(config.MAIN_SYMBOLS))
    parser.add_argument("--include-holdout", action="store_true")
    args = parser.parse_args()

    cov_all = pd.read_csv(config.processed_dir() / "coverage" / "day_coverage.csv")
    cov_all["date"] = pd.to_datetime(cov_all["date"]).dt.date
    out = config.processed_dir() / "daily"
    out.mkdir(parents=True, exist_ok=True)

    for symbol in args.symbols:
        cov = cov_all[(cov_all["symbol"] == symbol) & cov_all["split"].notna()]
        if not args.include_holdout:
            # Holdout days are left out before anything is computed.
            cov = cov[cov["split"] != config.HOLDOUT.name]
        grids = _load_grids(symbol)
        daily = build_daily(grids, cov)
        is_holdout = daily["split"] == config.HOLDOUT.name

        main_part = daily[~is_holdout]
        main_part.to_parquet(out / f"{symbol}.parquet", index=False)
        worst = max(identity_error(main_part, d).abs().max() for d in DELTAS)
        print(
            f"{symbol}: {len(main_part):,} days to {main_part['date'].max()}, "
            f"usable {int(main_part['usable'].sum()):,}, "
            f"overnight_ok {int(main_part['overnight_ok'].sum()):,}, "
            f"largest identity error {worst:.2e}"
        )
        if args.include_holdout:
            # The first holdout overnight return uses the last validation close,
            # which is why the table is built on all splits in this mode.
            daily[is_holdout].to_parquet(out / f"{symbol}_holdout.parquet", index=False)
            print(f"{symbol}: holdout rows written ({int(is_holdout.sum())} days)")
    print(f"Written to {out}")


if __name__ == "__main__":
    main()
