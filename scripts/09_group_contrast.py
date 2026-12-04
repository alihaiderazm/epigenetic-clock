from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
WEIGHTS_DIR = ROOT / "data" / "clock_weights"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"

BETAS_FILE = PROCESSED / "clock_cpg_betas.csv"
PRED_FILE = PROCESSED / "clock_predictions.csv"
ANNOT_FILE = PROCESSED / "cpg_annotation.csv"
OUT_CSV = PROCESSED / "group_contrast.csv"
OUT_FIG = FIGURES / "fig_group_contrast.png"
OUT_CSV_AM = PROCESSED / "group_contrast_age80.csv"
OUT_FIG_AM = FIGURES / "fig_group_contrast_age80.png"

CLOCKS = {
    "Horvath": ("Horvath1.csv", "horvath_residual", 21.0),
    "Hannum": ("Hannum.csv", "hannum_residual", 1.0),
}

GOOD_MAX_ABS_ERROR = 3.0
BAD_MIN_AGE = 80
BAD_UNDERESTIMATE = 8.0
FALLBACK_UNDERESTIMATE = 5.0
MIN_GROUP_SIZE = 10
MIN_GROUP_HARD = 3
GOOD_FALLBACK_ABS_ERROR = 5.0

TOP_PRINT = 10
TOP_PLOT = 15

COLOR_UP = "#1d9a6c"
COLOR_DOWN = "#b8407a"
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e5e5e5"


def load_weights(filename):
    df = pd.read_csv(WEIGHTS_DIR / filename)
    df = df.rename(columns={"CpGmarker": "cpg", "CoefficientTraining": "weight"})
    df["cpg"] = df["cpg"].astype(str).str.strip()
    df = df[~df["cpg"].str.contains("intercept", case=False)]
    return df.set_index("cpg")["weight"].astype(float)


def load_gene_names():
    if not ANNOT_FILE.exists():
        print("Note: cpg_annotation.csv not found - run script 08 first to get "
              "gene names. Using CpG IDs only.")
        return {}
    ann = pd.read_csv(ANNOT_FILE, dtype={"gene": str})
    return ann.set_index("cpg")["gene"].fillna("").to_dict()


def define_groups(pred, residual_col, age_matched=False):
    err = pred[residual_col]
    old = pred["age"] >= BAD_MIN_AGE
    good_pool = old if age_matched else pd.Series(True, index=pred.index)
    good_thr = GOOD_MAX_ABS_ERROR
    good = pred.index[good_pool & (err.abs() < good_thr)]
    if age_matched and len(good) < MIN_GROUP_SIZE:
        print(f"  Good 80+ group has only {len(good)} people with |error| < "
              f"{GOOD_MAX_ABS_ERROR:g} -> using |error| < "
              f"{GOOD_FALLBACK_ABS_ERROR:g} years (state this in the README).")
        good_thr = GOOD_FALLBACK_ABS_ERROR
        good = pred.index[good_pool & (err.abs() < good_thr)]
    threshold = BAD_UNDERESTIMATE
    bad = pred.index[(pred["age"] >= BAD_MIN_AGE) & (err < -threshold)]
    if len(bad) < MIN_GROUP_SIZE:
        print(f"  Bad group has only {len(bad)} people with threshold "
              f"-{BAD_UNDERESTIMATE:g} years -> using looser threshold "
              f"-{FALLBACK_UNDERESTIMATE:g} years (state this in the README).")
        threshold = FALLBACK_UNDERESTIMATE
        bad = pred.index[(pred["age"] >= BAD_MIN_AGE) & (err < -threshold)]
    return good, bad, threshold, good_thr


def contrast_for_clock(clock, betas, pred, genes, age_matched=False):
    weights_file, residual_col, years_per_unit = CLOCKS[clock]
    w = load_weights(weights_file)
    missing = w.index.difference(betas.index)
    if len(missing):
        print(f"  Warning: {len(missing)} {clock} CpGs missing in betas, skipped.")
    w = w.drop(missing)

    good, bad, threshold, good_thr = define_groups(pred, residual_col,
                                                   age_matched)
    if min(len(good), len(bad)) < MIN_GROUP_HARD:
        print(f"\n{clock}: SKIPPED - n_good = {len(good)}, n_bad = {len(bad)}; "
              f"fewer than {MIN_GROUP_HARD} people in a group, no reliable "
              "comparison possible (report this in the README).")
        return None

    b = betas.loc[w.index]
    centred = b.sub(b.mean(axis=1), axis=0)
    contrib = centred.mul(w, axis=0) * years_per_unit

    mean_good = contrib[good].mean(axis=1)
    mean_bad = contrib[bad].mean(axis=1)

    out = pd.DataFrame({
        "cpg": w.index,
        "clock": clock,
        "gene": [genes.get(c, "") for c in w.index],
        "weight": w.values,
        "mean_good": mean_good.values,
        "mean_bad": mean_bad.values,
    })
    out["difference"] = out["mean_bad"] - out["mean_good"]
    out["n_good"] = len(good)
    out["n_bad"] = len(bad)
    out["bad_threshold_years"] = threshold
    out["good_threshold_years"] = good_thr
    out["good_group"] = f"age {BAD_MIN_AGE}+" if age_matched else "all ages"
    out = out.reindex(out["difference"].abs().sort_values(ascending=False).index)
    out.insert(2, "rank", range(1, len(out) + 1))

    total = out["difference"].sum()
    pred_col = residual_col.replace("residual", "pred")
    gap = pred.loc[bad, pred_col].mean() - pred.loc[good, pred_col].mean()
    abs_all = out["difference"].abs().sum()
    top10_share = out["difference"].head(TOP_PRINT).abs().sum() / abs_all

    who = f"age {BAD_MIN_AGE}+" if age_matched else "all ages"
    print(f"\n{clock}: n_good = {len(good)} ({who}, |error| < {good_thr:g}), "
          f"n_bad = {len(bad)} (age {BAD_MIN_AGE}+, underestimated > {threshold:g})")
    print(f"  Sum of all CpG differences: {total:+.2f} years | "
          f"gap in mean prediction (bad - good): {gap:+.2f} years")
    print(f"  Top {TOP_PRINT} CpGs carry {top10_share:.0%} of the total "
          "absolute difference")
    print(out.head(TOP_PRINT)[["rank", "gene", "cpg", "weight", "mean_good",
                               "mean_bad", "difference"]]
          .to_string(index=False, float_format=lambda v: f"{v:+.3f}"))
    return out


