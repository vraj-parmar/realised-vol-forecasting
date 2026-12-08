"""Tests for the previous-tick grids. All data are synthetic; expected values
were worked out by hand (see docs/learning/data-4-sampling-grids.md, D4.3).
"""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from realised_vol import grid

T = pd.Timestamp


def _ns(*times):
    return pd.to_datetime(list(times)).to_numpy(dtype="datetime64[ns]")


# --------------------------------------------------------------------------
# grid_times
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("delta", "early", "count", "last"),
    [
        (5, False, 79, "16:00"),
        (1, False, 391, "16:00"),
        (10, False, 40, "16:00"),
        (5, True, 43, "13:00"),
        (10, True, 22, "13:00"),
    ],
)
def test_grid_times(delta, early, count, last):
    times = grid.grid_times(date(2019, 3, 13), early, delta)
    assert len(times) == count
    assert times[0] == T("2019-03-13 09:30")
    assert times[-1] == T(f"2019-03-13 {last}")
    assert (times[1:] - times[:-1] == pd.Timedelta(minutes=delta)).all()


def test_grid_times_rejects_uneven_spacing():
    with pytest.raises(ValueError):
        grid.grid_times(date(2019, 3, 13), False, 7)  # 390 / 7 is not whole


# --------------------------------------------------------------------------
# previous_tick: the example from section D4.3
# --------------------------------------------------------------------------

ENDS = _ns(
    "2019-03-13 09:34",
    "2019-03-13 09:35",
    "2019-03-13 09:36",
    "2019-03-13 09:37",
    "2019-03-13 09:38",
    "2019-03-13 09:39",
    "2019-03-13 09:41",  # the bar ending at 09:40 is missing
)
CLOSES = np.array([4002.0, 4004.0, 4003.0, 4005.0, 4006.0, 4006.0, 4009.0])


def test_previous_tick_fresh_and_carried():
    prices, stale = grid.previous_tick(
        ENDS, CLOSES, _ns("2019-03-13 09:35", "2019-03-13 09:40")
    )
    assert list(prices) == [4004.0, 4006.0]
    assert list(stale) == [0.0, 1.0]


def test_previous_tick_never_uses_the_future():
    # At 09:40:30 the 09:41 bar has not ended yet.
    prices, stale = grid.previous_tick(ENDS, CLOSES, _ns("2019-03-13 09:40:30"))
    assert prices[0] == 4006.0
    assert stale[0] == 1.5


def test_previous_tick_before_first_bar_is_nan():
    prices, stale = grid.previous_tick(ENDS, CLOSES, _ns("2019-03-13 09:33"))
    assert np.isnan(prices[0])
    assert np.isnan(stale[0])


# --------------------------------------------------------------------------
# build_grid and carried_forward
# --------------------------------------------------------------------------


def _bars(start, end, missing=()):
    labels = pd.date_range(start, end, freq="min")
    labels = labels[~labels.isin(pd.to_datetime(list(missing)))]
    # close = minutes since midnight of the label, so values are easy to check
    closes = labels.hour * 60 + labels.minute + 0.0
    return pd.DataFrame({"ny": labels, "close": closes})


DAYS = pd.DataFrame(
    {"date": [date(2019, 3, 12), date(2019, 3, 13)], "early_close": [False, False]}
)


def test_build_grid_uses_bar_ends():
    bars = pd.concat(
        [
            _bars("2019-03-12 09:00", "2019-03-12 16:30"),
            _bars("2019-03-13 09:00", "2019-03-13 16:30"),
        ]
    )
    g = grid.build_grid(bars, DAYS, 5)
    assert len(g) == 2 * 79
    first = g.iloc[0]
    assert first["grid_time"] == T("2019-03-12 09:30")
    # price at 09:30 is the close of the bar labelled 09:29 (minute 569)
    assert first["price"] == 9 * 60 + 29
    assert first["stale_minutes"] == 0
    last = g[g["date"] == date(2019, 3, 12)].iloc[-1]
    assert last["grid_time"] == T("2019-03-12 16:00")
    assert last["price"] == 15 * 60 + 59  # bar labelled 15:59


def test_build_grid_carries_forward_and_counts():
    missing = ["2019-03-13 10:04", "2019-03-13 10:08", "2019-03-13 10:09"]
    bars = pd.concat(
        [
            _bars("2019-03-12 09:00", "2019-03-12 16:30"),
            _bars("2019-03-13 09:00", "2019-03-13 16:30", missing),
        ]
    )
    g = grid.build_grid(bars, DAYS, 5).set_index("grid_time")
    # 10:05 needs the bar labelled 10:04 (missing) -> 10:03 bar, 1 minute old
    assert g.loc[T("2019-03-13 10:05"), "price"] == 10 * 60 + 3
    assert g.loc[T("2019-03-13 10:05"), "stale_minutes"] == 1
    # 10:10 needs 10:09 (missing), 10:08 missing too -> 10:07 bar, 2 minutes old
    assert g.loc[T("2019-03-13 10:10"), "price"] == 10 * 60 + 7
    assert g.loc[T("2019-03-13 10:10"), "stale_minutes"] == 2

    cf = grid.carried_forward(g.reset_index()).set_index("date")
    assert cf.loc[date(2019, 3, 12), "carried"] == 0
    assert cf.loc[date(2019, 3, 13), "carried"] == 2
    assert cf.loc[date(2019, 3, 13), "max_stale_minutes"] == 2
    assert cf.loc[date(2019, 3, 13), "points"] == 79


def test_build_grid_rejects_repeated_labels():
    bars = _bars("2019-03-12 09:00", "2019-03-12 16:30")
    bars = pd.concat([bars, bars.iloc[[10]]])
    with pytest.raises(ValueError):
        grid.build_grid(bars, DAYS.iloc[[0]], 5)


def test_build_grid_order_of_input_does_not_matter():
    bars = _bars("2019-03-12 09:00", "2019-03-12 16:30")
    shuffled = bars.sample(frac=1.0, random_state=0)
    a = grid.build_grid(bars, DAYS.iloc[[0]], 10).reset_index(drop=True)
    b = grid.build_grid(shuffled, DAYS.iloc[[0]], 10).reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)


def test_build_grid_mixes_early_and_normal_days_in_time_order():
    bars = pd.concat(
        [
            _bars("2019-11-27 09:00", "2019-11-27 16:30"),
            _bars("2019-11-29 09:00", "2019-11-29 13:30"),
            _bars("2019-12-02 09:00", "2019-12-02 16:30"),
        ]
    )
    days = pd.DataFrame(
        {
            "date": [date(2019, 11, 27), date(2019, 11, 29), date(2019, 12, 2)],
            "early_close": [False, True, False],
        }
    )
    g = grid.build_grid(bars, days, 5)
    assert g.groupby("date").size().tolist() == [79, 43, 79]
    assert g["grid_time"].is_monotonic_increasing
    assert g[g["date"] == date(2019, 11, 29)]["grid_time"].iloc[-1] == T(
        "2019-11-29 13:00"
    )
