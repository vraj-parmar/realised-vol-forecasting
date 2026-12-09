"""Stage 5: volatility targeting as a test of forecast quality (pre-registration §7).

**Research only, not a strategy to trade.** A fixed, untuned trend rule carries
the position; the only thing that differs between runs is the variance
forecast that sizes it. The question is which forecast keeps realised risk
closest to the 10% target.

- Sign: +1 if the exponentially weighted average of daily closes with span 16
  is above the one with span 64, else −1 (computed over all trading days so it
  is warmed up before validation).
- Size: w_t = sign_t × min(0.10 / σ̂_{t+1}, 2), σ̂_{t+1} = √(252 × 1-day forecast).
- Rebalance at the close only if the sign changes or the target differs from
  the current position by more than 10% of it; keep the position when a model
  has no forecast.
- Return: w_t (P_{t+1} / P_t − 1) minus costs; cost per unit of notional traded
  = half the median cash-session spread / price + 1 basis point.

Run with ``uv run python -m realised_vol.voltarget``.
"""

from __future__ import annotations

import argparse
import math

import numpy as np
import pandas as pd

from realised_vol import config, evaluate
from realised_vol.daily import load_daily

TARGET_VOL = 0.10
LEVERAGE_CAP = 2.0
REBALANCE_BAND = 0.10
FAST, SLOW = 16, 64
TRADING_DAYS = 252
WINDOW = 22
BAND = (0.08, 0.12)
SLIPPAGE = 1e-4
# Median cash-session spreads from the tick samples (stage 1.6), index points.
SPREADS = {
    "nsxusd": {"to_2018": 0.30, "from_2019": 1.42},
    "spxusd": {"to_2018": 0.25, "from_2019": 0.50},
}
COMPARED = ("M1", "M3", "M4", "M7")
PERIODS = {"validation": "validation 2020–2023", "holdout": "holdout 2024–2026"}
LABELS = {"M1": "Random walk", "M3": "EWMA", "M4": "GARCH(1,1)", "M7": "HAR, logs"}


def trend_sign(close: pd.Series) -> pd.Series:
    fast = close.ewm(span=FAST, adjust=False).mean()
    slow = close.ewm(span=SLOW, adjust=False).mean()
    return pd.Series(np.where(fast > slow, 1.0, -1.0), index=close.index)


def target_position(sign: np.ndarray, forecast_1d: np.ndarray) -> np.ndarray:
    """sign × min(0.10 / annualised forecast volatility, 2); NaN if no forecast."""
    sigma = np.sqrt(TRADING_DAYS * forecast_1d)
    return sign * np.minimum(TARGET_VOL / sigma, LEVERAGE_CAP)


def held_positions(target: np.ndarray) -> np.ndarray:
    """Apply the rebalancing rule: trade only on a sign change or a >10% gap."""
    held = np.zeros(len(target))
    current = 0.0
    for t, want in enumerate(target):
        if not np.isnan(want):
            sign_change = np.sign(want) != np.sign(current)
            far = abs(want - current) > REBALANCE_BAND * abs(current)
            if current == 0.0 or sign_change or far:
                current = want
        held[t] = current
    return held


def cost_per_unit(symbol: str, dates: pd.Series, close: pd.Series) -> np.ndarray:
    years = pd.to_datetime(dates).dt.year.to_numpy()
    s = SPREADS[symbol]
    spread = np.where(years <= 2018, s["to_2018"], s["from_2019"])
    return spread / 2 / close.to_numpy() + SLIPPAGE


def strategy_returns(
    held: np.ndarray, close: np.ndarray, unit_cost: np.ndarray
) -> pd.DataFrame:
    """Day t+1 return of the position held from close t, net of the trade at t."""
    traded = np.abs(np.diff(np.r_[0.0, held]))  # trade made at each close
    gross = held[:-1] * (close[1:] / close[:-1] - 1)
    cost = traded[:-1] * unit_cost[:-1]
    return pd.DataFrame(
        {"gross": gross, "cost": cost, "net": gross - cost, "traded": traded[:-1]}
    )


def rolling_vol(r: pd.Series) -> pd.Series:
    """Annualised 22-day realised volatility: √(252 × mean of squared returns)."""
    return np.sqrt(TRADING_DAYS * (r**2).rolling(WINDOW).mean())


def max_drawdown(r: pd.Series) -> float:
    wealth = (1 + r).cumprod()
    return float((wealth / wealth.cummax() - 1).min())


def measures(
    net: pd.Series, dates: pd.Series, costs: pd.Series, traded: pd.Series
) -> dict[str, float]:
    rv = rolling_vol(net)
    gap = (rv - TARGET_VOL).dropna()
    month = pd.to_datetime(dates).dt.to_period("M")
    monthly = np.sqrt(TRADING_DAYS * (net**2).groupby(month.to_numpy()).mean())
    years = len(net) / TRADING_DAYS
    return {
        "rmse_vs_target": float(np.sqrt((gap**2).mean())),
        "share_months_outside_8_12": float(
            ((monthly < BAND[0]) | (monthly > BAND[1])).mean()
        ),
        "realised_vol": float(np.sqrt(TRADING_DAYS * (net**2).mean())),
        "max_drawdown": max_drawdown(net),
        "sharpe": float(net.mean() / net.std() * math.sqrt(TRADING_DAYS)),
        "turnover_per_year": float(traded.sum() / years),
        "costs_per_year": float(costs.sum() / years),
    }


