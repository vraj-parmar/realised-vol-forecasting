"""Load one symbol's minute bars in New York time, with duplicates resolved.

Every later stage reads bars through ``load_bars`` so that the cleaning rules
are applied in one place:

- rows that fail to parse are dropped (none exist; counted anyway);
- the file clock is converted with ``clock.file_to_utc`` (decision D006); rows
  whose time cannot exist or is ambiguous become NaT and are dropped (none
  exist; counted anyway);
- **exact duplicates** (same time and the same open, high, low and close) are
  kept once. This removes fault F1, the replayed October hour;
- **conflicting duplicates** (same time, different prices; fault F3, holdout
  only) are **all dropped**: there is no way to know which version is right,
  so that minute is treated as missing and previous-tick sampling fills it
  from the bar before. Decision D010 (confirmed by the owner).

The bar label stays as in the file: the minute the bar starts, in naive New
York time (column ``ny``).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from realised_vol import clock, raw

PRICE_COLUMNS = ["open", "high", "low", "close"]


@dataclass
class LoadReport:
    symbol: str
    rows_read: int = 0
    unparseable: int = 0
    no_valid_time: int = 0
    exact_duplicates_removed: int = 0
    conflicting_rows_removed: int = 0
    conflicting_minutes: int = 0
    bars: int = 0

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def clean_bars(df: pd.DataFrame, report: LoadReport) -> pd.DataFrame:
    """Apply the duplicate rules to bars that already have a ``ny`` column."""
    exact = df.duplicated(subset=["ny", *PRICE_COLUMNS], keep="first")
    report.exact_duplicates_removed += int(exact.sum())
    df = df[~exact]

    conflicting = df["ny"].duplicated(keep=False)
    report.conflicting_rows_removed += int(conflicting.sum())
    report.conflicting_minutes += int(df.loc[conflicting, "ny"].nunique())
    return df[~conflicting]


def load_bars(symbol: str) -> tuple[pd.DataFrame, LoadReport]:
    """All minute bars of ``symbol``: columns ``ny`` and the prices, sorted."""
    report = LoadReport(symbol)
    parts = []
    for path in raw.list_files(symbol, "m1"):
        df = raw.read_m1(path)
        report.rows_read += len(df)
        report.unparseable += int((~df["parse_ok"]).sum())
        df = df[df["parse_ok"]]
        ny = clock.utc_to_new_york(clock.file_to_utc(df["ts_file"]))
        df = df.assign(ny=ny.dt.tz_localize(None))
        report.no_valid_time += int(df["ny"].isna().sum())
        parts.append(df.dropna(subset=["ny"])[["ny", *PRICE_COLUMNS]])

    bars = pd.concat(parts, ignore_index=True)
    # Duplicates can only be judged across file boundaries after concatenation.
    bars = clean_bars(bars, report)
    bars = bars.sort_values("ny").reset_index(drop=True)
    report.bars = len(bars)
    return bars, report
