"""HAR regressions: OLS fits, forecasts and Newey–West standard errors.

Owner's code. Background: ``docs/learning/04-har.md``.

The harness (``walkforward.py``) builds, for each model and origin, a training
matrix ``X`` (one row per past origin, one column per regressor, **without** a
constant), the training targets ``y``, and the current regressor row ``x_now``.
These functions turn those into a forecast. Model M6 uses the TV terms, M7 the
same in logs, M8 the C and J terms, M9 the semivariances (pre-registration §4).

Run the tests with ``uv run pytest tests/test_har.py``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class OLSFit:
    """Result of an OLS fit with a constant."""

    beta: np.ndarray  # [intercept, slope_1, ..., slope_k]
    resid: np.ndarray  # y - fitted, one per training row
    resid_var: float  # sum of squared residuals / (n - k - 1)
    nobs: int


def add_constant(X: np.ndarray) -> np.ndarray:
    """Put a column of ones in front of X (n rows, k columns -> k + 1)."""
    raise NotImplementedError


def fit_ols(X: np.ndarray, y: np.ndarray) -> OLSFit:
    """OLS of y on a constant and the columns of X.

    beta = (Z'Z)^-1 Z'y with Z = add_constant(X). Raise ``ValueError`` if there
    are not more rows than columns of Z (the fit would not be identified).

    Hint: ``np.linalg.lstsq(Z, y, rcond=None)`` solves the least-squares
    problem stably, without forming the inverse explicitly.
    """
    raise NotImplementedError


def predict(fit: OLSFit, x_now: np.ndarray) -> float:
    """Fitted value for one new row of regressors (without the constant)."""
    raise NotImplementedError


def har_forecast(X: np.ndarray, y: np.ndarray, x_now: np.ndarray, log: bool) -> float:
    """One HAR forecast (pre-registration §4, models M6–M9).

    - ``log=False`` (M6, M8, M9): fit y on X, return the prediction at x_now.
      The value can be negative; the harness applies the floor rule.
    - ``log=True`` (M7): fit log(y) on log(X), and return
      exp(prediction at log(x_now) + resid_var / 2) (note 4, section 4.6).
    """
    raise NotImplementedError


def newey_west_cov(X: np.ndarray, resid: np.ndarray, lags: int) -> np.ndarray:
    """Newey–West (HAC) covariance matrix of the OLS coefficients.

    With Z = add_constant(X) (n rows), u = resid, and the rows' scores
    g_i = Z_i * u_i:

        S = Γ_0 + Σ_{l=1..lags} w_l (Γ_l + Γ_l')   with  w_l = 1 − l / (lags + 1)
        Γ_l = Σ_{i=l+1..n} g_i g_{i−l}'

        cov = (Z'Z)^-1  S  (Z'Z)^-1

    Standard errors are the square roots of the diagonal. With ``lags = 0`` this
    is White's heteroskedasticity-robust covariance.
    """
    raise NotImplementedError
