"""Build the project website: ``site/index.html``.

Run with ``uv run python -m realised_vol.site``. Collects every number and
chart series from the processed results into one JSON object and injects it
into ``site/template.html``. The page is self-contained (no external scripts)
and opens directly in a browser.

Only aggregated results are embedded: summary statistics, monthly averages and
rolling volatilities. No raw prices or intraday data from HistData are
included.
"""

from __future__ import annotations

import json
import math
from datetime import date

import numpy as np
import pandas as pd

from realised_vol import config, har, inputs

SYMBOLS = ("nsxusd", "spxusd")
MODELS = ("M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9")
SPLITS = ("validation", "holdout")
HORIZONS = (1, 5, 22)
ANN = 252


def _p() -> object:
    return config.processed_dir()


def _clean(x):
    """JSON-safe: NaN to None, numpy to Python, dates to ISO strings."""
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [_clean(v) for v in x]
    if isinstance(x, float | np.floating):
        return None if not math.isfinite(float(x)) else round(float(x), 8)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, date | pd.Timestamp):
        return str(x)[:10]
    return x


def _ann_vol(var: pd.Series | float) -> pd.Series | float:
    """Daily variance to annualised volatility in %."""
    return 100 * np.sqrt(ANN * var)


# --------------------------------------------------------------------------
# Data stage
# --------------------------------------------------------------------------


def data_section() -> dict:
    cov = pd.read_csv(_p() / "coverage" / "day_coverage.csv", parse_dates=["date"])
    cov["year"] = cov["date"].dt.year
    by_year = {
        s: {
            "year": g["year"].unique().tolist(),
            "usable": (g.groupby("year")["usable"].mean() * 100).round(1).tolist(),
            "median_cov": (g.groupby("year")["coverage"].median() * 100)
            .round(1)
            .tolist(),
            "median_gap": g.groupby("year")["longest_gap"].median().tolist(),
        }
        for s, g in cov.groupby("symbol")
    }
    usable_split = (
        cov.groupby(["symbol", "split"])["usable"].agg(["sum", "size"]).reset_index()
    ).to_dict("records")

    reopen = pd.read_csv(_p() / "clock" / "reopen_summary.csv")
    reopen = reopen[reopen["symbol"] == "nsxusd"]
    reopen_tbl = (
        reopen.pivot_table(
            index="year", columns="regime", values="most_common", aggfunc="first"
        )
        .reset_index()
        .to_dict("records")
    )

    jobs = pd.read_csv(_p() / "clock" / "jobs_report_minute.csv")
    mins = jobs["minute"].str[:2].astype(int) * 60 + jobs["minute"].str[3:].astype(int)
    jobs_hist = {}
    for s, g in jobs.assign(m=mins).groupby("symbol"):
        counts = g["m"].value_counts()
        jobs_hist[s] = {
            "share_0730": float(g["m"].between(450, 452).mean()),
            "share_0830": float(g["m"].between(510, 512).mean()),
            "share_0930": float(g["m"].between(570, 572).mean()),
            "minutes": [int(k) for k in sorted(counts.index)],
            "counts": [int(counts[k]) for k in sorted(counts.index)],
            "days": len(g),
        }

    cal = pd.read_csv(_p() / "calendar" / "calendar_check.csv")
    cal_tbl = (
        pd.crosstab([cal["symbol"], cal["calendar"]], cal["data_says"])
        .reset_index()
        .to_dict("records")
    )

    ticks = pd.read_csv(_p() / "ticks" / "bid_mid_rv.csv")
    tick_q = (
        ticks.groupby(["symbol", "delta_minutes"])["ratio"]
        .describe(percentiles=[0.05, 0.5, 0.95])[["count", "5%", "50%", "95%", "max"]]
        .reset_index()
        .rename(columns={"5%": "p5", "50%": "p50", "95%": "p95"})
        .to_dict("records")
    )
    bars = pd.read_csv(_p() / "ticks" / "bar_checks.csv")
    bar_tbl = bars[
        [
            "symbol",
            "month",
            "start_bid",
            "end_bid",
            "start_mid",
            "median_cash_spread",
            "usable_days",
        ]
    ].to_dict("records")

    cf = pd.read_csv(_p() / "grids" / "carried_forward.csv")
    cf = cf[cf["usable"]]
    carried = (
        cf.groupby(["symbol", "delta_minutes", "split"])
        .apply(
            lambda g: g["carried"].sum() / g["points"].sum() * 100, include_groups=False
        )
        .round(3)
        .reset_index(name="pct")
        .to_dict("records")
    )
    load = pd.read_csv(_p() / "grids" / "load_report.csv").to_dict("records")
    return {
        "coverage_by_year": by_year,
        "usable_by_split": usable_split,
        "reopen": reopen_tbl,
        "jobs": jobs_hist,
        "calendar": cal_tbl,
        "tick_ratio": tick_q,
        "bar_checks": bar_tbl,
        "carried": carried,
        "load": load,
    }


