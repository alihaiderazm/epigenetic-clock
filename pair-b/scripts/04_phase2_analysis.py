"""Phase II (white box), team B: where does the age signal go in old people?

Both clocks are linear, so every prediction splits exactly into per-CpG contributions
w * beta (Horvath: x 21 years, exact for adults over 20). Team B's approach:

  1. Annotation: gene / chromosome / region of every clock CpG (GPL13534).
  2. Breakpoint fit: for every CpG we fit a broken-stick line beta ~ age with a data-chosen
     breakpoint (40-90 y) and keep it only if it beats a straight line clearly (delta BIC > 6).
     This tells us whether a CpG bends, in which direction, and at what age.
  3. Age-signal deficit: we fit each CpG's linear trend on the "linear regime" (age < 65) and
     extrapolate it to older people. Deficit_k = K * w_k * mean(beta - extrapolated beta).
     For a linear clock the deficits add up exactly to (mean prediction - extrapolated prediction),
     so the old-age shortfall splits CpG by CpG, in years.
  4. Figures and visualization/phase2_data.js for phase2_explorer.html.
Needs data/processed from 02_run_clocks.py.
"""
from pathlib import Path
import gzip
import json
import shutil
import urllib.request

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
WDIR = ROOT / "data" / "clock_weights"
FIG = ROOT / "figures"
VIZ = ROOT / "visualization"

GPL = RAW / "GPL13534_annotation.txt.gz"
GPL_URL = "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GPL13534&targ=self&form=text&view=data"

INTERCEPT = 0.695507258
K = {"Horvath": 21.0, "Hannum": 1.0}       # years per unit of the linear score (adults)
BREAKS = np.arange(40, 91)                  # candidate breakpoints (years)
MIN_SIDE = 30                               # at least 30 people on each side of a breakpoint
BIC_GAIN = 6.0                              # "strong" evidence for a bend over a straight line
BEND = 0.5                                  # flattens: slope after keeps < 50 % of slope before
MIN_SLOPE = 0.005                           # slope before must be >= 0.005 beta per decade
LINEAR_MAX = 65                             # linear regime used for the extrapolation
OLD_GROUPS = {"70-79": (70, 80), "80+": (80, 200), "85+": (85, 200)}

UP, DOWN = "#00a07f", "#6a4ce2"             # ahead of / behind the young trend (CVD-checked pair)
INK, INK2, MUTE, NEU, GRID, BG = "#0b0b0b", "#52514e", "#898781", "#c3c2b7", "#e1e0d9", "#fcfcfb"
KIND_COL = {"flattens": DOWN, "steepens": UP, "reverses": "#f2a600", "straight": NEU}


def read_weights():
    return {n: pd.read_csv(WDIR / f).set_index("CpGmarker")["CoefficientTraining"]
            for n, f in [("Horvath", "Horvath1.csv"), ("Hannum", "Hannum.csv")]}


