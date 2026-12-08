"""Tests for raw file reading and verification. All fixtures are synthetic."""

import hashlib
import json
import os
import stat
import zipfile

import pandas as pd
import pytest

from realised_vol import raw

M1_ROWS = [
    "20200105 180000;3000.000000;3001.000000;2999.500000;3000.500000;0",
    "20200105 180100;3000.500000;3000.750000;3000.000000;3000.250000;0",
    # exact duplicate of the row above
    "20200105 180100;3000.500000;3000.750000;3000.000000;3000.250000;0",
    # same minute, different prices
    "20200105 180200;3000.250000;3000.500000;3000.000000;3000.000000;0",
    "20200105 180200;3001.000000;3001.500000;3000.750000;3001.250000;0",
    # out of order (earlier than the previous row)
    "20200105 180130;3000.000000;3000.250000;2999.750000;3000.000000;0",
    # unparseable price
    "20200105 180300;abc;3000.500000;3000.000000;3000.000000;0",
    # high below close
    "20200105 180400;3000.000000;3000.100000;2999.000000;3000.500000;0",
]

TICK_ROWS = [
    "20200105 180000123,3000.000000,3000.250000,0",
    "20200105 180000456,3000.250000,3000.250000,0",  # locked (bid == ask)
    "20200105 180001001,3000.500000,3001.000000,0",
]


def _make_zip(path, csv_name, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(csv_name, "\n".join(rows) + "\n")
        zf.writestr(csv_name.replace(".csv", ".txt"), "synthetic gap report\n")
    return path


@pytest.fixture
def fake_root(tmp_path):
    base = tmp_path / "raw" / "histdata" / "spxusd"
    m1 = _make_zip(
        base / "m1" / "HISTDATA_COM_ASCII_SPXUSD_M1_2020.zip",
        "DAT_ASCII_SPXUSD_M1_2020.csv",
        M1_ROWS,
    )
    tick = _make_zip(
        base / "tick" / "HISTDATA_COM_ASCII_SPXUSD_T_202001.zip",
        "DAT_ASCII_SPXUSD_T_202001.csv",
        TICK_ROWS,
    )
    entries = []
    for f in (m1, tick):
        with zipfile.ZipFile(f) as zf:
            members = zf.namelist()
        entries.append(
            {
                "path": str(f.relative_to(tmp_path)),
                "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
                "bytes": f.stat().st_size,
                "members": members,
            }
        )
        os.chmod(f, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    (tmp_path / "raw" / "histdata" / "manifest.jsonl").write_text(
        "\n".join(json.dumps(e) for e in entries) + "\n"
    )
    return tmp_path


def test_verify_files_passes_on_matching_files(fake_root):
    report = raw.verify_files(("spxusd",), data_root=fake_root)
    assert len(report) == 2
    assert report["ok"].all()


def test_verify_files_detects_changed_and_unlisted_files(fake_root):
    target = next((fake_root / "raw/histdata/spxusd/m1").glob("*.zip"))
    os.chmod(target, stat.S_IRUSR | stat.S_IWUSR)
    with target.open("ab") as fh:
        fh.write(b"tampered")
    _make_zip(
        fake_root / "raw/histdata/spxusd/m1/HISTDATA_COM_ASCII_SPXUSD_M1_2021.zip",
        "DAT_ASCII_SPXUSD_M1_2021.csv",
        M1_ROWS[:1],
    )
    report = raw.verify_files(("spxusd",), data_root=fake_root).set_index("path")
    changed = report.loc[str(target.relative_to(fake_root))]
    assert not changed["sha256_ok"]
    assert not changed["read_only"]
    assert report["unlisted"].sum() == 1
    assert report["ok"].sum() == 1  # only the untouched tick file


def test_list_files(fake_root):
    assert len(raw.list_files("spxusd", "m1", data_root=fake_root)) == 1
    assert len(raw.list_files("spxusd", "tick", data_root=fake_root)) == 1
    with pytest.raises(ValueError):
        raw.list_files("spxusd", "daily", data_root=fake_root)


def test_read_m1_keeps_every_row_and_flags_bad_ones(fake_root):
    df = raw.read_m1(raw.list_files("spxusd", "m1", data_root=fake_root)[0])
    assert len(df) == len(M1_ROWS)
    assert df.loc[0, "ts_file"] == pd.Timestamp("2020-01-05 18:00:00")
    assert df.loc[0, "close"] == 3000.5
    assert (~df["parse_ok"]).sum() == 1


def test_m1_integrity_counts(fake_root):
    df = raw.read_m1(raw.list_files("spxusd", "m1", data_root=fake_root)[0])
    rep = raw.m1_integrity(df)
    assert rep["rows"] == 8
    assert rep["unparseable_rows"] == 1
    assert rep["exact_duplicate_rows"] == 1
    assert rep["conflicting_duplicate_ts"] == 1
    assert rep["out_of_order"] == 1
    assert rep["non_minute_ts"] == 1
    assert rep["ohlc_inconsistent"] == 1
    assert rep["nonzero_volume"] == 0
    assert rep["first_ts"] == pd.Timestamp("2020-01-05 18:00:00")
    assert rep["last_ts"] == pd.Timestamp("2020-01-05 18:04:00")


def test_read_tick_parses_milliseconds(fake_root):
    df = raw.read_tick(raw.list_files("spxusd", "tick", data_root=fake_root)[0])
    assert df.loc[0, "ts_file"] == pd.Timestamp("2020-01-05 18:00:00.123")
    rep = raw.tick_integrity(df)
    assert rep["crossed_or_locked"] == 1
    assert rep["median_spread"] == 0.25


def test_gap_report_is_read(fake_root):
    path = raw.list_files("spxusd", "m1", data_root=fake_root)[0]
    assert "synthetic" in raw.gap_report(path)
