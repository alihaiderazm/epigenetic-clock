from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"

PRED_FILE = PROCESSED / "clock_predictions.csv"
CONTRAST_FILE = PROCESSED / "group_contrast_age80.csv"
SATURATION_FILE = PROCESSED / "cpg_saturation.csv"

OUT_SAT = PROCESSED / "explanation_saturation.csv"
OUT_PLATE = PROCESSED / "explanation_plate.csv"
OUT_AGE = PROCESSED / "explanation_age_bands.csv"
OUT_FIG = FIGURES / "fig_error_by_age.png"

CLOCKS = {"Horvath": "horvath_residual", "Hannum": "hannum_residual"}
TOP_N = 15
BAD_MIN_AGE = 80
BAD_UNDERESTIMATE = 8.0
FALLBACK_UNDERESTIMATE = 5.0
GOOD_MAX_ABS_ERROR = 3.0
MIN_GROUP_SIZE = 10
N_PERM = 10000
SEED = 42

COLOR_DOWN = "#b8407a"
COLOR_UP = "#1d9a6c"
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e5e5e5"


def check_saturation():
    print("=" * 72 + "\nA  SATURATION: are my top CpGs saturating (script 07)?\n" + "=" * 72)
    if not SATURATION_FILE.exists():
        print("cpg_saturation.csv not found - run script 07 first (Ali's part). Skipped.")
        return
    sat = pd.read_csv(SATURATION_FILE)
    con = pd.read_csv(CONTRAST_FILE)
    sat["saturates"] = (sat["saturates"].astype(str).str.strip().str.lower()
                        .isin(["true", "1", "yes", "y"]))
    for df in (sat, con):
        df["clock_key"] = df["clock"].astype(str).str.strip().str.lower()
    keep = [c for c in ["cpg", "clock_key", "saturates", "slope_young", "slope_old"]
            if c in sat.columns]
    m = con.merge(sat[keep], on=["cpg", "clock_key"], how="left")

    rows = []
    for clock in CLOCKS:
        c = m[m["clock_key"] == clock.lower()].sort_values("rank")
        if c.empty:
            continue
        top = c.head(TOP_N)
        rows.append({"clock": clock, "top_n": len(top),
                     "saturating_in_top": int(top["saturates"].sum()),
                     "share_top": round(top["saturates"].mean(), 3),
                     "share_all_clock_cpgs": round(c["saturates"].mean(), 3)})
        print(f"{clock}: {int(top['saturates'].sum())} of {len(top)} top CpGs saturate "
              f"({top['saturates'].mean():.0%}) vs. {c['saturates'].mean():.0%} of all "
              f"{len(c)} clock CpGs")
    pd.DataFrame(rows).to_csv(OUT_SAT, index=False)
    print(f"-> {OUT_SAT.relative_to(ROOT)}")


def chi2_stat(plate_idx, is_bad, n_plates):
    table = np.zeros((n_plates, 2))
    np.add.at(table, (plate_idx, is_bad.astype(int)), 1)
    table = table[table.sum(axis=1) > 0]
    expected = table.sum(axis=1)[:, None] * table.sum(axis=0)[None, :] / table.sum()
    return float(((table - expected) ** 2 / expected).sum())


