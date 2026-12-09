"""Stage 2: the volatility signature plot, on development data only.

Average realised variance against the sampling interval (note 2, section 2.6).
Noise makes RV rise as the interval shrinks; the smallest interval at which
the line has flattened is the one to fix.

Uses the owner's estimators (``estimators.aggregate_returns``,
``realised_variance`` and ``subsampled_rv``), so it runs once those are
written. Run with ``uv run python -m realised_vol.signature``.

- Days: development split, ``target_ok`` (D011), normal sessions only. The
  intervals must divide 390 minutes; most do not divide the 210-minute
  early-close session, so early-close days are left out of this plot only.
- Intervals: every divisor of 390 up to 30 minutes.
- Outputs: ``reports/figures/signature_plot.png`` (committed: it shows only
  averages) and ``processed/.../signature/signature_table.csv`` (the numbers
  behind the plot, also printed).
"""

from __future__ import annotations

import argparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from realised_vol import config  # noqa: E402
from realised_vol import estimators as est  # noqa: E402

DELTAS = (1, 2, 3, 5, 6, 10, 13, 15, 26, 30)
TRADING_DAYS = 252

# Reference palette, light mode: categorical slots 1 and 2, validated together.
COLOURS = {"nsxusd": "#257de0", "spxusd": "#f47230"}
LABELS = {"nsxusd": "Nasdaq-100 CFD (main)", "spxusd": "S&P 500 CFD (check)"}
TEXT, TEXT_2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"


def development_days(symbol: str) -> pd.DataFrame:
    path = config.processed_dir() / "daily" / f"{symbol}.parquet"
    d = pd.read_parquet(
        path, columns=["date", "split", "target_ok", "early_close", "r_cash_1min"]
    )
    keep = (d["split"] == config.DEVELOPMENT.name) & d["target_ok"] & ~d["early_close"]
    return d[keep]


def signature_table(symbol: str) -> pd.DataFrame:
    days = [np.asarray(r, dtype=float) for r in development_days(symbol)["r_cash_1min"]]
    rows = []
    for delta in DELTAS:
        rv = [est.realised_variance(est.aggregate_returns(r, delta)) for r in days]
        sub = [est.subsampled_rv(r, delta) for r in days]
        rows.append(
            {
                "symbol": symbol,
                "delta_minutes": delta,
                "days": len(days),
                "mean_rv": float(np.mean(rv)),
                "mean_subsampled_rv": float(np.mean(sub)),
            }
        )
    out = pd.DataFrame(rows)
    # Same numbers as annualised volatility (%), easier to read on the plot.
    for col in ("mean_rv", "mean_subsampled_rv"):
        out[col.replace("mean_", "ann_vol_")] = 100 * np.sqrt(TRADING_DAYS * out[col])
    return out


def plot(table: pd.DataFrame, path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True, dpi=150)
    panels = (
        ("ann_vol_rv", "Realised variance, one grid"),
        ("ann_vol_subsampled_rv", "Subsampled realised variance"),
    )
    for ax, (col, title) in zip(axes, panels, strict=True):
        for symbol, g in table.groupby("symbol"):
            ax.plot(
                g["delta_minutes"],
                g[col],
                color=COLOURS[symbol],
                linewidth=2,
                marker="o",
                markersize=5,
                label=LABELS[symbol],
                markeredgecolor="white",
                markeredgewidth=1.5,
            )
            last = g.iloc[-1]
            ax.annotate(
                symbol.upper(),
                (last["delta_minutes"], last[col]),
                xytext=(6, 0),
                textcoords="offset points",
                va="center",
                fontsize=8,
                color=TEXT_2,
            )
        ax.set_title(title, fontsize=10, color=TEXT, loc="left")
        ax.set_xlabel("Sampling interval (minutes)", fontsize=9, color=TEXT_2)
        ax.set_xticks(DELTAS)
        ax.set_xlim(0, 34)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.tick_params(colors=TEXT_2, labelsize=8, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
    axes[0].set_ylabel(
        "Average realised volatility, annualised (%)", fontsize=9, color=TEXT_2
    )
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=2,
        frameon=False,
        fontsize=9,
        bbox_to_anchor=(0.5, 1.0),
    )
    fig.suptitle(
        "Volatility signature plot, development data (cash session, 2010–2019)",
        fontsize=11,
        color=TEXT,
        x=0.01,
        y=1.06,
        ha="left",
    )
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="*", default=list(config.MAIN_SYMBOLS))
    args = parser.parse_args()
    table = pd.concat([signature_table(s) for s in args.symbols], ignore_index=True)

    out = config.processed_dir() / "signature"
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "signature_table.csv", index=False)
    fig_dir = config.REPO_ROOT / "reports" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    plot(table, fig_dir / "signature_plot.png")

    pd.set_option("display.width", 200)
    print(table.round(8).to_string(index=False))
    print(f"\nFigure: {fig_dir / 'signature_plot.png'}")


if __name__ == "__main__":
    main()
