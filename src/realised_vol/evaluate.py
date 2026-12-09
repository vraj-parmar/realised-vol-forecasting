"""Forecast evaluation (pre-registration §5–6).

Reads the forecast table written by ``walkforward.py`` and, per horizon:

- keeps the **common sample**: origins where all nine models forecast and the
  target exists;
- mean QLIKE and MSE per model (owner's ``losses.py``);
- Mincer–Zarnowitz regressions with a joint Newey–West Wald test of a = 0, b = 1;
- Diebold–Mariano tests for every pair of models;
- the 90% Model Confidence Set on QLIKE (``arch.bootstrap.MCS``);
- 95% stationary-bootstrap intervals for mean QLIKE differences;
- the same means for stressed and calm origins and the Covid window;
- at h = 1, the pre-registered verdict (§6).

Run with ``uv run python -m realised_vol.evaluate --split development``.
"""

from __future__ import annotations

import argparse
import math
from itertools import combinations

import numpy as np
import pandas as pd
from arch.bootstrap import MCS, StationaryBootstrap, optimal_block_length
from scipy import stats

from realised_vol import config, har, losses

MODELS = ("M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9")
SEED = 20261209
MCS_SIZE = 0.10
COVID = (pd.Timestamp("2020-02-20").date(), pd.Timestamp("2020-04-30").date())
RIVALS = ("M1", "M4", "M5")
HAR_CANDIDATES = ("M6", "M7")


# --------------------------------------------------------------------------
# Building blocks
# --------------------------------------------------------------------------


def common_sample(table: pd.DataFrame, h: int) -> pd.DataFrame:
    """One row per origin (forecasts of every model + target), complete rows only."""
    t = table[table["h"] == h]
    wide = t.pivot_table(index="date", columns="model", values="forecast")
    target = t.groupby("date")["target"].first()
    wide = wide.reindex(columns=list(MODELS)).assign(target=target)
    return wide.dropna()


def loss_table(wide: pd.DataFrame, loss) -> pd.DataFrame:
    """Losses per origin (rows) and model (columns)."""
    y = wide["target"].to_numpy()
    return pd.DataFrame(
        {m: loss(y, wide[m].to_numpy()) for m in MODELS}, index=wide.index
    )


def nw_lag(n: int, h: int) -> int:
    """Pre-registered lag: h − 1 + floor(4 (T/100)^(2/9))."""
    return h - 1 + math.floor(4 * (n / 100) ** (2 / 9))


def long_run_variance(d: np.ndarray, lags: int) -> float:
    """Newey–West (Bartlett) long-run variance of a series around its mean."""
    u = np.asarray(d, dtype=float) - np.mean(d)
    n = len(u)
    lrv = u @ u / n
    for lag in range(1, lags + 1):
        lrv += 2 * (1 - lag / (lags + 1)) * (u[lag:] @ u[:-lag]) / n
    return float(lrv)


def dm_test(d: np.ndarray, lags: int) -> tuple[float, float]:
    """Diebold–Mariano statistic and two-sided p-value for mean(d) = 0."""
    n = len(d)
    lrv = long_run_variance(d, lags)
    if lrv <= 0:
        return np.nan, np.nan
    stat = float(np.mean(d) / math.sqrt(lrv / n))
    return stat, float(2 * stats.norm.sf(abs(stat)))


def block_length(x: np.ndarray) -> int:
    """Politis–White average block length for the stationary bootstrap, rounded up."""
    b = float(optimal_block_length(np.asarray(x, dtype=float))["stationary"].iloc[0])
    return max(1, math.ceil(b))


def bootstrap_ci(d: np.ndarray, reps: int, seed: int = SEED) -> tuple[float, float]:
    """95% percentile interval for mean(d), stationary bootstrap."""
    d = np.asarray(d, dtype=float)
    bs = StationaryBootstrap(block_length(d), d, seed=seed)
    ci = bs.conf_int(np.mean, reps=reps, method="percentile", size=0.95)
    return float(ci[0, 0]), float(ci[1, 0])