# --------------------------------------------------------------------------
# Measures
# --------------------------------------------------------------------------


def measures_section() -> dict:
    sig = pd.read_csv(_p() / "signature" / "signature_table.csv")
    signature = {
        s: {
            "delta": g["delta_minutes"].tolist(),
            "rv": g["ann_vol_rv"].round(4).tolist(),
            "sub": g["ann_vol_subsampled_rv"].round(4).tolist(),
        }
        for s, g in sig.groupby("symbol")
    }
    monthly, facts = {}, {}
    for s in SYMBOLS:
        m = inputs.load_measures(s, include_holdout=True)
        ok = m[m["target_ok"]].copy()
        ok["month"] = pd.to_datetime(ok["date"]).dt.to_period("M").astype(str)
        g = ok.groupby("month")
        monthly[s] = {
            "month": g.size().index.tolist(),
            "tv_vol": _ann_vol(g["tv"].mean()).round(2).tolist(),
            "rv_vol": _ann_vol(g["rv"].mean()).round(2).tolist(),
        }
        dev = ok[ok["split"] == "development"]
        facts[s] = {
            "overnight_share": float((dev["r_overnight"] ** 2).sum() / dev["tv"].sum()),
            "jump_positive": float((dev["j"] > 0).mean()),
            "rv_over_rv5": float(dev["rv"].mean() / dev["rv5"].mean()),
            "valid_days": {
                sp: int((ok["split"] == sp).sum())
                for sp in ("development", "validation", "holdout")
            },
        }
    return {"signature": signature, "monthly": monthly, "facts": facts}


# --------------------------------------------------------------------------
# Models
# --------------------------------------------------------------------------


def models_section() -> dict:
    fits = {}
    for s in SYMBOLS:
        f = pd.read_csv(_p() / "forecasts" / f"{s}_garch_fits.csv")
        f["persistence"] = f["alpha"] + f["gamma"] / 2 + f["beta"]
        fits[s] = {
            m: {
                "date": g["fit_end"].tolist(),
                "persistence": g["persistence"].round(4).tolist(),
                "alpha": g["alpha"].round(4).tolist(),
                "gamma": g["gamma"].round(4).tolist(),
                "beta": g["beta"].round(4).tolist(),
            }
            for m, g in f.groupby("model")
        }
    # HAR coefficients fitted on the whole development split (illustration).
    coefs = {}
    for s in SYMBOLS:
        inp = inputs.build_inputs(inputs.load_measures(s))
        dev = inp[inp["split"] == "development"]
        cols = ["tv_d", "tv_w", "tv_m"]
        rows = dev[cols + ["y1"]].dropna()
        X, y = rows[cols].to_numpy(), rows["y1"].to_numpy()
        out = {}
        for name, log in (("M6", False), ("M7", True)):
            Xf, yf = (np.log(X), np.log(y)) if log else (X * 1e4, y * 1e4)
            fit = har.fit_ols(Xf, yf)
            se = np.sqrt(np.diag(har.newey_west_cov(Xf, fit.resid, 5)))
            out[name] = {
                "beta": fit.beta.round(4).tolist(),
                "se": se.round(4).tolist(),
                "n": fit.nobs,
            }
        coefs[s] = out
    return {"garch": fits, "har": coefs}


# --------------------------------------------------------------------------
# Results
# --------------------------------------------------------------------------


def _csv(split: str, s: str, h: int, key: str) -> pd.DataFrame:
    return pd.read_csv(_p() / "evaluation" / split / f"{s}_h{h}_{key}.csv", index_col=0)


