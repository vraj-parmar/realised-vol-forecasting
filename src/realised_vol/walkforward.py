"""Walk-forward forecasting harness (pre-registration §3–4).

For every forecast origin t in the requested split, every model and every
horizon h, make the forecast that would have been made at the close of day t:

- HAR models (M6–M9) are refitted at each origin on all earlier origins s with
  s + h ≤ t (their targets are fully known by t), valid inputs and a valid
  target, once there are at least 500 such rows;
- GARCH models (M4, M5) use the latest month-end fit (``models.py``);
- if the HAR inputs cannot be formed at t, **no** model forecasts from t;
- a non-positive forecast is replaced by h × the smallest valid TV up to t
  (``floored`` = True).

Run with ``uv run python -m realised_vol.walkforward --split development``.
Writes ``processed/.../forecasts/<symbol>_<split>.parquet`` (one row per
origin, horizon and model, with the target) and the GARCH fits. The
validation split is the single pre-registered comparison: running it is logged
in ``docs/experiment-log.md``.
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from realised_vol import config, har, inputs, models

HAR_SPECS: dict[str, tuple[list[str], bool]] = {
    "M6": (["tv_d", "tv_w", "tv_m"], False),
    "M7": (["tv_d", "tv_w", "tv_m"], True),
    "M8": (["c_d", "c_w", "c_m", "j_d", "j_w", "j_m"], False),
    "M9": (["rs_neg_d", "rs_pos_d", "tv_w", "tv_m"], False),
}
MODELS = ("M1", "M2", "M3", "M4", "M5", *HAR_SPECS)
MIN_ROWS = 500


def har_path(
    inp: pd.DataFrame,
    origins: np.ndarray,
    h: int,
    columns: list[str],
    log: bool,
    min_rows: int = MIN_ROWS,
) -> np.ndarray:
    """HAR forecasts at the given origin positions, refitted at each one."""
    X_all = inp[columns].to_numpy(dtype=float)
    y_all = inp[f"y{h}"].to_numpy(dtype=float)
    row_ok = ~np.isnan(X_all).any(axis=1) & ~np.isnan(y_all)
    if log:
        row_ok &= (X_all > 0).all(axis=1) & (y_all > 0)
    out = np.full(len(origins), np.nan)
    for i, t in enumerate(origins):
        x_now = X_all[t]
        if np.isnan(x_now).any() or (log and (x_now <= 0).any()):
            continue
        train = row_ok.copy()
        train[t - h + 1 :] = False  # only origins s with s + h <= t
        if train.sum() < min_rows:
            continue
        out[i] = har.har_forecast(X_all[train], y_all[train], x_now, log)
    return out


def forecast_table(
    inp: pd.DataFrame,
    origins: np.ndarray,
    garch: dict[str, pd.DataFrame],
    model_list: tuple[str, ...] = MODELS,
    min_rows: int = MIN_ROWS,
) -> pd.DataFrame:
    """Long table: one row per origin, horizon and model."""
    tv = inp["tv"].where(inp["valid"])
    min_tv = tv.cummin().to_numpy()  # smallest valid TV up to each day
    rows = []
    for h in inputs.HORIZONS:
        fc: dict[str, np.ndarray] = {}
        if "M1" in model_list:
            fc["M1"] = models.random_walk(inp, h).to_numpy()[origins]
        if "M2" in model_list:
            fc["M2"] = models.rolling_mean(inp, h).to_numpy()[origins]
        if "M3" in model_list:
            fc["M3"] = models.ewma(inp["r"], h).to_numpy()[origins]
        for m in ("M4", "M5"):
            if m in model_list:
                fc[m] = garch[m][f"h{h}"].to_numpy()[origins]
        for m, (cols, log) in HAR_SPECS.items():
            if m in model_list:
                fc[m] = har_path(inp, origins, h, cols, log, min_rows)

        ok = inp["origin_ok"].to_numpy()[origins]
        target = inp[f"y{h}"].to_numpy()[origins]
        for m, f in fc.items():
            f = np.where(ok, f, np.nan)
            floored = f <= 0
            f = np.where(floored, h * min_tv[origins], f)
            rows.append(
                pd.DataFrame(
                    {
                        "date": inp["date"].to_numpy()[origins],
                        "split": inp["split"].to_numpy()[origins],
                        "h": h,
                        "model": m,
                        "forecast": f,
                        "floored": floored,
                        "target": target,
                    }
                )
            )
    return pd.concat(rows, ignore_index=True)


def run(symbol: str, split: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    # The holdout run (stage 6) reads the table that includes the holdout days;
    # everything else reads development and validation only.
    m = inputs.load_measures(symbol, include_holdout=split == "holdout")
    inp = inputs.build_inputs(m)
    garch, fits = {}, []
    for m, asym in (("M4", False), ("M5", True)):
        fc, f = models.garch_forecasts(inp["r"], inp["date"], inputs.HORIZONS, asym)
        garch[m] = fc
        fits.append(f.assign(model=m))
    origins = np.flatnonzero((inp["split"] == split).to_numpy())
    table = forecast_table(inp, origins, garch)
    return table, pd.concat(fits, ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--split", required=True, choices=["development", "validation", "holdout"]
    )
    parser.add_argument("symbols", nargs="*", default=list(config.MAIN_SYMBOLS))
    args = parser.parse_args()
    out = config.processed_dir() / "forecasts"
    out.mkdir(parents=True, exist_ok=True)
    for symbol in args.symbols:
        table, fits = run(symbol, args.split)
        table.to_parquet(out / f"{symbol}_{args.split}.parquet", index=False)
        fits.to_csv(out / f"{symbol}_garch_fits.csv", index=False)
        n = table.pivot_table(
            index="h", columns="model", values="forecast", aggfunc="count"
        )
        print(f"{symbol} {args.split}: forecasts per horizon and model\n{n}")
    print(f"Written to {out}")


if __name__ == "__main__":
    main()
