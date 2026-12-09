"""Forecasts from the non-HAR models, M1–M5 (pre-registration §4).

Each function returns, for every trading day t (the forecast origin), the
forecast of the sum of total variance over the next h days, made with
information available at the close of day t only. Forecasts are in squared
decimal log returns, the units of ``inputs.build_inputs``.

- M1 random walk: h × the daily TV term.
- M2 rolling mean: h × the monthly TV term.
- M3 EWMA (λ = 0.94) on close-to-close returns of all trading days, started at
  the mean of the first 22 squared returns: h × σ²_{t+1}.
- M4 GARCH(1,1) and M5 GJR-GARCH(1,1,1): zero mean, normal quasi-likelihood,
  on 100 × the close-to-close returns, fitted with ``arch`` on all returns up to
  each month end once at least 500 are available. Between month ends the
  parameters are fixed and the variance recursion is updated daily. The
  forecast is the sum of the 1- to h-step forecasts, divided by 10⁴.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from arch import arch_model

LAMBDA = 0.94
EWMA_START = 22
GARCH_MIN_OBS = 500
SCALE = 100.0  # returns in %, for numerical stability


def random_walk(inp: pd.DataFrame, h: int) -> pd.Series:
    return h * inp["tv_d"]


def rolling_mean(inp: pd.DataFrame, h: int) -> pd.Series:
    return h * inp["tv_m"]


def ewma(r: pd.Series, h: int) -> pd.Series:
    """h × σ²_{t+1}, with σ²_{t+1} = λσ²_t + (1−λ)r_t² (σ² in decimal²)."""
    x = r.to_numpy(dtype=float)
    out = np.full(len(x), np.nan)
    first = int(np.flatnonzero(~np.isnan(x))[0])  # day 0 has no return
    start = first + EWMA_START
    sigma2 = np.mean(x[first:start] ** 2)  # variance for day `start`
    for t in range(start, len(x)):
        sigma2 = LAMBDA * sigma2 + (1 - LAMBDA) * x[t] ** 2  # now σ²_{t+1}
        out[t] = h * sigma2
    return pd.Series(out, index=r.index)


def _month_ends(dates: pd.Series) -> np.ndarray:
    """Positions of the last trading day of each month."""
    d = pd.to_datetime(dates)
    key = d.dt.year * 12 + d.dt.month
    return np.flatnonzero(key.to_numpy() != key.shift(-1).to_numpy())


def _fit(y: np.ndarray, asymmetric: bool) -> dict[str, float]:
    model = arch_model(
        y, mean="Zero", vol="GARCH", p=1, o=int(asymmetric), q=1, dist="normal"
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # convergence chatter; checked below
        res = model.fit(disp="off")
    p = res.params
    return {
        "omega": float(p["omega"]),
        "alpha": float(p["alpha[1]"]),
        "gamma": float(p.get("gamma[1]", 0.0)),
        "beta": float(p["beta[1]"]),
        "sigma2_last": float(res.conditional_volatility[-1] ** 2),
        "converged": res.convergence_flag == 0,
    }


def garch_forecasts(
    r: pd.Series, dates: pd.Series, horizons: tuple[int, ...], asymmetric: bool
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Forecasts for every origin and horizon, plus the table of month-end fits.

    Returns (forecasts with one column per horizon, fits). Fits use returns up
    to and including the month-end day, so they serve origins from that close.
    """
    y = SCALE * r.to_numpy(dtype=float)
    first = int(np.flatnonzero(~np.isnan(y))[0])
    ends = [e for e in _month_ends(dates) if e - first + 1 >= GARCH_MIN_OBS]

    out = {h: np.full(len(y), np.nan) for h in horizons}
    fits = []
    for k, end in enumerate(ends):
        prm = _fit(y[first : end + 1], asymmetric)
        fits.append({"fit_end": dates.iloc[end], **prm})
        om, a, g, b = prm["omega"], prm["alpha"], prm["gamma"], prm["beta"]
        phi = a + g / 2 + b
        long_run = om / (1 - phi) if phi < 1 else np.nan
        sigma2 = prm["sigma2_last"]  # σ²_t for t = end
        # This fit serves origins from its month end up to the day before the
        # next month end, whose own fit then takes over.
        stop = ends[k + 1] if k + 1 < len(ends) else len(y)
        for t in range(end, stop):
            if t > end:
                e = y[t - 1]
                sigma2 = om + (a + g * (e < 0)) * e * e + b * sigma2  # σ²_t
            e = y[t]
            next_var = om + (a + g * (e < 0)) * e * e + b * sigma2  # σ²_{t+1}
            for h in horizons:
                if np.isnan(long_run):
                    path = np.full(h, next_var)
                else:
                    steps = phi ** np.arange(h)
                    path = long_run + steps * (next_var - long_run)
                out[h][t] = path.sum() / SCALE**2
    forecasts = pd.DataFrame({f"h{h}": v for h, v in out.items()}, index=r.index)
    return forecasts, pd.DataFrame(fits)
