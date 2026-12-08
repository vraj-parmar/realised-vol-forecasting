"""Regular price grids built by previous-tick sampling.

Owner's code. Read ``docs/learning/data-4-sampling-grids.md`` first.

Conventions (all times are naive New York times):

- a one-minute bar labelled ``L`` covers ``L`` to ``L + 1 minute``; its close
  is known at its **end time**, ``L + 1 minute``;
- the price at grid time ``T`` is the close of the latest bar whose end time is
  at or before ``T`` (previous-tick); its **staleness** is ``T`` minus that end
  time, in minutes;
- the grid for a trading day runs from 09:30 to the cash close (16:00, or 13:00
  on early-close days) in steps of ``delta_minutes``, both ends included.

Run the tests with ``uv run pytest tests/test_grid.py``.
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

BAR_LENGTH = pd.Timedelta(minutes=1)


def grid_times(day: date, early_close: bool, delta_minutes: int) -> pd.DatetimeIndex:
    """Evenly spaced grid times for one trading day, open and close included.

    Raise ``ValueError`` if ``delta_minutes`` does not divide the session length
    exactly (the session is 390 minutes, or 210 on early-close days), so the
    last grid time always lands on the close.

    Hint: with ``from realised_vol import calendar as cal``,
    ``pd.Timestamp.combine(day, cal.CASH_OPEN)`` gives the open;
    ``pd.date_range`` with ``freq=f"{delta_minutes}min"`` does the rest.
    """
    raise NotImplementedError


def previous_tick(
    end_times: np.ndarray, closes: np.ndarray, at: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Previous-tick prices at the times ``at``.

    Parameters
    ----------
    end_times : sorted ``datetime64[ns]`` array of bar end times, no repeats.
    closes : the matching bar closes.
    at : ``datetime64[ns]`` array of grid times.

    Returns
    -------
    prices : float array, the close of the latest bar ending at or before each
        time; NaN where no bar has ended yet.
    staleness : float array, minutes between each time and that bar's end time;
        NaN where there is no price.

    Hint: ``np.searchsorted(end_times, at, side=...)`` finds, for every grid
    time at once, where it would slot into the sorted end times. Think about
    which ``side`` makes a bar ending exactly at ``T`` count, then subtract one.
    """
    raise NotImplementedError


def build_grid(
    bars: pd.DataFrame, days: pd.DataFrame, delta_minutes: int
) -> pd.DataFrame:
    """Grid prices for every trading day in ``days``.

    Parameters
    ----------
    bars : columns ``ny`` (naive New York bar label) and ``close``, one row per
        bar, labels unique. Raise ``ValueError`` if a label repeats.
    days : trading-day table from ``calendar.trading_days``, at least the
        columns ``date`` and ``early_close``.
    delta_minutes : grid spacing, for example 1, 5 or 10.

    Returns
    -------
    One row per grid point, columns ``date``, ``grid_time``, ``price`` and
    ``stale_minutes``, in time order.

    Hint: convert the labels to end times once, sort, then call
    ``previous_tick`` with every day's grid times together. pandas 3 stores
    times in microseconds by default; convert both arrays to the same unit
    (for example ``.to_numpy(dtype="datetime64[ns]")``) before comparing them.
    """
    raise NotImplementedError


def carried_forward(grid: pd.DataFrame) -> pd.DataFrame:
    """Per day: grid points carried forward (staleness > 0) and the oldest one.

    Returns columns ``date``, ``points``, ``carried`` and ``max_stale_minutes``.
    """
    raise NotImplementedError
