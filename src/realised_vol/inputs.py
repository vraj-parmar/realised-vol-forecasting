"""Model inputs and targets, exactly as fixed in the pre-registration (§2–3).

One row per trading day, in time order. Nothing here looks forward except the
targets, which are labelled by their forecast origin and are only ever used as
the left-hand side of a fit once fully known (the harness enforces that).

Series (all in squared decimal log returns):

- ``tv``: total variance, RV + ON² (column ``tv`` of the measures table);
- ``c``: TV − J (continuous part, including the overnight move);
- ``j``: the jump part, max(RV5 − BV, 0);
- ``rs_neg``, ``rs_pos``: semivariances scaled by RV / RV5, with ON² added to
  the side of its sign, so that they add up to TV;
- ``valid``: the day's TV is a valid target (``target_ok``, D011).

HAR terms for a series X at origin t (§3):

- daily: X_t if day t is valid, else the most recent valid value among
  t−4, …, t;
- weekly: mean over the valid days among t−4, …, t, needing at least 3;
- monthly: mean over the valid days among t−21, …, t, needing at least 15.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from realised_vol import config

WEEK, MONTH = 5, 22
MIN_WEEK, MIN_MONTH = 3, 15
HORIZONS = (1, 5, 22)
SERIES = ("tv", "c", "j", "rs_neg", "rs_pos")


def load_measures(symbol: str, include_holdout: bool = False) -> pd.DataFrame:
    name = f"{symbol}_with_holdout" if include_holdout else symbol
    path = config.processed_dir() / "measures" / f"{name}.parquet"
    m = pd.read_parquet(path)
    return m.sort_values("date").reset_index(drop=True)


def daily_series(m: pd.DataFrame) -> pd.DataFrame:
    """The five daily series and the validity flag, from a measures table."""
    on2 = m["r_overnight"] ** 2
    scale = m["rv"] / m["rv5"]
    neg_on = (m["r_overnight"] < 0).astype(float)
    out = pd.DataFrame(
        {
            "date": m["date"],
            "split": m["split"],
            "valid": m["target_ok"].astype(bool),
            "tv": m["tv"],
            "j": m["j"],
            "c": m["tv"] - m["j"],
            "rs_neg": m["rs_neg"] * scale + on2 * neg_on,
            "rs_pos": m["rs_pos"] * scale + on2 * (1 - neg_on),
            "r": m["r_close_to_close"],
        }
    )
    # Values on invalid days are never used; blank them so a bug cannot use them.
    for col in SERIES:
        out.loc[~out["valid"], col] = np.nan
    return out


def har_terms(x: pd.Series, valid: pd.Series) -> pd.DataFrame:
    """Daily, weekly and monthly terms of one series at every origin (§3)."""
    xv = x.where(valid)
    daily = xv.ffill(limit=WEEK - 1)  # most recent valid value within t-4..t
    weekly = xv.rolling(WEEK, min_periods=MIN_WEEK).mean()
    monthly = xv.rolling(MONTH, min_periods=MIN_MONTH).mean()
    return pd.DataFrame({"d": daily, "w": weekly, "m": monthly})


def targets(tv: pd.Series, valid: pd.Series, h: int) -> pd.Series:
    """y_{t,h} = TV_{t+1} + ... + TV_{t+h}; NaN unless all h days are valid."""
    v = tv.where(valid)
    # Sum of the next h values: reverse, rolling sum, reverse back, shift by 1.
    fwd = v[::-1].rolling(h, min_periods=h).sum()[::-1].shift(-1)
    return fwd


def build_inputs(m: pd.DataFrame) -> pd.DataFrame:
    """All HAR terms and targets in one wide table, one row per trading day."""
    s = daily_series(m)
    cols = {
        "date": s["date"],
        "split": s["split"],
        "valid": s["valid"],
        "r": s["r"],
        "tv": s["tv"],
    }
    for name in SERIES:
        terms = har_terms(s[name], s["valid"])
        for k in ("d", "w", "m"):
            cols[f"{name}_{k}"] = terms[k]
    for h in HORIZONS:
        cols[f"y{h}"] = targets(s["tv"], s["valid"], h)
    out = pd.DataFrame(cols)
    tv_terms = out[["tv_d", "tv_w", "tv_m"]]
    out["origin_ok"] = tv_terms.notna().all(axis=1)
    return out