def mincer_zarnowitz(y: np.ndarray, f: np.ndarray, lags: int) -> dict[str, float]:
    """y = a + b f + e; joint Wald test of a = 0 and b = 1 with Newey–West."""
    fit = har.fit_ols(np.asarray(f)[:, None], y)
    cov = har.newey_west_cov(np.asarray(f)[:, None], fit.resid, lags)
    theta = fit.beta - np.array([0.0, 1.0])
    wald = float(theta @ np.linalg.solve(cov, theta))
    return {
        "a": float(fit.beta[0]),
        "b": float(fit.beta[1]),
        "se_a": float(math.sqrt(cov[0, 0])),
        "se_b": float(math.sqrt(cov[1, 1])),
        "wald": wald,
        "p_value": float(stats.chi2.sf(wald, 2)),
    }


def model_confidence_set(
    qlike: pd.DataFrame, reps: int, seed: int = SEED
) -> pd.DataFrame:
    """90% MCS on QLIKE losses: MCS p-value and membership per model."""
    b = block_length(qlike.mean(axis=1).to_numpy())
    mcs = MCS(
        qlike,
        size=MCS_SIZE,
        reps=reps,
        block_size=b,
        method="r",
        bootstrap="stationary",
        seed=seed,
    )
    mcs.compute()
    out = mcs.pvalues.rename(columns={"Pvalue": "mcs_p"})
    out["in_mcs"] = out.index.isin(mcs.included)
    out.attrs["block_size"] = b
    return out.reindex(list(MODELS))


def holm(pvalues: dict[str, float]) -> dict[str, float]:
    """Holm-adjusted p-values (step-down, monotone, capped at 1)."""
    keys = sorted(pvalues, key=pvalues.get)
    m = len(keys)
    adjusted, running = {}, 0.0
    for i, k in enumerate(keys):
        running = max(running, min(1.0, (m - i) * pvalues[k]))
        adjusted[k] = running
    return adjusted


# --------------------------------------------------------------------------
# Per-horizon report and the verdict
# --------------------------------------------------------------------------


def evaluate_horizon(table: pd.DataFrame, h: int, reps: int) -> dict[str, object]:
    wide = common_sample(table, h)
    n = len(wide)
    lags = nw_lag(n, h)
    q = loss_table(wide, losses.qlike)
    se = loss_table(wide, losses.mse)

    summary = pd.DataFrame({"mean_qlike": q.mean(), "mean_mse": se.mean()})
    floored = table[(table["h"] == h) & table["date"].isin(wide.index)]
    summary["floored"] = floored.groupby("model")["floored"].sum().reindex(MODELS)

    mz = pd.DataFrame(
        {
            m: mincer_zarnowitz(wide["target"].to_numpy(), wide[m].to_numpy(), lags)
            for m in MODELS
        }
    ).T

    dm_rows = []
    for a, b in combinations(MODELS, 2):
        for name, L in (("qlike", q), ("mse", se)):
            d = (L[a] - L[b]).to_numpy()
            stat, p = dm_test(d, lags)
            dm_rows.append(
                {
                    "loss": name,
                    "model_a": a,
                    "model_b": b,
                    "mean_diff": float(d.mean()),
                    "dm": stat,
                    "p_value": p,
                }
            )
    dm = pd.DataFrame(dm_rows)

    mcs = model_confidence_set(q, reps)

    ci_rows = []
    for a in HAR_CANDIDATES:
        for b in RIVALS:
            lo, hi = bootstrap_ci((q[a] - q[b]).to_numpy(), reps)
            ci_rows.append(
                {
                    "model_a": a,
                    "model_b": b,
                    "mean_diff": float((q[a] - q[b]).mean()),
                    "ci_low": lo,
                    "ci_high": hi,
                }
            )
    cis = pd.DataFrame(ci_rows)

    h1 = wide["target"] if h == 1 else common_sample(table, 1)["target"]
    cut = h1.quantile(0.9)
    stressed = wide.index.isin(h1.index[h1 >= cut])
    covid = (wide.index >= COVID[0]) & (wide.index <= COVID[1])
    regimes = pd.DataFrame(
        {
            "stressed": q[stressed].mean(),
            "calm": q[~stressed].mean(),
            "covid": q[covid].mean() if covid.any() else np.nan,
        }
    )
    regimes.attrs["counts"] = {
        "stressed": int(stressed.sum()),
        "calm": int((~stressed).sum()),
        "covid": int(covid.sum()),
    }
    return {
        "h": h,
        "n": n,
        "lags": lags,
        "summary": summary,
        "mz": mz,
        "dm": dm,
        "mcs": mcs,
        "ci": cis,
        "regimes": regimes,
    }


