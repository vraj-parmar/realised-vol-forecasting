"""Stage 1.1: verify the raw files and take an inventory of their contents.

Run with ``uv run python -m realised_vol.inventory``. Writes two CSV reports to
``$CVP_DATA_DIR/processed/realised-vol-forecasting/inventory/`` and prints a
summary. Holdout files are checked for structural faults only; no returns are
computed.
"""

from __future__ import annotations

import argparse

import pandas as pd

from realised_vol import config, raw


def run(symbols: tuple[str, ...]) -> tuple[pd.DataFrame, pd.DataFrame]:
    checks = raw.verify_files(symbols)
    rows = []
    for sym in symbols:
        for kind, reader, integrity in (
            ("m1", raw.read_m1, raw.m1_integrity),
            ("tick", raw.read_tick, raw.tick_integrity),
        ):
            for path in raw.list_files(sym, kind):
                rep = integrity(reader(path))
                rows.append({"symbol": sym, "kind": kind, "file": path.name, **rep})
    return checks, pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="*", default=list(config.MAIN_SYMBOLS))
    args = parser.parse_args()
    symbols = tuple(args.symbols)

    checks, contents = run(symbols)
    out = config.processed_dir() / "inventory"
    out.mkdir(parents=True, exist_ok=True)
    checks.to_csv(out / "checksums.csv", index=False)
    contents.to_csv(out / "contents.csv", index=False)

    pd.set_option("display.width", 200, "display.max_columns", 30)
    print(f"Files checked: {len(checks)}, all OK: {bool(checks['ok'].all())}")
    if not checks["ok"].all():
        print(checks[~checks["ok"]].to_string(index=False))
    print(contents.to_string(index=False))
    print(f"\nReports written to {out}")


if __name__ == "__main__":
    main()
