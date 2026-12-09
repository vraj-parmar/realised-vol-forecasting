"""Tests for the non-HAR models M1-M5, on synthetic data."""

import numpy as np
import pandas as pd
import pytest
from arch import arch_model

from realised_vol import models


def _returns(n=700, seed=0):
    rng = np.random.default_rng(seed)
    r = rng.standard_t(6, n) * 0.01
    r[0] = np.nan  # the first trading day has no close-to-close return
    dates = pd.Series(pd.bdate_range("2015-01-01", periods=n))
    return pd.Series(r), dates


def test_random_walk_and_rolling_mean_scale_with_h():
    inp = pd.DataFrame({"tv_d": [1e-4, 2e-4], "tv_m": [1.5e-4, 1.5e-4]})
    assert models.random_walk(inp, 5).tolist() == [5e-4, 1e-3]
    assert models.rolling_mean(inp, 22).tolist() == pytest.approx([3.3e-3, 3.3e-3])


def test_ewma_recursion_and_no_look_ahead():
    r, _ = _returns(60)
    f1 = models.ewma(r, 1)
    x = r.to_numpy()
    s2 = np.mean(x[1:23] ** 2)
    for t in range(23, 30):
        s2 = 0.94 * s2 + 0.06 * x[t] ** 2
        assert f1.iloc[t] == pytest.approx(s2)
    # Changing a future return leaves earlier forecasts unchanged.
    r2 = r.copy()
    r2.iloc[40] = 0.5
    np.testing.assert_allclose(models.ewma(r2, 1).iloc[:40], f1.iloc[:40])
    assert models.ewma(r, 5).iloc[30] == pytest.approx(5 * f1.iloc[30])


@pytest.mark.parametrize("asym", [False, True])
def test_garch_matches_arch_at_a_month_end(asym):
    r, dates = _returns()
    fc, fits = models.garch_forecasts(r, dates, (1, 5), asym)
    assert len(fits) >= 1
    end_date = fits["fit_end"].iloc[0]
    t = int(np.flatnonzero(dates == end_date)[0])
    y = 100 * r.iloc[1 : t + 1].to_numpy()
    res = arch_model(y, mean="Zero", vol="GARCH", p=1, o=int(asym), q=1).fit(disp="off")
    expected = res.forecast(horizon=5, reindex=False).variance.to_numpy()[-1]
    assert fc["h1"].iloc[t] == pytest.approx(expected[0] / 1e4, rel=1e-6)
    assert fc["h5"].iloc[t] == pytest.approx(expected.sum() / 1e4, rel=1e-6)


def test_garch_no_forecast_before_500_returns_and_no_look_ahead():
    r, dates = _returns()
    fc, fits = models.garch_forecasts(r, dates, (1,), False)
    first_fit = int(np.flatnonzero(dates == fits["fit_end"].iloc[0])[0])
    assert fc["h1"].iloc[:first_fit].isna().all()
    assert first_fit >= 500
    # A change to the last return affects only the last origin.
    r2 = r.copy()
    r2.iloc[-1] = 0.2
    fc2, _ = models.garch_forecasts(r2, dates, (1,), False)
    np.testing.assert_allclose(fc2["h1"].iloc[:-1], fc["h1"].iloc[:-1])
