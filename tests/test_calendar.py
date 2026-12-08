"""Tests for the trading calendar against published NYSE dates."""

from datetime import date

import pandas as pd
import pytest

from realised_vol import calendar as cal


@pytest.mark.parametrize(
    ("year", "expected"),
    [(2015, date(2015, 4, 5)), (2019, date(2019, 4, 21)), (2024, date(2024, 3, 31))],
)
def test_easter(year, expected):
    assert cal.easter_sunday(year) == expected


@pytest.mark.parametrize(
    "day",
    [
        date(2010, 12, 24),  # Christmas on a Saturday, observed Friday
        date(2011, 12, 26),  # Christmas on a Sunday, observed Monday
        date(2012, 1, 2),  # New Year on a Sunday, observed Monday
        date(2012, 10, 29),  # Hurricane Sandy
        date(2012, 10, 30),
        date(2015, 7, 3),  # Independence Day on a Saturday, observed Friday
        date(2016, 3, 25),  # Good Friday
        date(2018, 12, 5),  # day of mourning
        date(2021, 7, 5),  # Independence Day on a Sunday, observed Monday
        date(2022, 6, 20),  # first Juneteenth, observed Monday
        date(2023, 1, 16),  # Martin Luther King Jr. Day
        date(2024, 11, 28),  # Thanksgiving
        date(2025, 1, 9),  # day of mourning
        date(2026, 7, 3),  # Independence Day on a Saturday, observed Friday
    ],
)
def test_known_holidays(day):
    assert day in cal.holidays(day.year)


@pytest.mark.parametrize(
    "day",
    [
        date(2010, 12, 31),  # New Year 2011 is a Saturday: NYSE stays open
        date(2021, 12, 31),  # New Year 2022 is a Saturday: NYSE stays open
        date(2021, 6, 18),  # Juneteenth not yet a market holiday
    ],
)
def test_known_open_days(day):
    assert day not in cal.holidays(day.year)


@pytest.mark.parametrize(
    "day",
    [
        date(2013, 7, 3),
        date(2017, 7, 3),
        date(2018, 12, 24),
        date(2019, 11, 29),
        date(2020, 12, 24),
        date(2025, 7, 3),
    ],
)
def test_known_early_closes(day):
    assert day in cal.early_closes(day.year)


@pytest.mark.parametrize(
    "day",
    [
        date(2015, 7, 2),  # 4 July on a Saturday: no early close
        date(2016, 12, 23),  # Christmas Eve on a Saturday
        date(2021, 12, 23),  # Christmas Eve is the observed holiday
    ],
)
def test_no_early_close(day):
    assert day not in cal.early_closes(day.year)


# Published NYSE trading-day counts.
@pytest.mark.parametrize(
    ("year", "count"),
    [
        (2011, 252),
        (2012, 250),
        (2013, 252),
        (2015, 252),
        (2017, 251),
        (2018, 251),
        (2019, 252),
        (2020, 253),
        (2021, 252),
        (2022, 251),
        (2023, 250),
        (2024, 252),
    ],
)
def test_trading_days_per_year(year, count):
    days = cal.trading_days(date(year, 1, 1), date(year, 12, 31))
    assert len(days) == count


def test_session_times_and_overnight():
    days = cal.trading_days(date(2019, 11, 25), date(2019, 12, 2)).set_index("date")
    fri = days.loc[date(2019, 11, 29)]  # day after Thanksgiving
    assert fri["early_close"]
    assert fri["cash_close"] == pd.Timestamp("2019-11-29 13:00", tz=cal.NEW_YORK)
    # Friday's overnight runs from Wednesday 16:00 (Thursday is a holiday).
    assert fri["prev_cash_close"] == pd.Timestamp("2019-11-27 16:00", tz=cal.NEW_YORK)
    assert fri["overnight_hours"] == pytest.approx(41.5)
    # Monday's overnight runs from Friday's early close.
    mon = days.loc[date(2019, 12, 2)]
    assert mon["prev_cash_close"] == pd.Timestamp("2019-11-29 13:00", tz=cal.NEW_YORK)
    assert mon["overnight_hours"] == pytest.approx(68.5)


def test_overnight_across_clock_change_uses_real_hours():
    # US clocks went forward on Sunday 10 March 2019: one hour fewer.
    days = cal.trading_days(date(2019, 3, 8), date(2019, 3, 11)).set_index("date")
    assert days.loc[date(2019, 3, 11), "overnight_hours"] == pytest.approx(64.5)