def results_section() -> dict:
    res = {}
    for split in SPLITS:
        res[split] = {}
        for s in SYMBOLS:
            res[split][s] = {}
            for h in HORIZONS:
                summ = _csv(split, s, h, "summary")
                mcs = _csv(split, s, h, "mcs")
                mz = _csv(split, s, h, "mz")
                ci = _csv(split, s, h, "ci")
                reg = _csv(split, s, h, "regimes")
                dm = _csv(split, s, h, "dm")
                dmq = dm[dm["loss"] == "qlike"]
                dm_mat = {a: {b: None for b in MODELS} for a in MODELS}
                for _, r in dmq.iterrows():
                    dm_mat[r["model_a"]][r["model_b"]] = r["dm"]
                    dm_mat[r["model_b"]][r["model_a"]] = -r["dm"]
                entry = {
                    "qlike": summ["mean_qlike"].reindex(MODELS).tolist(),
                    "mse": (summ["mean_mse"] * 1e8).reindex(MODELS).tolist(),
                    "mcs_p": mcs["mcs_p"].reindex(MODELS).tolist(),
                    "in_mcs": mcs["in_mcs"].reindex(MODELS).tolist(),
                    "mz_a": (mz["a"] * 1e4).reindex(MODELS).tolist(),
                    "mz_b": mz["b"].reindex(MODELS).tolist(),
                    "mz_p": mz["p_value"].reindex(MODELS).tolist(),
                    "ci": ci.to_dict("records"),
                    "regimes": {
                        k: reg[k].reindex(MODELS).tolist() for k in reg.columns
                    },
                    "dm": [[dm_mat[a][b] for b in MODELS] for a in MODELS],
                }
                if h == 1 and s == config.MAIN_SYMBOL:
                    v = _csv(split, s, h, "verdict")
                    entry["verdict"] = v.reset_index().to_dict("records")
                res[split][s][str(h)] = entry
    # Monthly average forecast against the target, 1-day horizon.
    paths = {}
    for s in SYMBOLS:
        parts = []
        for split in SPLITS:
            t = pd.read_parquet(_p() / "forecasts" / f"{s}_{split}.parquet")
            parts.append(t[t["h"] == 1])
        t = pd.concat(parts)
        t = t.dropna(subset=["forecast", "target"])
        t["month"] = pd.to_datetime(t["date"]).dt.to_period("M").astype(str)
        wide = t.pivot_table(index="month", columns="model", values="forecast")
        tgt = t.groupby("month")["target"].mean()
        paths[s] = {
            "month": wide.index.tolist(),
            "target": _ann_vol(tgt).round(2).tolist(),
            **{
                m: _ann_vol(wide[m]).round(2).tolist() for m in ("M4", "M5", "M7", "M9")
            },
        }
    res["paths"] = paths
    return res


def voltarget_section() -> dict:
    out = {}
    for split in SPLITS:
        base = _p() / "voltarget" / ("" if split == "validation" else split)
        out[split] = {}
        for s in SYMBOLS:
            meas = pd.read_csv(base / f"{s}_measures.csv", index_col=0)
            gain = pd.read_csv(base / f"{s}_gain.csv", index_col=0).iloc[:, 0]
            roll = pd.read_csv(base / f"{s}_rolling_vol.csv").dropna()
            roll = roll.iloc[::3]  # every third day is plenty for the chart
            out[split][s] = {
                "measures": meas.reset_index()
                .rename(columns={"index": "model"})
                .to_dict("records"),
                "gain": gain.to_dict(),
                "rolling": {
                    "date": roll["date"].tolist(),
                    **{
                        m: (100 * roll[m]).round(2).tolist()
                        for m in ("M1", "M3", "M4", "M7")
                    },
                },
            }
    return out


# --------------------------------------------------------------------------
# Interview drill: every question and answer from the learning notes
# --------------------------------------------------------------------------

# Plain replacements, applied in order (longer commands first).
_TEX = [
    ("\\tfrac{1}{2}", "½"),
    ("\\frac{1}{2}", "½"),
    ("\\left(", "("),
    ("\\right)", ")"),
    ("\\hat\\sigma", "σ̂"),
    ("\\sigma", "σ"),
    ("\\omega", "ω"),
    ("\\theta", "θ"),
    ("\\kappa", "κ"),
    ("\\rho", "ρ"),
    ("\\xi", "ξ"),
    ("\\Gamma", "Γ"),
    ("\\alpha", "α"),
    ("\\beta", "β"),
    ("\\gamma", "γ"),
    ("\\varepsilon", "ε"),
    ("\\lambda", "λ"),
    ("\\mu", "μ"),
    ("\\pi", "π"),
    ("\\approx", "≈"),
    ("\\times", "×"),
    ("\\lt", "&lt;"),
    ("\\gt", "&gt;"),
    ("\\sqrt", "√"),
    ("\\ln", "ln"),
    ("\\exp", "exp"),
    ("\\cdot", "·"),
    ("\\mathbb{E}", "E"),
]


def _plain(text: str) -> str:
    """Turn the notes' simple LaTeX into readable HTML text for the site."""
    import re

    def conv(m: re.Match) -> str:
        x = m.group(1)
        x = re.sub(r"\\text\{([^}]*)\}", r"\1", x)
        for old, new in _TEX:
            x = x.replace(old, new)
        x = x.replace("^2", "²").replace("^{2}", "²")
        x = re.sub(r"\^\{([^}]*)\}", r"^\1", x)
        x = re.sub(r"_\{([^}]*)\}", r"<sub>\1</sub>", x)
        x = re.sub(r"_([A-Za-z0-9])", r"<sub>\1</sub>", x)
        x = x.replace("{", "").replace("}", "").replace("\\", "")
        return x

    text = re.sub(r"\$([^$]+)\$", conv, text)
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text)


