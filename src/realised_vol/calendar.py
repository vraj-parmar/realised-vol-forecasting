"""US equity trading calendar (NYSE rules), 2010 to 2026.

Background: ``docs/learning/data-2-trading-days.md``.

A rule-based calendar: full-day holidays and 13:00 early closes are generated
from the published NYSE rules, plus a short list of one-off closures. The
calendar is checked against the data in stage 1.3 (``calendar_check.py``).

Definition of a trading day ``t`` (decision D007):

- **cash session**: 09:30 to 16:00 New York time (13:00 on early-close days);
- **overnight period**: from the previous trading day's cash close to 09:30 on
  day ``t``. After a weekend or holiday it covers the whole break.
"""

from __future__ import annotations

from datetime import date, time, timedelta

import pandas as pd

NEW_YORK = "America/New_York"
CASH_OPEN = time(9, 30)
CASH_CLOSE = time(16, 0)
EARLY_CLOSE = time(13, 0)

# One-off full-day closures, not covered by the rules.
SPECIAL_CLOSURES = {
    date(2012, 10, 29): "Hurricane Sandy",
    date(2012, 10, 30): "Hurricane Sandy",
    date(2018, 12, 5): "National day of mourning (George H. W. Bush)",
    date(2025, 1, 9): "National day of mourning (Jimmy Carter)",
}

MONDAY, TUESDAY, THURSDAY, FRIDAY, SATURDAY, SUNDAY = 0, 1, 3, 4, 5, 6


def nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """The ``n``-th given weekday of a month (n = 1 for the first)."""
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + 7 * (n - 1))


def last_weekday(year: int, month: int, weekday: int) -> date:
    """The last given weekday of a month."""
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    last = nxt - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def easter_sunday(year: int) -> date:
    """Western Easter Sunday (the anonymous Gregorian algorithm)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, day = divmod(h + m - 7 * n + 114, 31)
    return date(year, month, day + 1)


def _observed(day: date) -> date:
    """Saturday holidays move to Friday, Sunday holidays to Monday."""
    if day.weekday() == SATURDAY:
        return day - timedelta(days=1)
    if day.weekday() == SUNDAY:
        return day + timedelta(days=1)
    return day


def holidays(year: int) -> dict[date, str]:
    """Full-day NYSE closures in one year, with their names."""
    out = {}
    new_year = date(year, 1, 1)
    # NYSE does not close on Friday 31 December when 1 January is a Saturday.
    if new_year.weekday() != SATURDAY:
        out[_observed(new_year)] = "New Year's Day"
    out[nth_weekday(year, 1, MONDAY, 3)] = "Martin Luther King Jr. Day"
    out[nth_weekday(year, 2, MONDAY, 3)] = "Washington's Birthday"
    out[easter_sunday(year) - timedelta(days=2)] = "Good Friday"
    out[last_weekday(year, 5, MONDAY)] = "Memorial Day"
    if year >= 2022:
        out[_observed(date(year, 6, 19))] = "Juneteenth"
    out[_observed(date(year, 7, 4))] = "Independence Day"
    out[nth_weekday(year, 9, MONDAY, 1)] = "Labor Day"
    out[nth_weekday(year, 11, THURSDAY, 4)] = "Thanksgiving Day"
    out[_observed(date(year, 12, 25))] = "Christmas Day"
    for day, name in SPECIAL_CLOSURES.items():
        if day.year == year:
            out[day] = name
    return out


def early_closes(year: int) -> dict[date, str]:
    """NYSE 13:00 closes in one year, with their reasons."""
    out = {}
    july_3 = date(year, 7, 3)
    if date(year, 7, 4).weekday() in range(TUESDAY, FRIDAY + 1):
        out[july_3] = "Day before Independence Day"
    thanksgiving = nth_weekday(year, 11, THURSDAY, 4)
    out[thanksgiving + timedelta(days=1)] = "Day after Thanksgiving"
    christmas_eve = date(year, 12, 24)
    if christmas_eve.weekday() in range(MONDAY, THURSDAY + 1):
        out[christmas_eve] = "Christmas Eve"
    return out


def trading_days(start: date, end: date) -> pd.DataFrame:
    """One row per NYSE trading day from ``start`` to ``end`` inclusive.

    Columns:

    - ``date``: the New York trading date
    - ``early_close``: True on 13:00 closes; ``early_close_reason``
    - ``cash_open``, ``cash_close``: aware New York timestamps
    - ``prev_cash_close``: the previous trading day's cash close (aware), the
      start of this day's overnight period
    - ``overnight_hours``: length of the overnight period in hours
    """
    years = range(start.year - 1, end.year + 1)
    closed = {d for y in years for d in holidays(y)}
    early = {d: r for y in years for d, r in early_closes(y).items()}

    # Start one week early so the first day has a previous close.
    days = pd.date_range(start - timedelta(days=7), end, freq="D").date
    open_days = [d for d in days if d.weekday() < SATURDAY and d not in closed]

    df = pd.DataFrame({"date": open_days})
    df["early_close"] = df["date"].map(lambda d: d in early)
    df["early_close_reason"] = df["date"].map(lambda d: early.get(d, ""))
    df["cash_open"] = pd.to_datetime(
        [pd.Timestamp.combine(d, CASH_OPEN) for d in df["date"]]
    ).tz_localize(NEW_YORK)
    df["cash_close"] = pd.to_datetime(
        [
            pd.Timestamp.combine(d, EARLY_CLOSE if e else CASH_CLOSE)
            for d, e in zip(df["date"], df["early_close"], strict=True)
        ]
    ).tz_localize(NEW_YORK)
    df["prev_cash_close"] = df["cash_close"].shift(1)
    df["overnight_hours"] = (
        df["cash_open"] - df["prev_cash_close"]
    ).dt.total_seconds() / 3600
    df = df[df["date"] >= start].reset_index(drop=True)
    return df
