"""Tests for the walk-forward harness, on synthetic inputs."""

import numpy as np
import pandas as pd
import pytest

from realised_vol import inputs, models, walkforward


def _inputs(n=800, seed=0):
    rng = np.random.default_rng(seed)
    log_v = np.zeros(n)
    for t in range(1, n):  # persistent log-variance, like real volatility
        log_v[t] = 0.97 * log_v[t - 1] + rng.normal(0, 0.2)
    rv5 = np.exp(log_v) * 1e-4
    m = pd.DataFrame(
        {
            "date": pd.bdate_range("2012-01-02", periods=n).date,
            "split": ["development"] * (n - 200) + ["validation"] * 200,
            "target_ok": rng.random(n) > 0.02,
            "rv": rv5,
            "rv5": rv5,
            "j": rv5 * 0.05,
            "rs_neg": rv5 * 0.5,
            "rs_pos": rv5 * 0.5,
            "r_overnight": rng.normal(0, 3e-3, n),
            "r_close_to_close": np.r_[np.nan, rng.normal(0, 1e-2, n - 1)],
        }
    ).assign(tv=lambda d: d["rv"] + d["r_overnight"] ** 2)
    return inputs.build_inputs(m)


def _garch(inp):
    out = {}
    for m, asym in (("M4", False), ("M5", True)):
        out[m], _ = models.garch_forecasts(inp["r"], inp["date"], inputs.HORIZONS, asym)
    return out


def test_non_har_models_cover_the_validation_origins():
    inp = _inputs()
    origins = np.flatnonzero(inp["split"] == "validation")
    t = walkforward.forecast_table(
        inp, origins, _garch(inp), ("M1", "M2", "M3", "M4", "M5")
    )
    assert set(t["model"]) == {"M1", "M2", "M3", "M4", "M5"}
    assert set(t["h"]) == {1, 5, 22}
    ok = t[t["forecast"].notna()]
    assert (ok["forecast"] > 0).all()
    # Forecasts exist exactly where the HAR inputs can be formed.
    has = t[t["h"] == 1].groupby("model")["forecast"].count()
    assert (has == has.iloc[0]).all()


def test_target_is_the_sum_of_the_next_h_days():
    inp = _inputs()
    t = 650
    if inp.loc[t + 1 : t + 5, "valid"].all():
        assert inp.loc[t, "y5"] == pytest.approx(inp.loc[t + 1 : t + 5, "tv"].sum())


@pytest.mark.xfail(raises=NotImplementedError, strict=False)
def test_har_forecast_ignores_the_future():
    inp = _inputs()
    origins = np.array([700])
    a = walkforward.har_path(inp, origins, 5, ["tv_d", "tv_w", "tv_m"], False, 100)
    changed = inp.copy()
    changed.loc[696:, "y5"] = changed.loc[696:, "y5"] * 50  # targets after t-h+1
    b = walkforward.har_path(changed, origins, 5, ["tv_d", "tv_w", "tv_m"], False, 100)
    assert a[0] == pytest.approx(b[0])
    changed.loc[694, "y5"] = changed.loc[694, "y5"] * 50  # known by t: matters
    c = walkforward.har_path(changed, origins, 5, ["tv_d", "tv_w", "tv_m"], False, 100)
    assert c[0] != pytest.approx(a[0])


@pytest.mark.xfail(raises=NotImplementedError, strict=False)
def test_all_nine_models_and_the_floor_rule():
    inp = _inputs()
    origins = np.flatnonzero(inp["split"] == "validation")
    t = walkforward.forecast_table(inp, origins, _garch(inp), min_rows=100)
    assert set(t["model"]) == set(walkforward.MODELS)
    ok = t[t["forecast"].notna()]
    assert (ok["forecast"] > 0).all()
