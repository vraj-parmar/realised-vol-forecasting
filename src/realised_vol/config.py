"""Project configuration: data paths and the fixed data splits.

The data root comes from the ``CVP_DATA_DIR`` environment variable. When it is
not set, it defaults to the ``data/`` folder of the ``cvp`` workspace, which is
the parent of this repository.

The splits were fixed on 2026-12-08, before any data were analysed, and are
recorded in ``docs/decision-log.md``. Do not change them.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

PROJECT_NAME = "realised-vol-forecasting"

# src/realised_vol/config.py -> parents[2] is the repository, parents[3] is cvp/.
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = REPO_ROOT.parent / "data"

MAIN_SYMBOLS = ("spxusd", "nsxusd")
MAIN_SYMBOL = "nsxusd"  # decision D009; spxusd is the robustness check
OPTIONAL_SYMBOLS = ("grxeur", "ukxgbp", "jpxjpy")


def data_dir() -> Path:
    """Return the data root, honouring ``CVP_DATA_DIR`` if it is set."""
    env = os.environ.get("CVP_DATA_DIR")
    return Path(env).expanduser().resolve() if env else DEFAULT_DATA_DIR


def raw_histdata_dir() -> Path:
    """Shared, read-only HistData downloads."""
    return data_dir() / "raw" / "histdata"


def manifest_path() -> Path:
    """SHA-256 manifest of every raw HistData file."""
    return raw_histdata_dir() / "manifest.jsonl"


def processed_dir() -> Path:
    """This project's processed output. Everything here is reproducible from raw."""
    return data_dir() / "processed" / PROJECT_NAME


@dataclass(frozen=True)
class Split:
    """A named, inclusive range of New York trading dates."""

    name: str
    start: date
    end: date

    def contains(self, day: date) -> bool:
        return self.start <= day <= self.end


DEVELOPMENT = Split("development", date(2010, 11, 1), date(2019, 12, 31))
VALIDATION = Split("validation", date(2020, 1, 1), date(2023, 12, 31))
HOLDOUT = Split("holdout", date(2024, 1, 1), date(2026, 11, 30))
SPLITS = (DEVELOPMENT, VALIDATION, HOLDOUT)


def split_of(day: date) -> str:
    """Name of the split that a New York trading date belongs to.

    Raises ``ValueError`` for a date outside every split.
    """
    for split in SPLITS:
        if split.contains(day):
            return split.name
    raise ValueError(f"{day} is outside every data split")


def split_of_or_none(day: date) -> str | None:
    """Like ``split_of``, but returns None for dates outside every split."""
    try:
        return split_of(day)
    except ValueError:
        return None