def check_plate(pred):
    print("\n" + "=" * 72 + "\nB  PLATE: underestimated 80+ vs. well-predicted 80+\n" + "=" * 72)
    rng = np.random.default_rng(SEED)
    rows = []
    for clock, col in CLOCKS.items():
        old = pred[pred["age"] >= BAD_MIN_AGE]
        thr = BAD_UNDERESTIMATE
        if (old[col] < -thr).sum() < MIN_GROUP_SIZE:
            thr = FALLBACK_UNDERESTIMATE
        bad = old[col] < -thr
        good = old[col].abs() < GOOD_MAX_ABS_ERROR
        g = old[bad | good]
        is_bad = (g[col] < -thr).to_numpy()
        if min(is_bad.sum(), (~is_bad).sum()) < 3:
            print(f"{clock}: groups too small - skipped.")
            continue
        plate_idx, _ = pd.factorize(g["plate"])
        n_plates = plate_idx.max() + 1
        obs = chi2_stat(plate_idx, is_bad, n_plates)
        hits = sum(chi2_stat(plate_idx, rng.permutation(is_bad), n_plates) >= obs
                   for _ in range(N_PERM))
        p = (hits + 1) / (N_PERM + 1)
        rows.append({"clock": clock, "bad_threshold_years": thr,
                     "n_bad": int(is_bad.sum()), "n_good": int((~is_bad).sum()),
                     "p_value": round(p, 3)})
        print(f"{clock}: n_bad = {is_bad.sum()}, n_good = {(~is_bad).sum()}, "
              f"permutation p = {p:.3f}")
    pd.DataFrame(rows).to_csv(OUT_PLATE, index=False)
    print(f"-> {OUT_PLATE.relative_to(ROOT)}")


def band_key(b):
    s = str(b)
    if s.startswith("<"):
        return 0
    digits = "".join(ch for ch in s if ch.isdigit())[:2]
    return int(digits) if digits else 999


def check_age(pred):
    print("\n" + "=" * 72 + "\nC  REGRESSION TO THE MEAN: mean error by age band\n" + "=" * 72)
    t = pred.groupby("age_band").agg(
        n=("age", "size"),
        horvath_mean_error=("horvath_residual", "mean"),
        hannum_mean_error=("hannum_residual", "mean")).round(2)
    t = t.loc[sorted(t.index, key=band_key)]
    t.to_csv(OUT_AGE)
    print(t.to_string())
    slopes = {}
    for clock, col in CLOCKS.items():
        slopes[clock] = np.polyfit(pred["age"], pred[col], 1)[0] * 10
        print(f"{clock}: error changes by {slopes[clock]:+.2f} years per decade of age")
    print(f"-> {OUT_AGE.relative_to(ROOT)}")
    plot_age(t, slopes)


def plot_age(t, slopes):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    labels = [str(b) for b in t.index]
    for ax, (clock, col) in zip(axes, (("Horvath", "horvath_mean_error"),
                                       ("Hannum", "hannum_mean_error"))):
        vals = t[col].to_numpy()[::-1]
        ax.barh(labels[::-1], vals, color=[COLOR_UP if v >= 0 else COLOR_DOWN for v in vals],
                height=0.65)
        ax.axvline(0, color=TEXT_SECONDARY, linewidth=0.8)
        for y, v in enumerate(vals):
            ax.text(v + (0.25 if v >= 0 else -0.25), y, f"{v:+.1f}", va="center",
                    ha="left" if v >= 0 else "right", fontsize=9, color=TEXT_PRIMARY)
        lim = max(abs(t[["horvath_mean_error", "hannum_mean_error"]]).max()) * 1.25
        ax.set_xlim(-lim, lim)
        ax.set_title(f"{clock} clock", loc="left", fontsize=12, weight="bold",
                     color=TEXT_PRIMARY, pad=20)
        ax.text(0, 1.02, f"{slopes[clock]:+.1f} years per decade of age",
                transform=ax.transAxes, fontsize=9, color=TEXT_SECONDARY)
        ax.set_xlabel("mean error, predicted - real age (years)", fontsize=9,
                      color=TEXT_SECONDARY)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
    axes[0].set_ylabel("age band", fontsize=9, color=TEXT_SECONDARY)
    handles = [plt.Rectangle((0, 0), 1, 1, color=COLOR_DOWN),
               plt.Rectangle((0, 0), 1, 1, color=COLOR_UP)]
    fig.legend(handles, ["predicted too young", "predicted too old"], loc="lower center",
               ncol=2, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.01))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(OUT_FIG, dpi=200)
    plt.close(fig)
    print(f"-> {OUT_FIG.relative_to(ROOT)}")


if __name__ == "__main__":
    predictions = pd.read_csv(PRED_FILE)
    check_saturation()
    check_plate(predictions)
    check_age(predictions)
