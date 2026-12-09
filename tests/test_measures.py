"""Tests for the daily measures table, on synthetic returns."""

import numpy as np
import pandas as pd
import pytest

from realised_vol import estimators as est
from realised_vol import measures


def _daily():
    rng = np.random.default_rng(4)
    r1 = [rng.normal(0, 1e-4, 390), rng.normal(0, 2e-4, 210)]
    r5 = [est.aggregate_returns(r, 5) for r in r1]
    return pd.DataFrame(
        {
            "date": pd.to_datetime(["2019-11-27", "2019-11-29"]).date,
            "split": ["development"] * 2,
            "early_close": [False, True],
            "target_ok": [True, True],
            "r_overnight": [0.001, -0.002],
            "r_close_to_close": [0.0, 0.0],
            "r_cash_1min": r1,
            "r_cash_5min": r5,
        }
    )


def test_measures_are_consistent():
    m = measures.build_measures(_daily())
    assert len(m) == 2
    np.testing.assert_allclose(m["c"] + m["j"], m["rv5"])
    np.testing.assert_allclose(m["rs_neg"] + m["rs_pos"], m["rv5"])
    np.testing.assert_allclose(m["tv"], m["rv"] + m["r_overnight"] ** 2)
    assert (m["j"] >= 0).all()


def test_rv_is_subsampled_five_minute():
    d = _daily()
    m = measures.build_measures(d)
    assert m.loc[0, "rv"] == pytest.approx(
        est.subsampled_rv(d.loc[0, "r_cash_1min"], 5)
    )
    assert m.loc[1, "rv"] == pytest.approx(
        est.subsampled_rv(d.loc[1, "r_cash_1min"], 5)
    )
