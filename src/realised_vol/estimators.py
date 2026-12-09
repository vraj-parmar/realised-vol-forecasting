"""Realised measures of one day's variance.

Owner's code. Background: ``docs/learning/02-realised-measures.md``.

Every function works on **one day**: a 1-D NumPy array of that day's
cash-session log returns, in time order (for example one entry of the daily
table's ``r_cash_5min`` column). Returns are in decimals (0.001 = 0.1%), so
the measures are in squared decimals (0.0001 = a 1% daily volatility).

Conventions:

- an empty array gives NaN (no information), not 0;
- a NaN anywhere in the input gives NaN (it should never happen, because the
  grids have no missing prices, but it must not be hidden).

Run the tests with ``uv run pytest tests/test_estimators.py``.
"""

from __future__ import annotations

import numpy as np

MU1 = np.sqrt(2 / np.pi)  # E|Z| for a standard normal Z, about 0.798


def realised_variance(r: np.ndarray) -> float:
    """RV: the sum of squared returns (note 2, section 2.2)."""
    raise NotImplementedError


def bipower_variation(r: np.ndarray) -> float:
    """BV: (pi / 2) times the sum of |r_i| |r_(i-1)| for i = 2..M (section 2.4).

    Fewer than two returns: NaN (there is no neighbouring pair).

    Hint: ``np.abs(r[1:]) * np.abs(r[:-1])`` lines up every return with the one
    before it, without a loop.
    """
    raise NotImplementedError


def jump_split(rv: float, bv: float) -> tuple[float, float]:
    """Continuous and jump parts: ``(C, J)`` with J = max(RV - BV, 0), C = RV - J.

    If either input is NaN, both outputs are NaN.
    """
    raise NotImplementedError


def semivariances(r: np.ndarray) -> tuple[float, float]:
    """Realised semivariances ``(RS_minus, RS_plus)`` (section 2.5).

    RS_minus sums the squares of negative returns, RS_plus of positive ones; a
    return of exactly zero adds to neither, so the two always add up to RV.
    """
    raise NotImplementedError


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

    So the output always sums to the same total as ``r_1min``. Raise
    ``ValueError`` unless ``1 <= delta`` and ``0 <= offset < delta``.

    Example (six one-minute returns 1, 2, 3, 4, 5, 6; delta 3):

    - offset 0: blocks [1+2+3, 4+5+6] = [6, 15]
    - offset 1: blocks [1, 2+3+4, 5+6] = [1, 9, 11]
    - offset 2: blocks [1+2, 3+4+5, 6] = [3, 12, 6]

    Hint: build the list of cut points, then ``np.add.reduceat`` adds up the
    blocks between them in one call.
    """
    raise NotImplementedError


def subsampled_rv(r_1min: np.ndarray, delta: int) -> float:
    """Subsampled RV: the average of RV over all ``delta`` offset grids (2.7).

    For offsets 0, 1, ..., ``delta - 1``, aggregate the one-minute returns with
    ``aggregate_returns`` and take RV; return the average of those ``delta``
    values. With ``delta = 1`` this is plain RV of the one-minute returns.
    """
    raise NotImplementedError
