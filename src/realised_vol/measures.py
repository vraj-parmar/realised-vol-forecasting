"""Stage 2: the daily table of realised measures, the input to the models.

Run with ``uv run python -m realised_vol.measures``. Reads the daily tables
(stage 1.7) and writes
``$CVP_DATA_DIR/processed/realised-vol-forecasting/measures/<symbol>.parquet``.

Decision D013 fixes the measures: Δ = 5 minutes.

Columns, one row per trading day (development and validation only; the daily
tables contain no holdout rows unless built with ``--include-holdout``):

- ``date``, ``split``, ``early_close``, ``target_ok``;
- ``rv``: **subsampled 5-minute RV** of the cash session (the cash measure for
  every model and target);
- ``rv5``: 5-minute RV on the single grid starting at 09:30;
- ``bv``, ``c``, ``j``: bipower variation and the continuous and jump parts, on
  that same single grid (so that RV and BV are comparable);
- ``rs_neg``, ``rs_pos``: realised semivariances on the same grid;
- ``r_overnight``, ``r_close_to_close``;
- ``tv``: total variance, ``rv + r_overnight**2``, the forecast target
  (note 2, section 2.9). Valid only where ``target_ok``.

With ``--include-holdout`` (stage 6 only) the holdout days are added and the
table is written to ``<symbol>_with_holdout.parquet``; the main file is left
unchanged.
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from realised_vol import config, daily
from realised_vol import estimators as est

DELTA = 5  # minutes, decision D013


def day_measures(r_1min: np.ndarray, r_5min: np.ndarray) -> dict[str, float]:
    """All measures for one day from its 1-minute and 5-minute returns."""
    r_1min = np.asarray(r_1min, dtype=float)
    r_5min = np.asarray(r_5min, dtype=float)
    rv5 = est.realised_variance(r_5min)
    bv = est.bipower_variation(r_5min)
    c, j = est.jump_split(rv5, bv)
    rs_neg, rs_pos = est.semivariances(r_5min)
    return {
        "rv": est.subsampled_rv(r_1min, DELTA),
        "rv5": rv5,
        "bv": bv,
        "c": c,
        "j": j,
        "rs_neg": rs_neg,
        "rs_pos": rs_pos,
    }


def build_measures(daily: pd.DataFrame) -> pd.DataFrame:
    rows = [
        day_measures(r1, r5)
        for r1, r5 in zip(daily["r_cash_1min"], daily["r_cash_5min"], strict=True)
    ]
    keep = [
        "date",
        "split",
        "early_close",
        "target_ok",
        "r_overnight",
        "r_close_to_close",
    ]
    out = pd.concat([daily[keep].reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    out["tv"] = out["rv"] + out["r_overnight"] ** 2
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="*", default=list(config.MAIN_SYMBOLS))
    parser.add_argument(
        "--include-holdout",
        action="store_true",
        help="stage 6 only: also compute the holdout days, into a separate file",
    )
    args = parser.parse_args()
    out = config.processed_dir() / "measures"
    out.mkdir(parents=True, exist_ok=True)
    for symbol in args.symbols:
        daily_table = daily.load_daily(symbol, args.include_holdout)
        m = build_measures(daily_table)
        name = f"{symbol}_with_holdout" if args.include_holdout else symbol
        m.to_parquet(out / f"{name}.parquet", index=False)
        ok = m[m["target_ok"]]
        missing = int(ok[["rv", "bv", "tv"]].isna().sum().sum())
        print(
            f"{symbol}: {len(m):,} days, {len(ok):,} with a valid target; "
            f"missing measures on valid days: {missing}"
        )
    print(f"Written to {out}")


if __name__ == "__main__":
    main()
