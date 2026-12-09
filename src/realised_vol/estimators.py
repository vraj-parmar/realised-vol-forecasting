"""Realised measures of one day's variance.

Background: ``docs/learning/02-realised-measures.md`` (section 2.13 walks
through this code).

Every function works on **one day**: a 1-D NumPy array of that day's
cash-session log returns, in time order (for example one entry of the daily
table's ``r_cash_5min`` column). Returns are in decimals (0.001 = 0.1%), so
the measures are in squared decimals (0.0001 = a 1% daily volatility).

Conventions:

- an empty array gives NaN (no information), not 0;
- a NaN anywhere in the input gives NaN (it should never happen, because the
  grids have no missing prices, but it must not be hidden).
"""

from __future__ import annotations

import numpy as np

MU1 = np.sqrt(2 / np.pi)  # E|Z| for a standard normal Z, about 0.798


def _as_returns(r: np.ndarray) -> np.ndarray:
    """One day's returns as a 1-D float array."""
    r = np.asarray(r, dtype=float)
    if r.ndim != 1:
        raise ValueError("expected one day's returns as a 1-D array")
    return r


def realised_variance(r: np.ndarray) -> float:
    """RV: the sum of squared returns (note 2, section 2.2)."""
    r = _as_returns(r)
    if r.size == 0:
        return np.nan
    return float(np.sum(r**2))  # a NaN in r makes the sum NaN


def bipower_variation(r: np.ndarray) -> float:
    """BV: (pi / 2) times the sum of |r_i| |r_(i-1)| for i = 2..M (section 2.4).

    Fewer than two returns: NaN (there is no neighbouring pair).
    """
    r = _as_returns(r)
    if r.size < 2:
        return np.nan
    a = np.abs(r)
    # a[1:] * a[:-1] pairs each return with the one before it.
    return float(MU1**-2 * np.sum(a[1:] * a[:-1]))


def jump_split(rv: float, bv: float) -> tuple[float, float]:
    """Continuous and jump parts: ``(C, J)`` with J = max(RV - BV, 0), C = RV - J.

    If either input is NaN, both outputs are NaN.
    """
    if np.isnan(rv) or np.isnan(bv):
        return np.nan, np.nan
    jump = max(rv - bv, 0.0)
    return rv - jump, jump


def semivariances(r: np.ndarray) -> tuple[float, float]:
    """Realised semivariances ``(RS_minus, RS_plus)`` (section 2.5).

    RS_minus sums the squares of negative returns, RS_plus of positive ones; a
    return of exactly zero adds to neither, so the two always add up to RV.
    """
    r = _as_returns(r)
    if r.size == 0 or np.isnan(r).any():
        return np.nan, np.nan
    squares = r**2
    return float(np.sum(squares[r < 0])), float(np.sum(squares[r > 0]))


def aggregate_returns(r_1min: np.ndarray, delta: int, offset: int = 0) -> np.ndarray:
    """Coarser returns from one-minute returns, by adding up consecutive blocks.

    Log returns add up (note 1), so the return over ``delta`` minutes is the sum
    of the ``delta`` one-minute returns inside it.

    The blocks are cut at minutes ``offset``, ``offset + delta``,
    ``offset + 2 * delta``, ... (counted from the open), and the session is
    always covered from the open to the close:

    - ``offset = 0``: blocks ``[0, delta)``, ``[delta, 2 * delta)``, ...; if
      ``delta`` does not divide the session, the last block is shorter;
    - ``offset > 0``: a first, shorter block ``[0, offset)``, then full blocks
      from ``offset``, then whatever is left at the end.

    So the output always sums to the same total as ``r_1min``. Raises
    ``ValueError`` unless ``1 <= delta`` and ``0 <= offset < delta``.

    Example (six one-minute returns 1, 2, 3, 4, 5, 6; delta 3):

    - offset 0: blocks [1+2+3, 4+5+6] = [6, 15]
    - offset 1: blocks [1, 2+3+4, 5+6] = [1, 9, 11]
    - offset 2: blocks [1+2, 3+4+5, 6] = [3, 12, 6]
    """
    if delta < 1 or not 0 <= offset < delta:
        raise ValueError("need delta >= 1 and 0 <= offset < delta")
    r = _as_returns(r_1min)
    n = r.size
    if n == 0:
        return r
    # Block starts: 0, then offset, offset + delta, ... (offset 0 starts at delta).
    first_cut = offset if offset > 0 else delta
    starts = np.concatenate(([0], np.arange(first_cut, n, delta)))
    # np.add.reduceat sums r[starts[i]:starts[i + 1]], and the last block to the end.
    return np.add.reduceat(r, starts)


def subsampled_rv(r_1min: np.ndarray, delta: int) -> float:
    """Subsampled RV: the average of RV over all ``delta`` offset grids (2.7).

    For offsets 0, 1, ..., ``delta - 1``, aggregate the one-minute returns with
    ``aggregate_returns`` and take RV; return the average of those ``delta``
    values. With ``delta = 1`` this is plain RV of the one-minute returns.
    """
    r = _as_returns(r_1min)
    if r.size == 0:
        return np.nan
    values = [realised_variance(aggregate_returns(r, delta, k)) for k in range(delta)]
    return float(np.mean(values))
