"""Convert HistData file-clock timestamps to UTC and New York time.

Background: ``docs/learning/data-1-time-zones.md``.

The rule found from the data (stage 1.2, ``clock_evidence.py``):

- files before ``EU_RULE_FROM``: the file clock is New York local time
  (America/New_York, changing on US dates);
- files from ``EU_RULE_FROM`` on: the file clock is UTC-5 while Europe is on
  winter time and UTC-4 while Europe is on summer time.

Times that cannot exist, or that could mean two instants, come back as ``NaT``
(pandas' "not a time"), never as a guess. The caller counts them.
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

_UTC_NAT = "datetime64[ns, UTC]"


def eu_summer_time(ts_utc: pd.Series) -> pd.Series:
    """True where Europe is on summer time at each UTC instant.

    London's clock is UTC+0 in winter and UTC+1 in summer. So the gap between
    London's wall-clock reading and the UTC reading tells me the season.
    """
    london_wall = ts_utc.dt.tz_convert(EUROPE).dt.tz_localize(None)
    utc_wall = ts_utc.dt.tz_localize(None)
    return (london_wall - utc_wall) == pd.Timedelta(hours=1)


def _new_york_rule_to_utc(ts_file: pd.Series) -> pd.Series:
    """Files up to 2018: the file clock is New York local time.

    ``tz_localize`` attaches the New York zone. Skipped times (spring) and
    repeated times (autumn) have no single answer, so both become NaT.
    """
    return ts_file.dt.tz_localize(
        NEW_YORK, ambiguous="NaT", nonexistent="NaT"
    ).dt.tz_convert("UTC")


def _european_rule_to_utc(ts_file: pd.Series) -> pd.Series:
    """Files from 2019: UTC-4 when Europe is on summer time, UTC-5 otherwise.

    Whether Europe is on summer time depends on the instant, which is what is
    being found. So try both offsets and keep the one that agrees with itself:

    - summer candidate: UTC = file + 4 h, valid only if Europe *is* on summer
      time at that instant;
    - winter candidate: UTC = file + 5 h, valid only if Europe is *not*.

    One valid candidate: use it. None (a skipped time) or both (a repeated
    time): NaT.
    """
    summer = (ts_file + pd.Timedelta(hours=4)).dt.tz_localize("UTC")
    winter = (ts_file + pd.Timedelta(hours=5)).dt.tz_localize("UTC")
    summer_ok = eu_summer_time(summer)
    winter_ok = ~eu_summer_time(winter)

    out = pd.Series(pd.NaT, index=ts_file.index, dtype=_UTC_NAT)
    only_summer = summer_ok & ~winter_ok
    only_winter = winter_ok & ~summer_ok
    out[only_summer] = summer[only_summer]
    out[only_winter] = winter[only_winter]
    return out


def file_to_utc(ts_file: pd.Series) -> pd.Series:
    """Convert naive file-clock timestamps to timezone-aware UTC.

    Parameters
    ----------
    ts_file : naive ``datetime64`` Series, exactly as read by ``raw.read_m1``.

    Returns
    -------
    ``datetime64[ns, UTC]`` Series with the same index. Non-existent and
    ambiguous times, and missing inputs, are ``NaT``.

    Each row uses the rule for its own date: before ``EU_RULE_FROM`` the New
    York rule, from it the European-date rule.
    """
    out = pd.Series(pd.NaT, index=ts_file.index, dtype=_UTC_NAT)
    european = ts_file >= pd.Timestamp(EU_RULE_FROM)
    new_york = ts_file.notna() & ~european
    if new_york.any():
        out[new_york] = _new_york_rule_to_utc(ts_file[new_york])
    if european.any():
        out[european] = _european_rule_to_utc(ts_file[european])
    return out


def utc_to_new_york(ts_utc: pd.Series) -> pd.Series:
    """Convert timezone-aware UTC timestamps to New York local time (aware)."""
    return ts_utc.dt.tz_convert(NEW_YORK)
