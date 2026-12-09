"""Tests for the model inputs and targets (pre-registration §2–3)."""

import numpy as np
import pandas as pd
import pytest

from realised_vol import inputs


def test_daily_term_uses_most_recent_valid_within_five_days():
    x = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
    valid = pd.Series([True, True, False, False, False, False, False, True])
    t = inputs.har_terms(x, valid)
    assert t["d"].tolist()[:5] == [1.0, 2.0, 2.0, 2.0, 2.0]
    assert np.isnan(t["d"].iloc[6])  # last valid day (1) is 5 days back
    assert t["d"].iloc[7] == 8.0


def test_weekly_needs_three_valid_days():
    x = pd.Series(np.arange(1.0, 9.0))
    valid = pd.Series([True, True, True, False, False, True, False, True])
    w = inputs.har_terms(x, valid)["w"]
    assert np.isnan(w.iloc[1])  # only 2 days so far
    assert w.iloc[2] == pytest.approx(2.0)  # mean of 1, 2, 3
    assert w.iloc[4] == pytest.approx(2.0)  # days 0-4: valid 1, 2, 3
    assert np.isnan(w.iloc[6])  # days 2-6: valid 3, 6 only
    assert np.isnan(w.iloc[7])  # days 3-7: valid 6, 8 only


def test_monthly_needs_fifteen_valid_days():
    x = pd.Series(np.ones(30))
    valid = pd.Series([True] * 14 + [False] * 2 + [True] * 14)
    m = inputs.har_terms(x, valid)["m"]
    assert np.isnan(m.iloc[13])  # 14 valid days
    assert m.iloc[16] == 1.0  # 15 valid among days 0-16 (window 0-16)


def test_targets_sum_next_h_days_and_need_all_valid():
    tv = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    valid = pd.Series([True, True, True, False, True, True])
    y1 = inputs.targets(tv, valid, 1)
    y2 = inputs.targets(tv, valid, 2)
    assert np.isnan(y1.iloc[2])  # day 3 is invalid
    assert y1.iloc[0] == 2.0 and y1.iloc[1] == 3.0
    assert y2.iloc[0] == 5.0  # 2 + 3
    assert np.isnan(y2.iloc[1])  # 3 + invalid
    assert y2.iloc[3] == 11.0  # 5 + 6
    assert np.isnan(y1.iloc[5])  # no future day


def _measures():
    n = 30
    rng = np.random.default_rng(0)
    rv5 = rng.uniform(1e-5, 2e-5, n)
    return pd.DataFrame(
        {
            "date": pd.bdate_range("2019-01-01", periods=n).date,
            "split": "development",
            "target_ok": [True] * n,
            "rv": rv5 * 1.01,
            "rv5": rv5,
            "j": rv5 * 0.1,
            "rs_neg": rv5 * 0.6,
            "rs_pos": rv5 * 0.4,
            "r_overnight": rng.normal(0, 3e-3, n),
            "r_close_to_close": rng.normal(0, 1e-2, n),
        }
    ).assign(tv=lambda d: d["rv"] + d["r_overnight"] ** 2)


def test_splits_add_up_to_total_variance():
    s = inputs.daily_series(_measures())
    np.testing.assert_allclose(s["c"] + s["j"], s["tv"])
    np.testing.assert_allclose(s["rs_neg"] + s["rs_pos"], s["tv"])


def test_build_inputs_has_every_term_and_target():
    out = inputs.build_inputs(_measures())
    for name in inputs.SERIES:
        for k in ("d", "w", "m"):
            assert f"{name}_{k}" in out
    assert {"y1", "y5", "y22"} <= set(out.columns)
    assert not out["origin_ok"].iloc[13]  # monthly term needs 15 days
    assert out["origin_ok"].iloc[14]
