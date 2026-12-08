"""Tests for the coverage measures, on synthetic bar times."""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from realised_vol import calendar as cal
from realised_vol import coverage


def _session(day: str, start: str, end: str) -> pd.Series:
    """Bars every minute from start to end inclusive (New York, naive)."""
    return pd.Series(pd.date_range(f"{day} {start}", f"{day} {end}", freq="min"))


def _days(*dates):
    return cal.trading_days(min(dates), max(dates)).query("date in @dates")


def test_longest_run():
    assert coverage._longest_run(np.array([False, True, True, False, True])) == 2
    assert coverage._longest_run(np.array([False, False])) == 0
    assert coverage._longest_run(np.array([True, True, True])) == 3


def test_full_day_has_full_coverage():
    bars = pd.concat(
        [
            _session("2019-03-12", "15:00", "16:59"),
            _session("2019-03-13", "04:00", "16:59"),
        ]
    )
    cov = coverage.day_coverage(bars, _days(date(2019, 3, 13))).iloc[0]
    assert cov["expected"] == 390
    assert cov["present"] == 390
    assert cov["coverage"] == 1.0
    assert cov["longest_gap"] == 0
    assert cov["open_stale"] == 0
    assert cov["close_stale"] == 0


def test_gaps_and_staleness():
    day = "2019-03-13"
    bars = pd.concat(
        [
            _session(day, "09:00", "09:20"),  # nothing from 09:21 to 09:44
            _session(day, "09:45", "12:00"),  # gap 12:01-12:10 (10 minutes)
            _session(day, "12:11", "15:50"),  # nothing after 15:50
        ]
    )
    cov = coverage.day_coverage(bars, _days(date(2019, 3, 13))).iloc[0]
    # missing: 09:30-09:44 (15), 12:01-12:10 (10), 15:51-15:59 (9)
    assert cov["present"] == 390 - 15 - 10 - 9
    assert cov["longest_gap"] == 15
    assert cov["open_stale"] == 9  # last bar 09:20, needed at 09:29
    assert cov["close_stale"] == 9  # last bar 15:50, needed at 15:59


def test_early_close_expects_210_minutes():
    bars = _session("2019-11-29", "09:00", "13:15")
    cov = coverage.day_coverage(bars, _days(date(2019, 11, 29))).iloc[0]
    assert cov["early_close"]
    assert cov["expected"] == 210
    assert cov["coverage"] == 1.0


def test_missing_day_has_zero_coverage():
    bars = _session("2019-03-12", "09:00", "16:59")
    cov = coverage.day_coverage(bars, _days(date(2019, 3, 13))).iloc[0]
    assert cov["present"] == 0
    assert cov["longest_gap"] == 390
    assert cov["open_stale"] == pytest.approx(
        (24 * 60) - (16 * 60 + 59) + (9 * 60 + 29)
    )


def test_usable_rule_r3():
    cov = pd.DataFrame(
        {
            "coverage": [1.0, 0.80, 0.79, 0.95, 0.95, 0.95],
            "longest_gap": [0, 15, 3, 16, 3, 3],
            "open_stale": [0, 0, 0, 0, 6, 0],
            "close_stale": [0, 0, 0, 0, 0, 6],
        }
    )
    assert list(coverage.add_usable(cov)["usable"]) == [
        True,
        True,  # exactly at both limits
        False,  # coverage below 80%
        False,  # gap longer than 15 minutes
        False,  # stale price at 09:29
        False,  # stale price at the close
    ]
