"""Tests for the evaluation plumbing, on synthetic losses and forecasts."""

import math

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from realised_vol import evaluate as ev


def test_nw_lag_rule():
    assert ev.nw_lag(870, 1) == 6
    assert ev.nw_lag(870, 22) == 27


def test_long_run_variance_without_lags_is_the_variance():
    d = np.array([1.0, 3.0, 2.0, 6.0])
    assert ev.long_run_variance(d, 0) == pytest.approx(np.var(d))


def test_long_run_variance_matches_statsmodels_hac():
    rng = np.random.default_rng(0)
    d = np.convolve(rng.normal(size=500), [1, 0.5], "same") + 0.1
    ref = sm.OLS(d, np.ones(len(d))).fit(
        cov_type="HAC", cov_kwds={"maxlags": 5, "use_correction": False}
    )
    se_mean = math.sqrt(ev.long_run_variance(d, 5) / len(d))
    assert se_mean == pytest.approx(ref.bse[0], rel=1e-10)


def test_dm_detects_a_clear_difference_and_not_noise():
    rng = np.random.default_rng(1)
    stat, p = ev.dm_test(rng.normal(0.3, 1, 1000), 5)
    assert stat > 5 and p < 1e-6
    _, p0 = ev.dm_test(rng.normal(0.0, 1, 1000), 5)
    assert p0 > 0.01


def test_holm():
    adj = ev.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adj == pytest.approx({"a": 0.03, "b": 0.06, "c": 0.06})


def test_mincer_zarnowitz_on_an_unbiased_forecast():
    rng = np.random.default_rng(2)
    f = rng.uniform(1, 3, 2000)
    y = f + rng.normal(0, 0.5, 2000)
    mz = ev.mincer_zarnowitz(y, f, 3)
    assert mz["a"] == pytest.approx(0, abs=0.1)
    assert mz["b"] == pytest.approx(1, abs=0.05)
    assert mz["p_value"] > 0.01
    biased = ev.mincer_zarnowitz(y, 1.5 * f, 3)
    assert biased["p_value"] < 1e-6


def _table(n=400, seed=3):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2020-01-01", periods=n).date
    truth = np.exp(rng.normal(0, 0.5, n)) * 1e-4
    target = truth * rng.chisquare(5, n) / 5
    rows = []
    for h in (1, 5, 22):
        for i, m in enumerate(ev.MODELS):
            noise = 0.05 if m in ("M6", "M7") else 0.3 + 0.05 * i
            f = truth * h * np.exp(rng.normal(0, noise, n))
            rows.append(
                pd.DataFrame(
                    {
                        "date": dates,
                        "h": h,
                        "model": m,
                        "forecast": f,
                        "floored": False,
                        "target": target * h,
                    }
                )
            )
    t = pd.concat(rows, ignore_index=True)
    t.loc[(t["model"] == "M4") & (t["h"] == 1) & (t.index % 50 == 0), "forecast"] = (
        np.nan
    )
    return t


def test_common_sample_drops_incomplete_origins():
    t = _table()
    wide = ev.common_sample(t, 1)
    assert len(wide) == 400 - 8  # M4 missing on every 50th origin
    assert list(wide.columns) == [*ev.MODELS, "target"]


def test_evaluate_horizon_and_verdict_on_a_clear_case():
    res = ev.evaluate_horizon(_table(), 1, reps=200)
    assert (
        res["summary"].loc["M7", "mean_qlike"] < res["summary"].loc["M4", "mean_qlike"]
    )
    assert res["mcs"].loc["M7", "in_mcs"]
    assert not res["mcs"].loc["M4", "in_mcs"]
    v = ev.verdict(res)
    assert v.loc["M7", "wins"]
    assert set(v.columns) >= {
        "1_lower_mean_qlike",
        "2_dm_significant_holm",
        "3_in_mcs_garch_out",
        "wins",
    }
