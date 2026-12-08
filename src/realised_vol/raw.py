"""Read and verify the raw HistData files.

The raw files are shared and read-only. This module never writes to them.

Timestamps are returned exactly as written in the files, as naive datetimes in
a column called ``ts_file``. The file clock is *not* assumed to be any
particular time zone here; establishing it is the job of ``clock.py``.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from realised_vol import config

M1_COLUMNS = ["ts_file", "open", "high", "low", "close", "volume"]
TICK_COLUMNS = ["ts_file", "bid", "ask", "volume"]
M1_TS_FORMAT = "%Y%m%d %H%M%S"
TICK_TS_FORMAT = "%Y%m%d %H%M%S%f"  # HHMMSS plus milliseconds


# --------------------------------------------------------------------------
# Manifest and checksums
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class ManifestEntry:
    path: str  # relative to the data root, e.g. raw/histdata/spxusd/m1/...zip
    sha256: str
    bytes: int
    members: tuple[str, ...]


def load_manifest(path: Path | None = None) -> list[ManifestEntry]:
    """Read ``manifest.jsonl``: one JSON object per line."""
    path = path or config.manifest_path()
    entries = []
    with path.open() as fh:
        for line in fh:
            if not line.strip():
                continue
            rec = json.loads(line)
            entries.append(
                ManifestEntry(
                    path=rec["path"],
                    sha256=rec["sha256"],
                    bytes=int(rec["bytes"]),
                    members=tuple(rec.get("members", ())),
                )
            )
    return entries


def sha256_of(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while block := fh.read(chunk):
            h.update(block)
    return h.hexdigest()


def verify_files(
    symbols: tuple[str, ...] | None = None,
    data_root: Path | None = None,
    manifest: list[ManifestEntry] | None = None,
) -> pd.DataFrame:
    """Check every manifest entry for the given symbols against the disk.

    Returns one row per file with: whether it exists, whether its size and
    SHA-256 match, whether it is read-only, and whether its zip members match.
    Files on disk that the manifest does not list are reported too.
    """
    data_root = data_root or config.data_dir()
    manifest = (
        manifest
        if manifest is not None
        else load_manifest(data_root / "raw" / "histdata" / "manifest.jsonl")
    )

    def wanted(rel: str) -> bool:
        parts = Path(rel).parts
        return symbols is None or (len(parts) > 2 and parts[2] in symbols)

    rows = []
    listed = set()
    for entry in manifest:
        if not wanted(entry.path):
            continue
        full = data_root / entry.path
        listed.add(full.resolve())
        row = {
            "path": entry.path,
            "exists": full.exists(),
            "size_ok": False,
            "sha256_ok": False,
            "read_only": False,
            "members_ok": False,
        }
        if full.exists():
            row["size_ok"] = full.stat().st_size == entry.bytes
            row["sha256_ok"] = sha256_of(full) == entry.sha256
            row["read_only"] = not os.access(full, os.W_OK)
            with zipfile.ZipFile(full) as zf:
                row["members_ok"] = sorted(zf.namelist()) == sorted(entry.members)
        rows.append(row)

    # Files present on disk but missing from the manifest.
    base = data_root / "raw" / "histdata"
    for sym in symbols or sorted(p.name for p in base.iterdir() if p.is_dir()):
        for full in sorted((base / sym).rglob("*.zip")):
            if full.resolve() not in listed:
                rows.append(
                    {
                        "path": str(full.relative_to(data_root)),
                        "exists": True,
                        "size_ok": False,
                        "sha256_ok": False,
                        "read_only": not os.access(full, os.W_OK),
                        "members_ok": False,
                        "unlisted": True,
                    }
                )
    df = pd.DataFrame(rows)
    if "unlisted" not in df:
        df["unlisted"] = False
    df["unlisted"] = df["unlisted"].fillna(False).astype(bool)
    df["ok"] = (
        df[["exists", "size_ok", "sha256_ok", "read_only", "members_ok"]].all(axis=1)
        & ~df["unlisted"]
    )
    return df


# --------------------------------------------------------------------------
# File listing
# --------------------------------------------------------------------------


def list_files(symbol: str, kind: str, data_root: Path | None = None) -> list[Path]:
    """Raw zips for one symbol, sorted by period. ``kind`` is ``m1`` or ``tick``."""
    if kind not in {"m1", "tick"}:
        raise ValueError("kind must be 'm1' or 'tick'")
    data_root = data_root or config.data_dir()
    return sorted((data_root / "raw" / "histdata" / symbol / kind).glob("*.zip"))


def _csv_text(path: Path) -> str:
    with zipfile.ZipFile(path) as zf:
        csvs = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if len(csvs) != 1:
            raise ValueError(f"{path.name}: expected one CSV, found {csvs}")
        return zf.read(csvs[0]).decode("ascii", errors="replace")


def gap_report(path: Path) -> str:
    """HistData's own gap report (the ``.txt`` member), as text."""
    with zipfile.ZipFile(path) as zf:
        txts = [n for n in zf.namelist() if n.lower().endswith(".txt")]
        return zf.read(txts[0]).decode("ascii", errors="replace") if txts else ""


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------


