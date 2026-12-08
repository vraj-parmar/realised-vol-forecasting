"""Convert HistData file-clock timestamps to UTC and New York time.

Owner's code. Read ``docs/learning/data-1-time-zones.md`` first.

The rule found from the data (stage 1.2, ``clock_evidence.py``):

- files for years up to ``EU_RULE_FROM.year - 1``: the file clock is New York
  local time (America/New_York, changing on US dates);
- files from ``EU_RULE_FROM`` on: the file clock is UTC-5 while Europe is on
  winter time and UTC-4 while Europe is on summer time.

Times that cannot exist, or that could mean two instants, must come back as
``NaT`` (pandas' "not a time"), never as a guess. The caller counts them.

Run the tests with ``uv run pytest tests/test_clock.py``.
"""

from __future__ import annotations

from datetime import date

import pandas as pd

NEW_YORK = "America/New_York"
EUROPE = "Europe/London"  # same summer-time instants as the rest of Europe

# First file date that follows the European-date rule. Any date from
# 2018-11-05 to 2019-03-09 gives identical results (both regions are on
# winter time throughout), so the start of the 2019 file is used.
EU_RULE_FROM = date(2019, 1, 1)


def eu_summer_time(ts_utc: pd.Series) -> pd.Series:
    """True where Europe is on summer time at each UTC instant.

    Parameters
    ----------
    ts_utc : timezone-aware Series in UTC.

    Returns
    -------
    Boolean Series, same index.

    Hint: convert to ``EUROPE`` with ``.dt.tz_convert`` and compare the UTC
    offset in summer with the one in winter, or use ``.dt.dst()``... check
    whether pandas offers that on your version, and if not, think about what
    the UTC offset of London is in each season.
    """
    raise NotImplementedError


def _new_york_rule_to_utc(ts_file: pd.Series) -> pd.Series:
    """Files up to 2018: the file clock is New York local time.

    Hint: ``tz_localize`` with the right arguments for ``ambiguous`` and
    ``nonexistent`` does almost all of the work.
    """
    raise NotImplementedError


def _european_rule_to_utc(ts_file: pd.Series) -> pd.Series:
    """Files from 2019: UTC-5 in EU winter, UTC-4 in EU summer.

    Hint (section D1.8 of the note): build both candidates, file + 4 h and
    file + 5 h, as UTC. Keep a candidate only if ``eu_summer_time`` agrees with
    the offset you assumed. Exactly one survivor: use it. None or two: NaT.
    """
    raise NotImplementedError


def file_to_utc(ts_file: pd.Series) -> pd.Series:
    """Convert naive file-clock timestamps to timezone-aware UTC.

    Parameters
    ----------
    ts_file : naive ``datetime64`` Series, exactly as read by ``raw.read_m1``.

    Returns
    -------
    ``datetime64[ns, UTC]`` Series with the same index. Non-existent and
    ambiguous times are ``NaT``.

    Each row uses the rule for its own date: before ``EU_RULE_FROM`` the New
    York rule, from it the European-date rule.
    """
    raise NotImplementedError


def utc_to_new_york(ts_utc: pd.Series) -> pd.Series:
    """Convert timezone-aware UTC timestamps to New York local time (aware)."""
    raise NotImplementedError
