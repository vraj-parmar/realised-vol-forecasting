"""Tests for the HAR regressions. Reference values come from statsmodels and
from small hand-checked examples.

Until har.py is written, these are marked as expected failures
(NotImplementedError only); any other error still fails.
"""

import numpy as np
import pytest
import statsmodels.api as sm

from realised_vol import har

pytestmark = pytest.mark.xfail(raises=NotImplementedError, strict=False)


def _data(n=300, seed=5):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 2))
    u = np.convolve(rng.normal(size=n), [1, 0.6], "same")  # autocorrelated
    y = 1 + 0.5 * X[:, 0] - 0.3 * X[:, 1] + u
    return X, y


def test_add_constant():
    Z = har.add_constant(np.array([[2.0, 3.0], [4.0, 5.0]]))
    np.testing.assert_array_equal(Z, [[1, 2, 3], [1, 4, 5]])


def test_fit_ols_exact_line():
    X = np.array([[0.0], [1.0], [2.0], [3.0]])
    y = 1 + 2 * X[:, 0]
    fit = har.fit_ols(X, y)
    np.testing.assert_allclose(fit.beta, [1.0, 2.0], atol=1e-12)
    np.testing.assert_allclose(fit.resid, 0, atol=1e-12)
    assert fit.nobs == 4


def test_fit_ols_matches_statsmodels():
    X, y = _data()
    fit = har.fit_ols(X, y)
    ref = sm.OLS(y, sm.add_constant(X)).fit()
    np.testing.assert_allclose(fit.beta, ref.params, rtol=1e-10)
    assert fit.resid_var == pytest.approx(ref.ssr / (len(y) - 3))


def test_fit_ols_needs_more_rows_than_columns():
    with pytest.raises(ValueError):
        har.fit_ols(np.ones((2, 2)), np.ones(2))


def test_predict():
    fit = har.OLSFit(
        beta=np.array([0.1, 0.4, 0.3, 0.2]), resid=np.zeros(1), resid_var=0.0, nobs=1
    )
    # Note 4, section 4.2: 0.1 + 0.4*2.0 + 0.3*1.5 + 0.2*1.2 = 1.59
    assert har.predict(fit, np.array([2.0, 1.5, 1.2])) == pytest.approx(1.59)


def test_har_forecast_levels():
    X, y = _data()
    x_now = np.array([0.5, -1.0])
    ref = sm.OLS(y, sm.add_constant(X)).fit()
    expected = ref.params @ np.r_[1.0, x_now]
    assert har.har_forecast(X, y, x_now, log=False) == pytest.approx(expected)


def test_har_forecast_logs_has_bias_correction():
    rng = np.random.default_rng(6)
    X = np.exp(rng.normal(size=(400, 3)) * 0.3) * 1e-4
    y = np.exp(np.log(X) @ [0.4, 0.3, 0.2] + rng.normal(0, 0.5, 400)) * 1e-2
    x_now = np.array([1e-4, 1.2e-4, 0.9e-4])
    ref = sm.OLS(np.log(y), sm.add_constant(np.log(X))).fit()
    s2 = ref.ssr / (len(y) - 4)
    expected = np.exp(ref.params @ np.r_[1.0, np.log(x_now)] + s2 / 2)
    assert har.har_forecast(X, y, x_now, log=True) == pytest.approx(expected)


@pytest.mark.parametrize("lags", [0, 4])
def test_newey_west_matches_statsmodels(lags):
    X, y = _data()
    fit = har.fit_ols(X, y)
    cov = har.newey_west_cov(X, fit.resid, lags)
    if lags == 0:
        ref = sm.OLS(y, sm.add_constant(X)).fit(cov_type="HC0")
    else:
        ref = sm.OLS(y, sm.add_constant(X)).fit(
            cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": False}
        )
    np.testing.assert_allclose(cov, ref.cov_params(), rtol=1e-8)
