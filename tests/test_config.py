from datetime import date, timedelta

import pytest

from realised_vol import config


def test_splits_are_contiguous_and_ordered():
    for earlier, later in zip(config.SPLITS, config.SPLITS[1:], strict=False):
        assert earlier.start < earlier.end
        assert later.start == earlier.end + timedelta(days=1)


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2010, 11, 1), "development"),
        (date(2019, 12, 31), "development"),
        (date(2020, 1, 1), "validation"),
        (date(2023, 12, 31), "validation"),
        (date(2024, 1, 1), "holdout"),
        (date(2026, 11, 30), "holdout"),
    ],
)
def test_split_of_boundaries(day, expected):
    assert config.split_of(day) == expected


@pytest.mark.parametrize("day", [date(2010, 10, 31), date(2026, 12, 1)])
def test_split_of_rejects_dates_outside_splits(day):
    with pytest.raises(ValueError):
        config.split_of(day)


def test_data_dir_defaults_to_workspace_data(monkeypatch):
    monkeypatch.delenv("CVP_DATA_DIR", raising=False)
    assert config.data_dir() == config.REPO_ROOT.parent / "data"


def test_data_dir_honours_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("CVP_DATA_DIR", str(tmp_path))
    assert config.data_dir() == tmp_path.resolve()
    assert config.processed_dir() == (
        tmp_path.resolve() / "processed" / "realised-vol-forecasting"
    )
    assert config.manifest_path() == (
        tmp_path.resolve() / "raw" / "histdata" / "manifest.jsonl"
    )
