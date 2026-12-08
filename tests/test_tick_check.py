"""Tests for the tick checks, on synthetic ticks."""

import pandas as pd

from realised_vol import tick_check


def _ticks():
    ny = pd.to_datetime(
        [
            "2020-03-02 10:00:05",
            "2020-03-02 10:00:40",
            "2020-03-02 10:01:10",
            "2020-03-02 10:01:50",
        ]
    )
    bid = [100.0, 100.5, 100.25, 101.0]
    return pd.DataFrame({"ny": ny, "bid": bid, "ask": [b + 0.5 for b in bid]}).assign(
        mid=lambda d: (d["bid"] + d["ask"]) / 2
    )


def test_bars_labelled_by_start_minute_from_bids_match():
    m1 = pd.DataFrame(
        {
            "ny": pd.to_datetime(["2020-03-02 10:00", "2020-03-02 10:01"]),
            "open": [100.0, 100.25],
            "high": [100.5, 101.0],
            "low": [100.0, 100.25],
            "close": [100.5, 101.0],
        }
    )
    out = tick_check.label_and_side_check(_ticks(), m1)
    assert out["start_bid"] == 1.0
    assert out["start_ask"] == 0.0
    assert out["end_bid"] == 0.0  # the only overlap (10:01) does not match
    assert out["rebuilt_bars"] == 2
