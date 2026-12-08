"""Tests for the file-clock conversion. Expected values were worked out by hand
from the rule in docs/learning/data-1-time-zones.md and checked with zoneinfo.
"""

import pandas as pd
import pytest

from realised_vol import clock


def _ts(*values):
    return pd.Series(pd.to_datetime(list(values)))


def _utc(*values):
    return pd.Series(pd.to_datetime(list(values)).tz_localize("UTC"))


# (file time, expected UTC) — one row per situation in section D1.7
CASES = [
    # New York rule (up to 2018)
    ("2015-01-15 10:00", "2015-01-15 15:00"),  # winter, UTC-5
    ("2015-07-15 10:00", "2015-07-15 14:00"),  # summer, UTC-4
    ("2015-03-10 10:00", "2015-03-10 14:00"),  # mismatch week: follows the US
    ("2015-11-02 10:00", "2015-11-02 15:00"),  # day after the US change
    # European-date rule (from 2019)
    ("2021-01-15 10:00", "2021-01-15 15:00"),  # EU winter, UTC-5
    ("2021-07-15 10:00", "2021-07-15 14:00"),  # EU summer, UTC-4
    ("2021-03-16 10:00", "2021-03-16 15:00"),  # mismatch week: still UTC-5
    ("2021-11-02 10:00", "2021-11-02 15:00"),  # mismatch week after EU change
    ("2021-03-14 17:00", "2021-03-14 22:00"),  # Sunday reopen in a mismatch week
    # Either side of the European changes (Saturday evening, market closed)
    ("2021-03-27 19:59", "2021-03-28 00:59"),
    ("2021-03-27 21:00", "2021-03-28 01:00"),
    ("2021-10-30 19:59", "2021-10-30 23:59"),
    ("2021-10-30 21:00", "2021-10-31 02:00"),
]


@pytest.mark.parametrize(("file_time", "expected_utc"), CASES)
def test_file_to_utc_known_cases(file_time, expected_utc):
    got = clock.file_to_utc(_ts(file_time))
    assert got.iloc[0] == pd.Timestamp(expected_utc, tz="UTC")


def test_file_to_utc_vectorised_mixed_years_keeps_index():
    files = pd.Series(
        pd.to_datetime(["2015-07-15 10:00", "2021-03-16 10:00"]), index=[7, 3]
    )
    got = clock.file_to_utc(files)
    assert list(got.index) == [7, 3]
    assert str(got.dt.tz) == "UTC"
    assert got.loc[7] == pd.Timestamp("2015-07-15 14:00", tz="UTC")
    assert got.loc[3] == pd.Timestamp("2021-03-16 15:00", tz="UTC")


@pytest.mark.parametrize(
    "file_time",
    [
        "2015-03-08 02:30",  # New York: skipped hour on the US change
        "2021-03-27 20:30",  # European rule: skipped hour on the EU change
    ],
)
def test_non_existent_times_are_nat(file_time):
    assert pd.isna(clock.file_to_utc(_ts(file_time)).iloc[0])


@pytest.mark.parametrize(
    "file_time",
    [
        "2015-11-01 01:30",  # New York: repeated hour on the US change
        "2021-10-30 20:30",  # European rule: repeated hour on the EU change
    ],
)
def test_ambiguous_times_are_nat(file_time):
    assert pd.isna(clock.file_to_utc(_ts(file_time)).iloc[0])


def test_eu_summer_time():
    got = clock.eu_summer_time(
        _utc(
            "2021-03-28 00:59",
            "2021-03-28 01:00",
            "2021-10-31 00:59",
            "2021-10-31 01:00",
        )
    )
    assert list(got) == [False, True, True, False]


def test_utc_to_new_york_round_trip():
    ny = clock.utc_to_new_york(_utc("2021-03-16 15:00", "2021-01-15 15:00"))
    assert [t.strftime("%H:%M") for t in ny] == ["11:00", "10:00"]
    assert str(ny.dt.tz) == "America/New_York"


def test_reopen_is_1800_new_york_in_both_regimes():
    files = _ts("2015-03-08 18:00", "2021-03-14 17:00", "2021-07-11 18:00")
    ny = clock.utc_to_new_york(clock.file_to_utc(files))
    assert all(t.strftime("%H:%M") == "18:00" for t in ny)


def test_missing_input_stays_missing():
    got = clock.file_to_utc(pd.Series(pd.to_datetime([None, "2021-07-15 10:00"])))
    assert pd.isna(got.iloc[0])
    assert got.iloc[1] == pd.Timestamp("2021-07-15 14:00", tz="UTC")
