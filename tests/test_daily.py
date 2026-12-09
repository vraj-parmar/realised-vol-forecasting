"""Tests for the daily table, on synthetic grids."""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from realised_vol import daily, grid

DAYS = [date(2019, 3, 12), date(2019, 3, 13)]


def _bars():
    labels = pd.date_range("2019-03-12 09:00", "2019-03-13 16:30", freq="min")
    rng = np.random.default_rng(0)
    close = 4000 * np.exp(np.cumsum(rng.normal(0, 2e-4, len(labels))))
    return pd.DataFrame({"ny": labels, "close": close})


def _cov(close_stale=(0, 0), open_stale=(0, 0)):
    return pd.DataFrame(
        {
            "date": DAYS,
            "split": ["development", "development"],
            "usable": [True, True],
            "early_close": [False, False],
            "open_stale": list(open_stale),
            "close_stale": list(close_stale),
        }
    )


def _grids(bars, cov):
    return {d: grid.build_grid(bars, cov, d) for d in daily.DELTAS}


def test_daily_table_shapes_and_identity():
    bars, cov = _bars(), _cov()
    out = daily.build_daily(_grids(bars, cov), cov)
    assert len(out) == 2
    assert [len(r) for r in out["r_cash_5min"]] == [78, 78]
    assert [len(r) for r in out["r_cash_1min"]] == [390, 390]
    assert [len(r) for r in out["r_cash_10min"]] == [39, 39]
    for d in daily.DELTAS:
        err = daily.identity_error(out.iloc[1:], d)
        assert err.abs().max() < 1e-12


def test_overnight_return_uses_previous_close_and_open():
    bars, cov = _bars(), _cov()
    out = daily.build_daily(_grids(bars, cov), cov).set_index("date")
    b = bars.set_index("ny")["close"]
    prev_close = b[pd.Timestamp("2019-03-12 15:59")]  # price at 16:00
    open_ = b[pd.Timestamp("2019-03-13 09:29")]  # price at 09:30
    assert out.loc[DAYS[1], "r_overnight"] == pytest.approx(
        np.log(open_) - np.log(prev_close)
    )
    assert np.isnan(out.loc[DAYS[0], "r_overnight"])  # no previous day
    assert not out.loc[DAYS[0], "overnight_ok"]
    assert out.loc[DAYS[1], "overnight_ok"]


def test_overnight_not_ok_when_previous_close_is_stale():
    bars = _bars()
    cov = _cov(close_stale=(6, 0))
    out = daily.build_daily(_grids(bars, cov), cov).set_index("date")
    assert not out.loc[DAYS[1], "overnight_ok"]
    assert out.loc[DAYS[1], "usable"]
    assert not out.loc[DAYS[1], "target_ok"]


def test_load_daily_adds_holdout_only_when_asked(tmp_path, monkeypatch):
    monkeypatch.setenv("CVP_DATA_DIR", str(tmp_path))
    folder = tmp_path / "processed" / "realised-vol-forecasting" / "daily"
    folder.mkdir(parents=True)
    main = pd.DataFrame({"date": [date(2023, 12, 29)], "split": ["validation"]})
    hold = pd.DataFrame({"date": [date(2024, 1, 2)], "split": ["holdout"]})
    main.to_parquet(folder / "nsxusd.parquet")
    assert len(daily.load_daily("nsxusd")) == 1
    with pytest.raises(FileNotFoundError):
        daily.load_daily("nsxusd", include_holdout=True)
    hold.to_parquet(folder / "nsxusd_holdout.parquet")
    both = daily.load_daily("nsxusd", include_holdout=True)
    assert both["split"].tolist() == ["validation", "holdout"]
