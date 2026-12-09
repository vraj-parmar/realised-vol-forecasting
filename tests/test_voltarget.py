"""Tests for the volatility-targeting rules, on synthetic data."""

import numpy as np
import pandas as pd
import pytest

from realised_vol import voltarget as vt


def test_target_position_scales_and_caps():
    sign = np.array([1.0, -1.0, 1.0])
    # forecasts giving 20%, 10% and 2.5% annual volatility
    f = (np.array([0.20, 0.10, 0.025]) ** 2) / 252
    np.testing.assert_allclose(vt.target_position(sign, f), [0.5, -1.0, 2.0])


def test_rebalancing_band_and_sign_changes():
    target = np.array([1.0, 1.05, 1.2, np.nan, -0.5, -0.52])
    held = vt.held_positions(target)
    # 1.05 is within 10% of 1.0: no trade; 1.2 is not: trade; NaN: keep;
    # sign change: trade; -0.52 within 10% of -0.5: no trade
    np.testing.assert_allclose(held, [1.0, 1.0, 1.2, 1.2, -0.5, -0.5])


def test_strategy_returns_and_costs():
    held = np.array([1.0, 1.0, 0.5])
    close = np.array([100.0, 110.0, 99.0])
    cost = np.array([0.001, 0.001, 0.001])
    sr = vt.strategy_returns(held, close, cost)
    # day 1: held 1.0 from 100 to 110 = +10%, minus buying 1.0 unit at day 0
    assert sr["gross"].iloc[0] == pytest.approx(0.10)
    assert sr["cost"].iloc[0] == pytest.approx(0.001)
    # day 2: held 1.0 from 110 to 99 = -10%, no trade at day 1
    assert sr["net"].iloc[1] == pytest.approx(-0.10)


def test_cost_per_unit_uses_period_spread():
    dates = pd.Series(pd.to_datetime(["2018-06-01", "2021-06-01"]))
    close = pd.Series([7000.0, 14200.0])
    c = vt.cost_per_unit("nsxusd", dates, close)
    assert c[0] == pytest.approx(0.15 / 7000 + 1e-4)
    assert c[1] == pytest.approx(0.71 / 14200 + 1e-4)


def test_rolling_vol_and_drawdown():
    r = pd.Series([0.01] * 30)
    assert vt.rolling_vol(r).iloc[-1] == pytest.approx(0.01 * np.sqrt(252))
    assert vt.max_drawdown(pd.Series([0.1, -0.5, 0.2])) == pytest.approx(-0.5)


def test_trend_sign():
    up = pd.Series(np.linspace(100, 200, 200))
    assert vt.trend_sign(up).iloc[-1] == 1.0
    assert vt.trend_sign(up[::-1].reset_index(drop=True)).iloc[-1] == -1.0
