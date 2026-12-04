"""Step 6: static PNG charts of the Phase I and Phase II results (for the README, slides and video).

Run:  .venv\\Scripts\\python.exe -I scripts\\06_make_figures.py
Output: figures/*.png, data/processed/saturation_summary.csv
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"

HORVATH, HANNUM = "#2a78d6", "#eb6834"
NEUTRAL, INK, INK2, MUTED, GRID, SURFACE = "#c3c2b7", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#fcfcfb"
UP, DOWN = "#1d9a6c", "#b8407a"
COLORS = {"Horvath": HORVATH, "Hannum": HANNUM}
BIG_ERROR = 8
YEARS_PER_UNIT = {"Horvath": 21.0, "Hannum": 1.0}
HORVATH_INTERCEPT = 0.695507258
YOUNG_BELOW, OLD_FROM = 60, 70

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 12,
    "axes.edgecolor": NEUTRAL, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "legend.labelcolor": INK2,
})


def save(fig, name):
    fig.savefig(FIG / name, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", name)


def pred_vs_real(d):
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.2), sharey=True)
    for ax, clock in zip(axes, ["Horvath", "Hannum"]):
        p = d[f"{clock.lower()}_pred"]
        big = (p - d.age).abs() > BIG_ERROR
        ax.fill_between([10, 110], [10 - BIG_ERROR, 110 - BIG_ERROR], [10 + BIG_ERROR, 110 + BIG_ERROR], color=GRID, alpha=.6, lw=0)
        ax.plot([10, 110], [10, 110], ls="--", color=MUTED, lw=1.5)
        ax.scatter(d.age[~big], p[~big], s=16, color=NEUTRAL, edgecolor=SURFACE, lw=.5, label=f"within {BIG_ERROR} y")
        ax.scatter(d.age[big], p[big], s=22, color=COLORS[clock], edgecolor=SURFACE, lw=.5, label=f"off by > {BIG_ERROR} y ({big.mean():.0%})")
        mae = (p - d.age).abs().mean()
        ax.set_title(f"{clock}: MAE {mae:.1f} y, bias {(p - d.age).mean():+.1f} y")
        ax.set_xlim(10, 110); ax.set_ylim(10, 110); ax.set_aspect("equal")
        ax.set_xlabel("Real (chronological) age")
        ax.legend(loc="upper left")
    axes[0].set_ylabel("Predicted age")
    fig.suptitle("Where is the clock wrong? Predicted vs. real age, GSE40279 (n = 656)", x=.07, ha="left", fontsize=16, fontweight="bold", color=INK)
    save(fig, "fig1_predicted_vs_real.png")


def residual_by_age(d):
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.axhline(0, color=NEUTRAL, lw=2)
    for clock in ["Horvath", "Hannum"]:
        r = d[f"{clock.lower()}_residual"]
        ax.scatter(d.age, r, s=10, color=COLORS[clock], alpha=.18, lw=0)
        b = d.assign(r=r, band=(d.age // 5) * 5).groupby("band").r.agg(["mean", "size"]).query("size >= 5")
        ax.plot(b.index + 2.5, b["mean"], color=COLORS[clock], lw=2.5, marker="o", ms=6, mec=SURFACE, mew=1.5)
        ax.annotate(clock, (b.index[-1] + 2.5, b["mean"].iloc[-1]), xytext=(8, 0), textcoords="offset points", va="center", color=INK2)
        slope = np.polyfit(d.age, r, 1)[0] * 10
        ax.plot([], [], color=COLORS[clock], lw=2.5, label=f"{clock}: mean per 5-y band ({slope:+.1f} y per decade)")
    ax.set_ylim(-30, 30)
    ax.set_xlabel("Real age"); ax.set_ylabel("Residual = predicted − real (years)")
    ax.set_title("Both clocks lose ~2 years per decade: young people are over-, old people under-estimated")
    ax.legend(loc="lower left")
    save(fig, "fig2_residual_by_age.png")


def mae_by_band(s):
    t = s.query("group_by == 'age_band'")
    order = ["<40", "40-49", "50-59", "60-69", "70-79", "80+"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    x = np.arange(len(order)); w = .38
    for i, clock in enumerate(["Horvath", "Hannum"]):
        g = t[t.clock == clock].set_index("group").loc[order]
        for ax, col in zip(axes, ["mae", "bias_mean_residual"]):
            bars = ax.bar(x + (i - .5) * w, g[col], w - .04, color=COLORS[clock], label=clock)
            ax.bar_label(bars, fmt="%+.1f" if col != "mae" else "%.1f", padding=3, fontsize=9, color=INK2)
    for ax, title in zip(axes, ["Mean absolute error (years)", "Bias = mean residual (years)"]):
        ax.set_xticks(x, order); ax.set_xlabel("Age band"); ax.set_title(title); ax.grid(axis="x", visible=False)
    axes[1].axhline(0, color=NEUTRAL, lw=1.5)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=2, bbox_to_anchor=(1, 1.06))
    fig.suptitle("Error per age band", x=.07, y=1.04, ha="left", fontsize=16, fontweight="bold", color=INK)
    save(fig, "fig3_error_by_age_band.png")


def perturbation(p):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    for clock in ["Horvath", "Hannum"]:
        n = p[(p.clock == clock) & (p.drop_frac == 0)]
        m = p[(p.clock == clock) & (p.noise_sd == 0)]
        axes[0].plot(n.noise_sd, n.mae, color=COLORS[clock], lw=2.5, marker="o", ms=6, mec=SURFACE, mew=1.5, label=clock)
        axes[1].plot(m.drop_frac * 100, m.mae, color=COLORS[clock], lw=2.5, marker="o", ms=6, mec=SURFACE, mew=1.5, label=clock)
    axes[0].axvspan(0.01, 0.02, color=GRID, alpha=.8, lw=0)
    axes[0].text(0.015, 1, "typical\narray noise", ha="center", color=INK2, fontsize=10)
    axes[0].set_xlabel("Gaussian noise added to every beta value (SD)")
    axes[1].set_xlabel("CpGs missing, replaced by CpG median (%)")
    axes[0].set_ylabel("Mean absolute error (years)")
    axes[0].set_title("Measurement noise"); axes[1].set_title("Missing CpGs")
    axes[0].set_ylim(0, None); axes[0].legend(loc="upper left")
    fig.suptitle("How stable are the predictions? (mean of 20 random draws per setting)", x=.07, ha="left", fontsize=16, fontweight="bold", color=INK)
    save(fig, "fig4_perturbation_stability.png")


def plate_effect(d):
    plates = sorted(d.plate.unique())
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1, 1.3]})
    a = d.groupby("plate").age.mean().loc[plates]
    hisp = d.groupby("plate").ethnicity.agg(lambda s: (s == "Hispanic - Mexican").mean()).loc[plates]
    bars = axes[0].bar([str(p) for p in plates], a, color=[NEUTRAL if h == 0 else INK2 for h in hisp])
    axes[0].bar_label(bars, fmt="%.0f", padding=3, fontsize=9, color=INK2)
    axes[0].set_title("Mean age per plate (dark = Hispanic plates)")
    axes[0].set_xlabel("Plate"); axes[0].set_ylabel("Mean real age"); axes[0].grid(axis="x", visible=False)
    x = np.arange(len(plates)); w = .38
    for i, clock in enumerate(["Horvath", "Hannum"]):
        v = d.groupby("plate")[f"{clock.lower()}_age_accel_resid"].mean().loc[plates]
        axes[1].bar(x + (i - .5) * w, v, w - .04, color=COLORS[clock], label=clock)
    axes[1].axhline(0, color=NEUTRAL, lw=1.5)
    axes[1].set_xticks(x, [str(p) for p in plates]); axes[1].set_xlabel("Plate"); axes[1].grid(axis="x", visible=False)
    axes[1].set_ylabel("Age-adjusted residual (years)")
    axes[1].set_title("After removing the age trend: ±3 y batch effect")
    axes[1].legend(loc="lower left")
    save(fig, "fig5_plate_batch_effect.png")


def load_betas(ids):
    b = pd.read_csv(PROC / "clock_cpg_betas.csv", index_col="cpg")[ids]
    return b.T.fillna(b.median(axis=1)).T


def saturation_slopes(sat):
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.2))
    for ax, (clock, df) in zip(axes, sat.groupby("clock", sort=False)):
        lim = df[["slope_young", "slope_old"]].abs().to_numpy().max() * 1.1
        ax.plot([-lim, lim], [-lim, lim], ls="--", color=MUTED, lw=1.2, label="no change after 70")
        ax.fill_between([-lim, 0, lim], [-lim / 2, 0, 0], [0, 0, lim / 2], color=GRID, alpha=.8, lw=0,
                        label="saturation zone (same sign, < half)")
        size = 10 + 400 * df.importance / sat.importance.max()
        for flag, color, label in [(False, NEUTRAL, "keeps changing"), (True, COLORS[clock], "saturates")]:
            g = df.saturates == flag
            ax.scatter(df.slope_young[g], df.slope_old[g], s=size[g], color=color, edgecolor=SURFACE, lw=.5,
                       label=f"{label} ({g.sum()})")
        top = df[df.saturates].nlargest(3, "importance")
        for r, offset in zip(top.itertuples(), [(8, 8), (8, -16), (8, 22)]):
            ax.annotate(r.cpg, (r.slope_young, r.slope_old), xytext=offset, textcoords="offset points", fontsize=9, color=INK2)
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_aspect("equal")
        ax.set_xlabel(f"Slope under {YOUNG_BELOW} (beta per decade)")
        ax.set_title(f"{clock}: {df.saturates.sum()} of {len(df)} CpGs saturate")
        ax.legend(loc="upper left", fontsize=9)
    axes[0].set_ylabel(f"Slope at {OLD_FROM}+ (beta per decade)")
    fig.suptitle("Do the clock CpGs stop changing in old age? (dot size = importance for the clock)",
                 x=.07, ha="left", fontsize=16, fontweight="bold", color=INK)
    save(fig, "fig6_saturation_slopes.png")


def saturating_cpgs(sat, betas, age):
    top = sat[sat.saturates].sort_values("importance", ascending=False).drop_duplicates("cpg").head(3)
    young, old = age < YOUNG_BELOW, age >= OLD_FROM
    fig, axes = plt.subplots(1, len(top), figsize=(15, 5), sharex=True)
    for ax, r in zip(np.atleast_1d(axes), top.itertuples()):
        b = betas.loc[r.cpg]
        ax.axvspan(YOUNG_BELOW, OLD_FROM, color=GRID, alpha=.6, lw=0)
        ax.scatter(age, b, s=8, color=NEUTRAL, lw=0)
        band = b.groupby((age // 5) * 5).agg(["mean", "size"]).query("size >= 3")
        ax.plot(band.index + 2.5, band["mean"], color=INK, lw=2, marker="o", ms=4, label="mean per 5-y band")
        for mask, slope, ls, label in [(young, r.slope_young, "--", f"fit under {YOUNG_BELOW}"),
                                       (old, r.slope_old, ":", f"fit {OLD_FROM}+")]:
            a = age[mask]
            xs = np.array([a.min(), a.max()])
            ax.plot(xs, b[mask].mean() + slope * (xs - a.mean()) / 10, color=COLORS[r.clock], lw=2.5, ls=ls, label=label)
        ax.set_title(f"{r.cpg} ({r.clock}, weight {r.weight:+.3g})", fontsize=12)
        ax.set_xlabel("Real age")
        ax.text(.02, .03, f"old slope keeps {r.slope_old / r.slope_young:.0%} of young slope",
                transform=ax.transAxes, fontsize=10, color=INK2)
    np.atleast_1d(axes)[0].set_ylabel("Methylation (beta)")
    np.atleast_1d(axes)[0].legend(loc="upper left", fontsize=9)
    fig.suptitle("The three most important saturating CpGs flatten after 70",
                 x=.07, y=1.02, ha="left", fontsize=16, fontweight="bold", color=INK)
    save(fig, "fig7_saturating_cpgs.png")


def waterfall_85plus(d, betas, sat, top_n=15):
    w = pd.read_csv(ROOT / "data" / "clock_weights" / "Horvath1.csv").set_index("CpGmarker")["CoefficientTraining"]
    w = w.loc[w.index.intersection(betas.index)]
    old = d[d.age >= 85]
    person = old.loc[(old.horvath_residual - old.horvath_residual.median()).abs().idxmin()]
    mean = betas.loc[w.index].mean(axis=1)
    contrib = (21 * w * (betas.loc[w.index, person.sample_id] - mean)).sort_values(key=abs, ascending=False)
    shown = pd.concat([contrib.head(top_n), pd.Series({f"other {len(contrib) - top_n} CpGs": contrib.iloc[top_n:].sum()})])
    average = 21 * (HORVATH_INTERCEPT + (w * mean).sum()) + 20
    saturating = set(sat.query("clock == 'Horvath' and saturates").cpg)

    fig, ax = plt.subplots(figsize=(11, 7.5))
    run = average
    labels = ["average person"]
    ax.scatter([average], [0], s=60, color=MUTED, zorder=3)
    for k, (cpg, v) in enumerate(shown.items(), start=1):
        ax.barh(k, v, left=run, height=.7, color=UP if v >= 0 else DOWN,
                edgecolor=INK if cpg in saturating else "none", lw=1.5)
        run += v
        labels.append(f"{cpg} (saturates)" if cpg in saturating else cpg)
    labels.append("Horvath prediction")
    ax.scatter([person.horvath_pred], [len(labels) - 1], s=60, color=HORVATH, zorder=3)
    ax.axvline(person.age, color=INK, ls="--", lw=1.5)
    ax.text(person.age - .3, len(labels) - 1, f"real age {person.age:.0f}", ha="right", va="center", fontsize=10, color=INK)
    ax.set_yticks(range(len(labels)), labels, fontsize=9)
    ax.invert_yaxis()
    ax.use_sticky_edges = False
    ax.margins(x=.03)
    ax.set_xlabel("Predicted age (years)")
    ax.grid(axis="y", visible=False)
    ax.set_title(f"Typical 85+ person ({person.sample_id}, {person.age:.0f} y): Horvath predicts "
                 f"{person.horvath_pred:.1f} y ({person.horvath_residual:+.1f} y)")
    ax.text(0, -.12, "Each bar = 21 × weight × (beta − mean beta). Outlined bars are saturating CpGs.",
            transform=ax.transAxes, fontsize=10, color=INK2)
    save(fig, "fig8_waterfall_85plus.png")


def saturation_summary(sat, d):
    rows = []
    for clock, df in sat.groupby("clock", sort=False):
        k = YEARS_PER_UNIT[clock]
        s = df[df.saturates]
        young, old = (df.weight * k * df.slope_young).sum(), (df.weight * k * df.slope_old).sum()
        drop_sat = (s.weight * k * (s.slope_young - s.slope_old)).sum()
        resid = d.groupby("age_band")[f"{clock.lower()}_residual"].mean()
        rows.append({
            "clock": clock, "cpgs": len(df), "saturating": len(s),
            "weight_share": s.weight.abs().sum() / df.weight.abs().sum(),
            "pred_slope_young": young, "pred_slope_old": old, "slope_drop": young - old,
            "drop_from_saturating": drop_sat, "share_of_drop": drop_sat / (young - old),
            "bias_70_79": resid["70-79"], "bias_80plus": resid["80+"],
        })
    out = pd.DataFrame(rows)
    out.round(4).to_csv(PROC / "saturation_summary.csv", index=False)
    print("wrote saturation_summary.csv")
    for r in out.itertuples():
        print(f"{r.clock}: {r.saturating}/{r.cpgs} CpGs saturate ({r.weight_share:.0%} of |weight|); "
              f"prediction rises {r.pred_slope_young:.2f} y/decade under {YOUNG_BELOW} vs {r.pred_slope_old:.2f} at {OLD_FROM}+; "
              f"saturating CpGs cause {r.drop_from_saturating:.2f} of the {r.slope_drop:.2f} y/decade drop ({r.share_of_drop:.0%})")


def main():
    FIG.mkdir(exist_ok=True)
    d = pd.read_csv(PROC / "clock_predictions.csv")
    pred_vs_real(d)
    residual_by_age(d)
    mae_by_band(pd.read_csv(PROC / "summary_metrics.csv"))
    perturbation(pd.read_csv(PROC / "perturbation_results.csv"))
    plate_effect(d)

    sat = pd.read_csv(PROC / "cpg_saturation.csv")
    betas = load_betas(d.sample_id)
    age = d.set_index("sample_id").age
    saturation_slopes(sat)
    saturating_cpgs(sat, betas, age)
    waterfall_85plus(d, betas, sat)
    saturation_summary(sat, d)


if __name__ == "__main__":
    main()
