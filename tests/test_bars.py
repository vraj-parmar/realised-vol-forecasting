"""Tests for the duplicate rules in the bar loader. Synthetic data only."""

import pandas as pd

from realised_vol import bars


def _df(rows):
    return pd.DataFrame(rows, columns=["ny", "open", "high", "low", "close"]).assign(
        ny=lambda d: pd.to_datetime(d["ny"])
    )


def test_exact_duplicates_kept_once_conflicts_dropped():
    df = _df(
        [
            ("2026-06-29 10:00", 1, 2, 0.5, 1.5),
            ("2026-06-29 10:01", 1.5, 2, 1, 1.8),
            ("2026-06-29 10:01", 1.5, 2, 1, 1.8),  # exact copy
            ("2026-06-29 10:02", 1.8, 2, 1.7, 1.9),
            ("2026-06-29 10:02", 1.8, 2.1, 1.7, 2.0),  # same minute, other prices
            ("2026-06-29 10:02", 1.8, 2.2, 1.7, 2.1),  # and a third version
            ("2026-06-29 10:03", 1.9, 2, 1.8, 1.95),
        ]
    )
    report = bars.LoadReport("test")
    out = bars.clean_bars(df, report)
    assert list(out["ny"].dt.strftime("%H:%M")) == ["10:00", "10:01", "10:03"]
    assert report.exact_duplicates_removed == 1
    assert report.conflicting_rows_removed == 3
    assert report.conflicting_minutes == 1


def test_clean_bars_leaves_clean_data_alone():
    df = _df([("2026-06-29 10:00", 1, 2, 0.5, 1.5), ("2026-06-29 10:01", 1, 2, 1, 1)])
    report = bars.LoadReport("test")
    out = bars.clean_bars(df, report)
    assert len(out) == 2
    assert report.exact_duplicates_removed == 0
    assert report.conflicting_rows_removed == 0
