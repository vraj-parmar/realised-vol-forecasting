"""Forecast losses: QLIKE (primary) and MSE (pre-registration §5).

Background: ``docs/learning/05-forecast-evaluation.md``.

Both take arrays of realised targets ``y`` and forecasts ``f`` of the same
shape and return an array of losses, one per forecast. Lower is better.
"""

from __future__ import annotations

import numpy as np


def qlike(y: np.ndarray, f: np.ndarray) -> np.ndarray:
    """QLIKE = y/f − ln(y/f) − 1 (note 5, section 5.2).

    Both y and f must be strictly positive: raises ``ValueError`` otherwise,
    because the loss is undefined and a silent NaN would hide a bug upstream.
    """
    y = np.asarray(y, dtype=float)
    f = np.asarray(f, dtype=float)
    if not ((y > 0).all() and (f > 0).all()):  # also catches NaN
        raise ValueError("QLIKE needs strictly positive targets and forecasts")
    ratio = y / f
    return ratio - np.log(ratio) - 1


def mse(y: np.ndarray, f: np.ndarray) -> np.ndarray:
    """Squared error (y − f)²."""
    return (np.asarray(y, dtype=float) - np.asarray(f, dtype=float)) ** 2