def _parse(
    text: str, sep: str, columns: list[str], ts_format: str, price_cols: list[str]
) -> pd.DataFrame:
    """Parse every line; rows that fail are kept and flagged, never dropped."""
    raw = pd.read_csv(
        io.StringIO(text),
        sep=sep,
        header=None,
        names=columns,
        dtype=str,
        keep_default_na=False,
        on_bad_lines="skip",  # counted below as malformed lines
    )
    n_lines = sum(1 for line in text.splitlines() if line.strip())
    out = pd.DataFrame(
        {"ts_file": pd.to_datetime(raw["ts_file"], format=ts_format, errors="coerce")}
    )
    for col in [*price_cols, "volume"]:
        out[col] = pd.to_numeric(raw[col], errors="coerce")
    out["line"] = np.arange(1, len(out) + 1)
    out["parse_ok"] = out.notna().all(axis=1)
    out.attrs["n_lines"] = n_lines
    out.attrs["n_malformed_lines"] = n_lines - len(raw)
    return out


def read_m1(path: Path) -> pd.DataFrame:
    """One-minute bars: ``YYYYMMDD HHMMSS;open;high;low;close;volume``."""
    return _parse(
        _csv_text(path), ";", M1_COLUMNS, M1_TS_FORMAT, ["open", "high", "low", "close"]
    )


def read_tick(path: Path) -> pd.DataFrame:
    """Ticks: ``YYYYMMDD HHMMSSNNN,bid,ask,volume`` (NNN is milliseconds)."""
    return _parse(_csv_text(path), ",", TICK_COLUMNS, TICK_TS_FORMAT, ["bid", "ask"])


# --------------------------------------------------------------------------
# Integrity checks
# --------------------------------------------------------------------------


def m1_integrity(df: pd.DataFrame) -> dict[str, object]:
    """Counts of structural faults in a parsed minute file. Nothing is removed."""
    ok = df[df["parse_ok"]]
    ts = ok["ts_file"]
    values = ["open", "high", "low", "close"]
    dup_ts = ts.duplicated(keep=False)
    exact_dup = ok.duplicated(subset=["ts_file", *values], keep="first")
    hi_bad = ok["high"] < ok[["open", "close", "low"]].max(axis=1)
    lo_bad = ok["low"] > ok[["open", "close", "high"]].min(axis=1)
    return {
        "rows": len(df),
        "malformed_lines": df.attrs.get("n_malformed_lines", 0),
        "unparseable_rows": int((~df["parse_ok"]).sum()),
        "first_ts": ts.min(),
        "last_ts": ts.max(),
        "out_of_order": int((ts.diff() < pd.Timedelta(0)).sum()),
        "exact_duplicate_rows": int(exact_dup.sum()),
        "conflicting_duplicate_ts": int(
            ok[dup_ts]
            .drop_duplicates(subset=["ts_file", *values])["ts_file"]
            .duplicated()
            .sum()
        ),
        "non_minute_ts": int((ts.dt.second != 0).sum()),
        "ohlc_inconsistent": int((hi_bad | lo_bad).sum()),
        "non_positive_price": int((ok[values] <= 0).any(axis=1).sum()),
        "nonzero_volume": int((ok["volume"] != 0).sum()),
    }


def tick_integrity(df: pd.DataFrame) -> dict[str, object]:
    """Counts of structural faults in a parsed tick file. Nothing is removed."""
    ok = df[df["parse_ok"]]
    ts = ok["ts_file"]
    spread = ok["ask"] - ok["bid"]
    return {
        "rows": len(df),
        "malformed_lines": df.attrs.get("n_malformed_lines", 0),
        "unparseable_rows": int((~df["parse_ok"]).sum()),
        "first_ts": ts.min(),
        "last_ts": ts.max(),
        "out_of_order": int((ts.diff() < pd.Timedelta(0)).sum()),
        "exact_duplicate_rows": int(
            ok.duplicated(subset=["ts_file", "bid", "ask"]).sum()
        ),
        "crossed_or_locked": int((spread <= 0).sum()),
        "non_positive_price": int((ok[["bid", "ask"]] <= 0).any(axis=1).sum()),
        "median_spread": float(spread.median()) if len(spread) else float("nan"),
    }