# ---------- 1. annotation ----------
def annotate(cpgs, weights):
    if not GPL.exists():
        print("dl", GPL_URL, "(~70 MB)")
        GPL.parent.mkdir(parents=True, exist_ok=True)
        tmp = GPL.with_suffix(".part")
        with urllib.request.urlopen(GPL_URL, timeout=300) as r, gzip.open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(GPL)
    want, rows, ix = set(cpgs), [], None
    cols = ["ID", "CHR", "MAPINFO", "UCSC_RefGene_Name", "UCSC_RefGene_Group", "Relation_to_UCSC_CpG_Island"]
    with gzip.open(GPL, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if ix is None:
                if line.startswith("ID\t"):
                    head = line.rstrip("\n").split("\t")
                    ix = {c: head.index(c) for c in cols}
                continue
            v = line.rstrip("\n").split("\t")
            if v[0] in want:
                rows.append({k: v[i] if i < len(v) else "" for k, i in ix.items()})
    a = pd.DataFrame(rows).rename(columns=dict(zip(cols, ["cpg", "chr", "position", "gene", "gene_region", "island"])))
    first = lambda s: next((x for x in str(s).split(";") if x), None)
    a["gene"] = a.gene.map(first)                 # first listed gene, as GEO orders them
    a["gene_region"] = a.gene_region.map(first)
    a["island"] = a.island.replace("", None)
    a["position"] = pd.to_numeric(a.position, errors="coerce").astype("Int64")
    a = a.set_index("cpg").reindex(cpgs)
    h, n = weights["Horvath"], weights["Hannum"]
    a.insert(0, "clock", ["both" if c in h.index and c in n.index else "Horvath" if c in h.index else "Hannum" for c in cpgs])
    a.insert(1, "weight_horvath", h.reindex(cpgs).values)
    a.insert(2, "weight_hannum", n.reindex(cpgs).values)
    return a.reset_index()


# ---------- 2. breakpoint fit ----------
def breakpoints(betas, age):
    """Broken-stick fit beta = a + b*age + c*max(0, age - t) per CpG, t chosen by least squares."""
    b = betas.to_numpy(float)                                   # CpGs x people
    n = len(age)
    X1 = np.column_stack([np.ones(n), age])
    lin = np.linalg.lstsq(X1, b.T, rcond=None)
    sse_lin = ((b.T - X1 @ lin[0]) ** 2).sum(axis=0)
    best_sse = np.full(len(b), np.inf)
    best = np.zeros((len(b), 4))                                # t, a, slope before, extra slope
    for t in BREAKS:
        if (age < t).sum() < MIN_SIDE or (age >= t).sum() < MIN_SIDE:
            continue
        X = np.column_stack([np.ones(n), age, np.maximum(0, age - t)])
        coef = np.linalg.lstsq(X, b.T, rcond=None)[0]
        sse = ((b.T - X @ coef) ** 2).sum(axis=0)
        better = sse < best_sse
        best_sse[better] = sse[better]
        best[better] = np.column_stack([np.full(better.sum(), t), coef[0, better], coef[1, better], coef[2, better]])
    bic = lambda sse, k: n * np.log(sse / n) + k * np.log(n)
    d = pd.DataFrame({
        "breakpoint": best[:, 0],
        "intercept": best[:, 1],
        "slope_before": best[:, 2] * 10,                        # beta per decade
        "slope_after": (best[:, 2] + best[:, 3]) * 10,
        "bic_gain": bic(sse_lin, 2) - bic(best_sse, 4),         # breakpoint counts as a parameter
    }, index=betas.index)
    bent = d.bic_gain > BIC_GAIN
    same = np.sign(d.slope_after) == np.sign(d.slope_before)
    clear = d.slope_before.abs() >= MIN_SLOPE
    d["kind"] = np.select(
        [bent & clear & same & (d.slope_after.abs() < BEND * d.slope_before.abs()),
         bent & clear & ~same,
         bent & (d.slope_after.abs() > d.slope_before.abs())],
        ["flattens", "reverses", "steepens"], "straight")
    return d


# ---------- 3. age-signal deficit ----------
def deficits(betas, age, weights, pred):
    b = betas.to_numpy(float)
    lin = age < LINEAR_MAX
    X = np.column_stack([np.ones(lin.sum()), age[lin]])
    coef = np.linalg.lstsq(X, b[:, lin].T, rcond=None)[0]        # per CpG: a, slope (per year)
    expected = coef[0][:, None] + coef[1][:, None] * age[None, :]
    gap = pd.DataFrame(b - expected, index=betas.index)           # beta minus extrapolated beta
    per, summary = [], []
    for name, w in weights.items():
        g = gap.loc[w.index].to_numpy()
        contrib = K[name] * w.to_numpy()[:, None] * g             # years, per CpG and person
        expected_pred = pred[name] - contrib.sum(axis=0)          # prediction if every CpG kept its young trend
        for grp, (lo, hi) in OLD_GROUPS.items():
            m = (age >= lo) & (age < hi)
            d = pd.DataFrame({"cpg": w.index, "clock": name, "group": grp, "weight": w.values,
                              "deficit": contrib[:, m].mean(axis=1)})
            d = d.reindex(d.deficit.abs().sort_values(ascending=False).index)
            d.insert(3, "rank", range(1, len(d) + 1))
            per.append(d)
            tot = d.deficit.sum()
            neg = d.deficit[d.deficit < 0].sum()
            summary.append({"clock": name, "group": grp, "n": int(m.sum()), "mean_age": age[m].mean(),
                            "mean_error": (pred[name] - age)[m].mean(),
                            "young_trend_error": (expected_pred - age)[m].mean(),
                            "total_deficit": tot, "behind": neg, "ahead": d.deficit[d.deficit > 0].sum(),
                            "top10_share_of_behind": d[d.deficit < 0].head(10).deficit.sum() / neg if neg else np.nan})
    return pd.concat(per), pd.DataFrame(summary), coef


# ---------- 4. figures ----------
def style():
    plt.rcParams.update({
        "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "font.size": 11,
        "axes.edgecolor": NEU, "axes.labelcolor": INK2, "axes.titlecolor": INK, "axes.titlesize": 13,
        "axes.titleweight": "bold", "axes.titlelocation": "left", "xtick.color": MUTE, "ytick.color": MUTE,
        "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})


def save(fig, name):
    fig.savefig(FIG / name, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(name)


def fig_breakpoints(bp, weights, ann):
    """Evidence for a bend (delta BIC) against the best breakpoint age, one dot per clock CpG."""
    gene = ann.set_index("cpg").gene.fillna("intergenic")
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.2))
    for ax, (name, w) in zip(axs, weights.items()):
        d = bp.loc[w.index].assign(wy=w.abs() * K[name])
        size = 8 + 200 * d.wy / d.wy.max()
        ax.axhspan(BIC_GAIN, max(d.bic_gain.max() * 1.08, BIC_GAIN + 4), color="#f1eefc", lw=0)
        ax.axhline(BIC_GAIN, color=INK2, lw=1)
        for kind in ["straight", "steepens", "reverses", "flattens"]:
            k = d[d.kind == kind]
            label = "no clear bend" if kind == "straight" else kind
            ax.scatter(k.breakpoint, k.bic_gain, s=size[k.index], color=KIND_COL[kind], alpha=.6 if kind == "straight" else .9,
                       edgecolor=BG, lw=.6, label=f"{label} ({len(k)})")
        for c, r in d[d.bic_gain > BIC_GAIN].iterrows():
            g = gene.get(c, "intergenic")
            ax.annotate(c if g == "intergenic" else g, (r.breakpoint, r.bic_gain), xytext=(7, -3), textcoords="offset points", fontsize=9.5, color=INK)
        strong = (d.bic_gain > BIC_GAIN).sum()
        ax.set(title=f"{name}: {strong} of {len(d)} CpGs bend clearly", xlabel="best breakpoint age (years)",
               ylabel="evidence for a bend (ΔBIC vs. straight line)", xlim=(38, 92))
        ax.text(39, BIC_GAIN - 1.2, f"strong evidence above (ΔBIC > {BIC_GAIN:g})", ha="left", va="top", fontsize=9.5, color=INK2)
        for h in ax.legend(loc="upper right", bbox_to_anchor=(1, .9), fontsize=9.5, framealpha=.9, frameon=True, edgecolor=GRID).legend_handles:
            h.set_sizes([50])
    fig.suptitle("Do the clock CpGs bend with age? Broken-stick fit per CpG (dot size = |weight| in years)",
                 x=.07, ha="left", fontsize=14, color=INK)
    fig.tight_layout()
    save(fig, "fig6_phase2_bend_evidence.png")


def fig_deficit(defs, summ, ann):
    gene = ann.set_index("cpg").gene.fillna("intergenic")
    fig, axs = plt.subplots(1, 2, figsize=(14, 7))
    for ax, name in zip(axs, ["Horvath", "Hannum"]):
        d = defs[(defs.clock == name) & (defs.group == "80+")].head(15).iloc[::-1]
        s = summ[(summ.clock == name) & (summ.group == "80+")].iloc[0]
        ax.barh([f"{gene.get(c, c)} {c}" for c in d.cpg], d.deficit,
                color=[UP if v >= 0 else DOWN for v in d.deficit], height=.65)
        ax.axvline(0, color=INK2, lw=.8)
        ax.set_title(f"{name}, 80+ (n={s.n}): CpGs add {s.total_deficit:+.1f} y vs. their young trend", fontsize=11)
        ax.set_xlabel("age-signal deficit (years): mean contribution − young-trend contribution")
        ax.tick_params(axis="y", labelsize=9)
    fig.suptitle(f"Which CpGs fall behind their own young-age trend (< {LINEAR_MAX} y) in people over 80?",
                 x=.07, ha="left", fontsize=14, color=INK)
    fig.tight_layout()
    save(fig, "fig7_phase2_age_signal_deficit.png")


def fig_examples(betas, age, bp, ann, weights):
    """beta vs. age with the broken-stick fit for the three flattening CpGs with the largest weight in years."""
    gene = ann.set_index("cpg").gene.fillna("intergenic")
    wy = pd.concat([w.abs() * K[n] for n, w in weights.items()]).groupby(level=0).max()
    top = bp[bp.kind == "flattens"].assign(wy=wy).nlargest(3, "wy")
    fig, axs = plt.subplots(1, len(top), figsize=(5 * len(top), 4.4), sharex=True)
    for ax, (cpg, r) in zip(np.atleast_1d(axs), top.iterrows()):
        ax.scatter(age, betas.loc[cpg], s=9, color=NEU, alpha=.8, edgecolor="none")
        xs = np.array([age.min(), r.breakpoint, age.max()])
        ys = r.intercept + r.slope_before / 10 * xs + (r.slope_after - r.slope_before) / 10 * np.maximum(0, xs - r.breakpoint)
        ax.plot(xs, ys, color=DOWN, lw=2.5)
        ax.axvline(r.breakpoint, color=MUTE, lw=1, ls=":")
        ax.set_title(f"{gene.get(cpg, cpg)} ({cpg})", fontsize=11)
        ax.text(.03, .04, f"bends at {r.breakpoint:.0f} y\n{100 * r.slope_after / r.slope_before:.0f}% of slope kept",
                transform=ax.transAxes, fontsize=9.5, color=INK2)
        ax.set_xlabel("age (years)")
    np.atleast_1d(axs)[0].set_ylabel("methylation (beta)")
    fig.suptitle("Flattening clock CpGs with the largest weight", x=.07, ha="left", fontsize=14, color=INK)
    fig.tight_layout()
    save(fig, "fig8_phase2_flattening_examples.png")


def main():
    pred_df = pd.read_csv(PROC / "clock_predictions.csv")
    betas = pd.read_csv(PROC / "clock_cpg_betas.csv", index_col="cpg")[pred_df.sample_id]
    betas = betas.T.fillna(betas.median(axis=1)).T
    age = pred_df.age.to_numpy(float)
    pred = {"Horvath": pred_df.horvath_pred.to_numpy(), "Hannum": pred_df.hannum_pred.to_numpy()}
    weights = {n: w.loc[w.index.intersection(betas.index)] for n, w in read_weights().items()}
    cpgs = sorted(set(weights["Horvath"].index) | set(weights["Hannum"].index))
    betas = betas.loc[cpgs]

    ann = annotate(cpgs, weights)
    ann.to_csv(PROC / "cpg_annotation.csv", index=False)
    print(f"annotated {ann.gene.notna().sum()} of {len(ann)} CpGs with a gene; "
          f"{(ann.clock == 'both').sum()} CpGs are in both clocks")

    bp = breakpoints(betas, age)
    bp.round(6).rename_axis("cpg").reset_index().to_csv(PROC / "cpg_breakpoints.csv", index=False)
    for name, w in weights.items():
        d = bp.loc[w.index]
        wy = w.abs() * K[name]
        fl = d.kind == "flattens"
        print(f"{name}: " + ", ".join(f"{k} {int((d.kind == k).sum())}" for k in ["flattens", "steepens", "reverses", "straight"])
              + f" | flattening share of |weight| {wy[fl].sum() / wy.sum():.0%}, "
              f"weighted median breakpoint {np.average(d.breakpoint[fl], weights=wy[fl]) if fl.any() else np.nan:.0f} y")

    defs, summ, coef = deficits(betas, age, weights, pred)
    defs.to_csv(PROC / "age_signal_deficit.csv", index=False)
    summ.round(4).to_csv(PROC / "deficit_summary.csv", index=False)
    print(summ.round(2).to_string(index=False))

    style()
    fig_breakpoints(bp, weights, ann)
    fig_deficit(defs, summ, ann)
    fig_examples(betas, age, bp, ann, weights)

    clean = lambda v: None if pd.isna(v) else v
    payload = {
        "annotation": {r.cpg: {"gene": clean(r.gene), "chr": clean(r.chr) or None,
                               "pos": None if pd.isna(r.position) else int(r.position),
                               "region": clean(r.gene_region), "island": clean(r.island)} for r in ann.itertuples()},
        "breakpoints": {c: {"t": int(r.breakpoint), "a": round(r.intercept, 5), "before": round(r.slope_before, 5),
                            "after": round(r.slope_after, 5), "bic": round(r.bic_gain, 1), "kind": r.kind}
                        for c, r in bp.iterrows()},
        "deficitSummary": {f"{r.clock}|{r.group}": {"n": r.n, "meanError": round(r.mean_error, 3),
                                                    "youngTrendError": round(r.young_trend_error, 3),
                                                    "totalDeficit": round(r.total_deficit, 3),
                                                    "behind": round(r.behind, 3), "ahead": round(r.ahead, 3)}
                           for r in summ.itertuples()},
        "linearMax": LINEAR_MAX,
        # 4-decimal predictions (data.js has 2) so the browser recomputes exactly what this script reports
        "pred": {n: [round(float(v), 4) for v in pred[n]] for n in pred},
    }
    (VIZ / "phase2_data.js").write_text("window.PHASE2_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n",
                                        encoding="utf-8")
    print("wrote visualization/phase2_data.js")


if __name__ == "__main__":
    main()