def verdict(res: dict[str, object]) -> pd.DataFrame:
    """Pre-registered success criteria (§6) for M6 and M7 at h = 1."""
    summary, dm, mcs = res["summary"], res["dm"], res["mcs"]
    dmq = dm[dm["loss"] == "qlike"]
    raw = {}
    for a in HAR_CANDIDATES:
        for b in RIVALS:
            row = dmq[
                ((dmq.model_a == a) & (dmq.model_b == b))
                | ((dmq.model_a == b) & (dmq.model_b == a))
            ].iloc[0]
            raw[(a, b)] = float(row["p_value"])
    adj = holm({f"{a}|{b}": p for (a, b), p in raw.items()})
    rows = []
    garch_out = not (mcs.loc["M4", "in_mcs"] or mcs.loc["M5", "in_mcs"])
    for a in HAR_CANDIDATES:
        lower = all(
            summary.loc[a, "mean_qlike"] < summary.loc[b, "mean_qlike"] for b in RIVALS
        )
        significant = all(adj[f"{a}|{b}"] < 0.05 for b in RIVALS)
        in_set = bool(mcs.loc[a, "in_mcs"])
        rows.append(
            {
                "model": a,
                "1_lower_mean_qlike": lower,
                "2_dm_significant_holm": significant,
                "3_in_mcs_garch_out": in_set and garch_out,
                "wins": lower and significant and in_set and garch_out,
                **{f"holm_p_vs_{b}": adj[f"{a}|{b}"] for b in RIVALS},
            }
        )
    return pd.DataFrame(rows).set_index("model")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--split", required=True, choices=["development", "validation", "holdout"]
    )
    parser.add_argument("--reps", type=int, default=10_000)
    parser.add_argument("symbols", nargs="*", default=[config.MAIN_SYMBOL, "spxusd"])
    args = parser.parse_args()
    out = config.processed_dir() / "evaluation" / args.split
    out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200, "display.max_columns", 20)

    for symbol in args.symbols:
        table = pd.read_parquet(
            config.processed_dir() / "forecasts" / f"{symbol}_{args.split}.parquet"
        )
        for h in (1, 5, 22):
            res = evaluate_horizon(table, h, args.reps)
            stem = out / f"{symbol}_h{h}"
            for key in ("summary", "mz", "dm", "mcs", "ci", "regimes"):
                res[key].to_csv(f"{stem}_{key}.csv")
            block = res["mcs"].attrs["block_size"]
            print(
                f"\n=== {symbol}, h = {h}: {res['n']} common origins, "
                f"Newey-West lag {res['lags']}, MCS block {block}"
            )
            shown = res["summary"].join(res["mcs"])
            # Variances in %² (x 10^4), so MSE in (%²)² (x 10^8), for readability.
            shown["mean_mse"] = shown["mean_mse"] * 1e8
            shown = shown.rename(columns={"mean_mse": "mean_mse_pct2sq"})
            print(shown.round(4).to_string())
            if h == 1 and symbol == config.MAIN_SYMBOL:
                v = verdict(res)
                v.to_csv(f"{stem}_verdict.csv")
                print("\nPre-registered criteria (h = 1, main index):")
                print(v.to_string())
    print(f"\nWritten to {out}")


if __name__ == "__main__":
    main()
