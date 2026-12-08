# Data quality

Findings from each pipeline stage, with every fault found and how it was
handled. Bad data are flagged, never dropped silently.

## Sources

- HistData 1-minute bars (bid prices) for `spxusd` and `nsxusd`: yearly files
  for 2010–2025, monthly files for January–November 2026.
- HistData tick samples (bid and ask) for six months: 2012-03, 2015-07, 2018-10,
  2020-03, 2022-01 and 2023-10.
- Files are shared and read-only, under `$CVP_DATA_DIR/raw/histdata/`, with
  SHA-256 checksums in `manifest.jsonl`. They are not redistributed.

## Stages

1. Inventory and integrity: not started.
2. Clock (file time zone): not started.
3. US trading calendar: not started.
4. Coverage and the usable-day rule: not started.
5. Sampling grids: not started.
6. Noise check against tick data: not started.
7. Daily outputs: not started.