NOTE_FILES = [
    ("01-basics.md", "Basics"),
    ("02-realised-measures.md", "Realised measures"),
    ("03-garch.md", "GARCH"),
    ("04-har.md", "HAR"),
    ("05-forecast-evaluation.md", "Evaluation"),
    ("06-using-forecasts.md", "Using forecasts"),
    ("07-wider-field.md", "Wider field"),
    ("08-reading-list.md", "Reading list"),
    ("data-1-time-zones.md", "Time zones"),
    ("data-2-trading-days.md", "Trading days"),
    ("data-3-coverage.md", "Coverage"),
    ("data-4-sampling-grids.md", "Grids"),
    ("data-5-ticks-bid-mid.md", "Ticks"),
]


def drill_section() -> list[dict]:
    import re

    out = []
    folder = config.REPO_ROOT / "docs" / "learning"
    for name, label in NOTE_FILES:
        text = (folder / name).read_text()
        pattern = (
            r"\*\*Q\d+\.\*\*\s*(.+?)\n\n<details><summary>Answer</summary>\n\n"
            r"(.+?)\n\n</details>"
        )
        for q, a in re.findall(pattern, text, flags=re.S):
            out.append(
                {
                    "note": label,
                    "file": name,
                    "q": _plain(" ".join(q.split())),
                    "a": _plain(" ".join(a.split())),
                }
            )
    return out


# --------------------------------------------------------------------------
# Learning notes rendered to HTML for the in-page reader
# --------------------------------------------------------------------------

# Code first (left untouched), then display maths, then inline maths.
_TOKENS = r"(```.*?```|`[^`\n]+`)|\$\$(.+?)\$\$|\$([^$\n]+?)\$"


def _mathml(tex: str, display: bool) -> str:
    from latex2mathml.converter import convert

    tex = tex.replace("\\lt", "<").replace("\\gt", ">").strip()
    return convert(tex, display="block" if display else "inline")


def render_note(text: str) -> str:
    """Render one learning note (GitHub-flavoured Markdown with maths) to HTML.

    Maths becomes MathML, which browsers draw natively, so the page needs no
    external script. Links to other notes are kept as bare file names (the page
    opens those in the reader); other relative links point into ``docs/``.
    """
    import re

    import markdown

    maths: list[str] = []

    def protect(m: re.Match) -> str:
        if m.group(1):
            return m.group(1)
        display = m.group(2) is not None
        maths.append(_mathml(m.group(2) if display else m.group(3), display))
        kind = "D" if display else "I"
        return f"MATHX{kind}{len(maths) - 1}X"

    text = re.sub(_TOKENS, protect, text, flags=re.S)
    text = text.replace("<details>", '<details markdown="1">')
    html = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "md_in_html", "sane_lists", "toc"],
    )
    html = re.sub(
        r"<p>\s*MATHXD(\d+)X\s*</p>",
        lambda m: f'<div class="math">{maths[int(m.group(1))]}</div>',
        html,
    )
    html = re.sub(r"MATHX[DI](\d+)X", lambda m: maths[int(m.group(1))], html)

    notes = {name for name, _ in NOTE_FILES}

    def link(m: re.Match) -> str:
        href = m.group(1)
        if href.startswith(("http", "#", "mailto:")) or href.split("#")[0] in notes:
            return m.group(0)
        return f'href="../docs/learning/{href}"'

    return re.sub(r'href="([^"]+)"', link, html)


def notes_section() -> dict:
    folder = config.REPO_ROOT / "docs" / "learning"
    return {name: render_note((folder / name).read_text()) for name, _ in NOTE_FILES}


def build() -> dict:
    return _clean(
        {
            "built": str(date.today()),
            "data": data_section(),
            "measures": measures_section(),
            "models": models_section(),
            "results": results_section(),
            "voltarget": voltarget_section(),
            "drill": drill_section(),
            "notes": notes_section(),
        }
    )


def main() -> None:
    site = config.REPO_ROOT / "site"
    payload = json.dumps(build(), separators=(",", ":"))
    template = (site / "template.html").read_text()
    html = template.replace("/*__DATA__*/null", payload)
    (site / "index.html").write_text(html)
    kb = len(html.encode()) / 1024
    print(f"Wrote {site / 'index.html'} ({kb:,.0f} KB)")


if __name__ == "__main__":
    main()
