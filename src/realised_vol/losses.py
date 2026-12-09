"""Forecast losses: QLIKE (primary) and MSE (pre-registration §5).

Owner's code. Background: ``docs/learning/05-forecast-evaluation.md``.

Both take arrays of realised targets ``y`` and forecasts ``f`` of the same
shape and return an array of losses, one per forecast. Lower is better.

Run the tests with ``uv run pytest tests/test_losses.py``.
"""

from __future__ import annotations

import numpy as np


def qlike(y: np.ndarray, f: np.ndarray) -> np.ndarray:
    """QLIKE = y/f − ln(y/f) − 1 (note 5, section 5.2).

    Both y and f must be strictly positive: raise ``ValueError`` otherwise,
    because the loss is undefined and a silent NaN would hide a bug upstream.
    """
    raise NotImplementedError


def mse(y: np.ndarray, f: np.ndarray) -> np.ndarray:
    """Squared error (y − f)²."""
    raise NotImplementedError