def run(symbol: str, split: str = "validation", reps: int = 10_000):
    daily = load_daily(
        symbol, split == "holdout", columns=["date", "split", "close_price"]
    )
    sign = trend_sign(daily["close_price"])
    fc = pd.read_parquet(
        config.processed_dir() / "forecasts" / f"{symbol}_{split}.parquet"
    )
    fc = fc[fc["h"] == 1].pivot_table(index="date", columns="model", values="forecast")

    period = daily[daily["split"] == split].reset_index(drop=True)
    close = period["close_price"].to_numpy()
    unit_cost = cost_per_unit(symbol, period["date"], period["close_price"])
    sign_p = sign[daily["split"] == split].to_numpy()
    dates_ret = period["date"].iloc[1:].reset_index(drop=True)

    results, paths = {}, {}
    for m in COMPARED:
        f = fc[m].reindex(period["date"]).to_numpy()
        held = held_positions(target_position(sign_p, f))
        sr = strategy_returns(held, close, unit_cost)
        results[m] = measures(sr["net"], dates_ret, sr["cost"], sr["traded"])
        paths[m] = sr["net"]
    table = pd.DataFrame(results).T

    # Gain: mean squared tracking gap of GARCH (M4) minus that of HAR (M7).
    e4 = (rolling_vol(paths["M4"]) - TARGET_VOL) ** 2
    e7 = (rolling_vol(paths["M7"]) - TARGET_VOL) ** 2
    d = (e4 - e7).dropna().to_numpy()
    lo, hi = evaluate.bootstrap_ci(d, reps)
    gain = {
        "mean_gap_sq_M4": float(e4.mean()),
        "mean_gap_sq_M7": float(e7.mean()),
        "gain": float(d.mean()),
        "ci_low": lo,
        "ci_high": hi,
        "counts": bool(lo > 0 or hi < 0),
        "days": len(d),
    }
    rolling = pd.DataFrame({m: rolling_vol(p) for m, p in paths.items()})
    rolling.insert(0, "date", dates_ret)
    return table, gain, rolling


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reps", type=int, default=10_000)
    parser.add_argument(
        "--split", default="validation", choices=["validation", "holdout"]
    )
    parser.add_argument("symbols", nargs="*", default=[config.MAIN_SYMBOL, "spxusd"])
    args = parser.parse_args()
    out = config.processed_dir() / "voltarget"
    if args.split != "validation":
        out = out / args.split
    out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    for symbol in args.symbols:
        table, gain, rolling = run(symbol, split=args.split, reps=args.reps)
        table.to_csv(out / f"{symbol}_measures.csv")
        pd.Series(gain).to_csv(out / f"{symbol}_gain.csv")
        rolling.to_csv(out / f"{symbol}_rolling_vol.csv", index=False)
        fig_dir = config.REPO_ROOT / "reports" / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        suffix = "" if args.split == "validation" else f"_{args.split}"
        plot_rolling(
            rolling, symbol, fig_dir / f"voltarget_{symbol}{suffix}.png", args.split
        )
        print(f"\n=== {symbol} ({args.split}), research only")
        print(table.round(4).to_string())
        print(
            "Gain (GARCH minus HAR mean squared tracking gap):",
            {k: (round(v, 7) if isinstance(v, float) else v) for k, v in gain.items()},
        )
    print(f"\nWritten to {out}")


def plot_rolling(
    rolling: pd.DataFrame, symbol: str, path, split: str = "validation"
) -> None:
    """Small multiples: each forecast's rolling 22-day volatility against 8–12%."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    blue, band, text, text2, grid = (
        "#257de0",
        "#e9e9e9",
        "#1f1f1f",
        "#6b6b6b",
        "#e6e6e6",
    )
    dates = pd.to_datetime(rolling["date"])
    fig, axes = plt.subplots(2, 2, figsize=(10, 5.6), sharex=True, sharey=True, dpi=150)
    for ax, m in zip(axes.ravel(), COMPARED, strict=True):
        ax.axhspan(100 * BAND[0], 100 * BAND[1], color=band, linewidth=0)
        ax.axhline(100 * TARGET_VOL, color=text2, linewidth=0.8, linestyle="--")
        ax.plot(dates, 100 * rolling[m], color=blue, linewidth=1.6)
        ax.set_title(LABELS[m], fontsize=10, color=text, loc="left")
        ax.grid(axis="y", color=grid, linewidth=0.8)
        ax.tick_params(colors=text2, labelsize=8, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(grid)
    for ax in axes[:, 0]:
        ax.set_ylabel("22-day realised vol (%)", fontsize=9, color=text2)
    fig.suptitle(
        f"Volatility targeting, {symbol.upper()}, {PERIODS[split]} "
        "(research only). Target 10%, grey band 8–12%",
        fontsize=11,
        color=text,
        x=0.01,
        ha="left",
    )
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
