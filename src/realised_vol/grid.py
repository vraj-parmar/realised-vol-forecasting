"""Regular price grids built by previous-tick sampling.

Background: ``docs/learning/data-4-sampling-grids.md`` (section D4.7 walks
through this code).

Conventions (all times are naive New York times):

- a one-minute bar labelled ``L`` covers ``L`` to ``L + 1 minute``; its close
  is known at its **end time**, ``L + 1 minute``;
- the price at grid time ``T`` is the close of the latest bar whose end time is
  at or before ``T`` (previous-tick); its **staleness** is ``T`` minus that end
  time, in minutes;
- the grid for a trading day runs from 09:30 to the cash close (16:00, or 13:00
  on early-close days) in steps of ``delta_minutes``, both ends included.
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

from realised_vol import calendar as cal

BAR_LENGTH = pd.Timedelta(minutes=1)
ONE_MINUTE = np.timedelta64(1, "m")
NORMAL_SESSION_MINUTES = 390
EARLY_SESSION_MINUTES = 210


def _session_minutes(early_close: bool) -> int:
    return EARLY_SESSION_MINUTES if early_close else NORMAL_SESSION_MINUTES


def _check_delta(delta_minutes: int, early_close: bool) -> int:
    """Number of grid steps in the session; error if the spacing is uneven."""
    minutes = _session_minutes(early_close)
    if delta_minutes <= 0 or minutes % delta_minutes:
        raise ValueError(
            f"{delta_minutes}-minute steps do not divide a {minutes}-minute session"
        )
    return minutes // delta_minutes


def grid_times(day: date, early_close: bool, delta_minutes: int) -> pd.DatetimeIndex:
    """Evenly spaced grid times for one trading day, open and close included.

    Raises ``ValueError`` if ``delta_minutes`` does not divide the session length
    exactly (390 minutes, or 210 on early-close days), so the last grid time
    always lands on the close.
    """
    steps = _check_delta(delta_minutes, early_close)
    start = pd.Timestamp.combine(day, cal.CASH_OPEN)
    return pd.date_range(start, periods=steps + 1, freq=f"{delta_minutes}min")


def previous_tick(
    end_times: np.ndarray, closes: np.ndarray, at: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Previous-tick prices at the times ``at``.

    Parameters
    ----------
    end_times : sorted ``datetime64`` array of bar end times, no repeats.
    closes : the matching bar closes.
    at : ``datetime64`` array of grid times (same unit as ``end_times``).

    Returns
    -------
    prices : the close of the latest bar ending at or before each time; NaN
        where no bar has ended yet.
    staleness : minutes between each time and that bar's end time; NaN where
        there is no price.
    """
    # side="right": a bar ending exactly at T sorts before T, so it counts.
    # Subtracting one gives the index of the latest bar ending at or before T.
    idx = np.searchsorted(end_times, at, side="right") - 1
    found = idx >= 0

    prices = np.full(len(at), np.nan)
    staleness = np.full(len(at), np.nan)
    prices[found] = closes[idx[found]]
    staleness[found] = (at[found] - end_times[idx[found]]) / ONE_MINUTE
    return prices, staleness


def _all_grid_times(days: pd.DataFrame, delta_minutes: int) -> pd.DataFrame:
    """Every day's grid times in one table (date, grid_time), in time order."""
    parts = []
    for early in (False, True):
        subset = days[days["early_close"] == early]
        if subset.empty:
            continue
        steps = _check_delta(delta_minutes, early)
        offsets = pd.to_timedelta(np.arange(steps + 1) * delta_minutes, unit="min")
        opens = pd.to_datetime(
            [pd.Timestamp.combine(d, cal.CASH_OPEN) for d in subset["date"]]
        )
        # Outer sum: each open plus each offset, flattened day by day.
        times = (opens.to_numpy()[:, None] + offsets.to_numpy()[None, :]).ravel()
        parts.append(
            pd.DataFrame(
                {
                    "date": np.repeat(subset["date"].to_numpy(), steps + 1),
                    "grid_time": times,
                }
            )
        )
    out = pd.concat(parts, ignore_index=True)
    return out.sort_values("grid_time", kind="stable").reset_index(drop=True)


def build_grid(
    bars: pd.DataFrame, days: pd.DataFrame, delta_minutes: int
) -> pd.DataFrame:
    """Grid prices for every trading day in ``days``.

    Parameters
    ----------
    bars : columns ``ny`` (naive New York bar label) and ``close``, one row per
        bar. Raises ``ValueError`` if a label repeats.
    days : trading-day table from ``calendar.trading_days``, at least the
        columns ``date`` and ``early_close``.
    delta_minutes : grid spacing, for example 1, 5 or 10.

    Returns
    -------
    One row per grid point: ``date``, ``grid_time``, ``price`` and
    ``stale_minutes``, in time order.
    """
    if bars["ny"].duplicated().any():
        raise ValueError("bar labels repeat; remove duplicates before gridding")

    ordered = bars.sort_values("ny")
    end_times = (ordered["ny"] + BAR_LENGTH).to_numpy(dtype="datetime64[ns]")
    closes = ordered["close"].to_numpy(dtype=float)

    grid = _all_grid_times(days, delta_minutes)
    at = grid["grid_time"].to_numpy(dtype="datetime64[ns]")
    grid["price"], grid["stale_minutes"] = previous_tick(end_times, closes, at)
    return grid


def carried_forward(grid: pd.DataFrame) -> pd.DataFrame:
    """Per day: grid points carried forward (staleness > 0) and the oldest one.

    Returns columns ``date``, ``points``, ``carried`` and ``max_stale_minutes``.
    """
    stale = grid["stale_minutes"]
    return (
        grid.assign(carried=stale > 0)
        .groupby("date")
        .agg(
            points=("stale_minutes", "size"),
            carried=("carried", "sum"),
            max_stale_minutes=("stale_minutes", "max"),
        )
        .reset_index()
    )