def plot(result, out_fig, age_matched):
    FIGURES.mkdir(parents=True, exist_ok=True)
    clocks = [c for c in CLOCKS if (result["clock"] == c).any()]
    fig, axes = plt.subplots(1, len(clocks), figsize=(6.5 * len(clocks) + 0.5, 7.5),
                             squeeze=False)
    for ax, clock in zip(axes[0], clocks):
        t = result[result["clock"] == clock].head(TOP_PLOT).iloc[::-1]
        labels = [f"{g if g else 'intergenic'} ({c})"
                  for g, c in zip(t["gene"], t["cpg"])]
        colors = [COLOR_UP if d >= 0 else COLOR_DOWN for d in t["difference"]]
        ax.barh(labels, t["difference"], color=colors, height=0.7)
        ax.axvline(0, color=TEXT_SECONDARY, linewidth=0.8)
        n_good, n_bad = int(t["n_good"].iloc[0]), int(t["n_bad"].iloc[0])
        thr = t["bad_threshold_years"].iloc[0]
        gthr = t["good_threshold_years"].iloc[0]
        gwho = t["good_group"].iloc[0]
        ax.set_title(f"{clock} clock", loc="left", color=TEXT_PRIMARY,
                     fontsize=12, weight="bold", pad=36)
        caution = ("  - small group, interpret with caution"
                   if min(n_good, n_bad) < MIN_GROUP_SIZE else "")
        ax.text(0, 1.015,
                f"bad: age {BAD_MIN_AGE}+, underestimated > {thr:g} y "
                f"(n = {n_bad}){caution}\n"
                f"good ({gwho}): |error| < {gthr:g} y (n = {n_good})",
                transform=ax.transAxes, fontsize=8.5, color=TEXT_SECONDARY,
                va="bottom", linespacing=1.4)
        ax.set_xlabel("difference in contribution, bad - good (years)",
                      color=TEXT_SECONDARY, fontsize=9)
        ax.tick_params(colors=TEXT_PRIMARY, labelsize=8.5)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
        lim = max(abs(t["difference"]).max(), 1e-9) * 1.1
        ax.set_xlim(-lim, lim)

    handles = [plt.Rectangle((0, 0), 1, 1, color=COLOR_DOWN),
               plt.Rectangle((0, 0), 1, 1, color=COLOR_UP)]
    fig.legend(handles, ["pulls the old group's prediction down",
                         "pushes the old group's prediction up"],
               loc="lower center", ncol=2, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, 0.05))
    caption = ("Each bar: mean contribution w x (beta - mean beta) in the badly "
               "predicted 80+ group minus the well-predicted group.\n")
    if age_matched:
        caption += "Both groups are 80+, so the bars that pull down are the CpGs that drag old people's predicted age down."
    else:
        caption += ("The good group covers all ages, so the bars mostly show that the bad group is older; "
                    "see fig_group_contrast_age80.png for the age-matched comparison.")
    fig.text(0.5, 0.008, caption, ha="center", fontsize=8.5, color=TEXT_SECONDARY)
    fig.tight_layout(rect=(0, 0.1, 1, 0.97))
    fig.savefig(out_fig, dpi=200)
    plt.close(fig)
    print(f"Figure saved to {out_fig.relative_to(ROOT)}")


if __name__ == "__main__":
    betas = pd.read_csv(BETAS_FILE, index_col=0)
    betas.index = betas.index.astype(str).str.strip()
    pred = pd.read_csv(PRED_FILE).set_index("sample_id")
    pred = pred.loc[pred.index.intersection(betas.columns)]
    betas = betas[pred.index]
    genes = load_gene_names()

    for age_matched, out_csv, out_fig in ((False, OUT_CSV, OUT_FIG),
                                          (True, OUT_CSV_AM, OUT_FIG_AM)):
        title = ("AGE-MATCHED: bad 80+ vs. well-predicted 80+" if age_matched
                 else "AS IN THE PLAN: bad 80+ vs. well-predicted (all ages)")
        print("\n" + "=" * 70 + f"\n{title}\n" + "=" * 70)
        parts = [contrast_for_clock(c, betas, pred, genes, age_matched)
                 for c in CLOCKS]
        parts = [p for p in parts if p is not None]
        if not parts:
            print("No clock had large enough groups - no output written.")
            continue
        result = pd.concat(parts, ignore_index=True)
        result.to_csv(out_csv, index=False)
        print(f"\nC3: wrote {len(result)} rows to {out_csv.relative_to(ROOT)}")
        plot(result, out_fig, age_matched)
