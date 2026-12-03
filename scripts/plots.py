from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"

C1, C2 = "#2a78d6", "#eb6834"
COLS = {"Horvath": C1, "Hannum": C2}
NEU = "#c3c2b7"
INK = "#0b0b0b"
INK2 = "#52514e"
MUTE = "#898781"
GRID = "#e1e0d9"
BG = "#fcfcfb"
CUT = 8

plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
    "font.family": ["DejaVu Sans"], "font.size": 12,
    "axes.edgecolor": NEU, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "xtick.color": MUTE, "ytick.color": MUTE, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "legend.labelcolor": INK2,
})


def dump(fig, name):
    fig.savefig(FIG / name, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(name)


def scatter_pred(df):
    fig, axs = plt.subplots(1, 2, figsize=(13, 6.2), sharey=True)
    for ax, clk in zip(axs, ["Horvath", "Hannum"]):
        p = df[f"{clk.lower()}_pred"]
        bad = (p - df.age).abs() > CUT
        ax.fill_between([10, 110], [10 - CUT, 110 - CUT], [10 + CUT, 110 + CUT],
                         color=GRID, alpha=.6, lw=0)
        ax.plot([10, 110], [10, 110], ls="--", color=MUTE, lw=1.5)
        ax.scatter(df.age[~bad], p[~bad], s=16, color=NEU, edgecolor=BG, lw=.5,
                   label=f"within {CUT} y")
        ax.scatter(df.age[bad], p[bad], s=22, color=COLS[clk], edgecolor=BG, lw=.5,
                   label=f"> {CUT} y ({bad.mean():.0%})")
        mae = (p - df.age).abs().mean()
        ax.set_title(f"{clk}: MAE {mae:.1f} y, bias {(p - df.age).mean():+.1f} y")
        ax.set_xlim(10, 110)
        ax.set_ylim(10, 110)
        ax.set_aspect("equal")
        ax.set_xlabel("Real age")
        ax.legend(loc="upper left")
    axs[0].set_ylabel("Predicted age")
    fig.suptitle("Predicted vs real age (n=656)", x=.07, ha="left", fontsize=16,
                 fontweight="bold", color=INK)
    dump(fig, "fig1_predicted_vs_real.png")


def residual_age(df):
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.axhline(0, color=NEU, lw=2)
    for clk in ["Horvath", "Hannum"]:
        r = df[f"{clk.lower()}_residual"]
        ax.scatter(df.age, r, s=10, color=COLS[clk], alpha=.18, lw=0)
        b = df.assign(r=r, band=(df.age // 5) * 5).groupby("band").r.agg(["mean", "size"])
        b = b.query("size >= 5")
        ax.plot(b.index + 2.5, b["mean"], color=COLS[clk], lw=2.5, marker="o", ms=6,
                mec=BG, mew=1.5)
        ax.annotate(clk, (b.index[-1] + 2.5, b["mean"].iloc[-1]), xytext=(8, 0),
                    textcoords="offset points", va="center", color=INK2)
        slope = np.polyfit(df.age, r, 1)[0] * 10
        ax.plot([], [], color=COLS[clk], lw=2.5, label=f"{clk}: {slope:+.1f} y / decade")
    ax.set_ylim(-30, 30)
    ax.set_xlabel("Real age")
    ax.set_ylabel("Residual (pred - real)")
    ax.set_title("Age-dependent bias")
    ax.legend(loc="lower left")
    dump(fig, "fig2_residual_by_age.png")


def by_band(sm):
    t = sm.query("group_by == 'age_band'")
    order = ["<40", "40-49", "50-59", "60-69", "70-79", "80+"]
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.2))
    x = np.arange(len(order))
    w = .38
    for i, clk in enumerate(["Horvath", "Hannum"]):
        g = t[t.clock == clk].set_index("group").loc[order]
        for ax, col in zip(axs, ["mae", "bias_mean_residual"]):
            bars = ax.bar(x + (i - .5) * w, g[col], w - .04, color=COLS[clk], label=clk)
            ax.bar_label(bars, fmt="%+.1f" if col != "mae" else "%.1f",
                         padding=3, fontsize=9, color=INK2)
    for ax, title in zip(axs, ["MAE (years)", "Bias (years)"]):
        ax.set_xticks(x, order)
        ax.set_xlabel("Age band")
        ax.set_title(title)
        ax.grid(axis="x", visible=False)
    axs[1].axhline(0, color=NEU, lw=1.5)
    h, lab = axs[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper right", ncol=2, bbox_to_anchor=(1, 1.06))
    fig.suptitle("Error by age band", x=.07, y=1.04, ha="left", fontsize=16,
                 fontweight="bold", color=INK)
    dump(fig, "fig3_error_by_age_band.png")


def noise_plot(p):
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    for clk in ["Horvath", "Hannum"]:
        n = p[(p.clock == clk) & (p.drop_frac == 0)]
        m = p[(p.clock == clk) & (p.noise_sd == 0)]
        axs[0].plot(n.noise_sd, n.mae, color=COLS[clk], lw=2.5, marker="o", ms=6,
                    mec=BG, mew=1.5, label=clk)
        axs[1].plot(m.drop_frac * 100, m.mae, color=COLS[clk], lw=2.5, marker="o", ms=6,
                    mec=BG, mew=1.5, label=clk)
    axs[0].axvspan(0.01, 0.02, color=GRID, alpha=.8, lw=0)
    axs[0].text(0.015, 1, "typical\nnoise", ha="center", color=INK2, fontsize=10)
    axs[0].set_xlabel("Noise SD")
    axs[1].set_xlabel("Missing CpGs (%)")
    axs[0].set_ylabel("MAE (years)")
    axs[0].set_title("Measurement noise")
    axs[1].set_title("Missing CpGs")
    axs[0].set_ylim(0, None)
    axs[0].legend(loc="upper left")
    fig.suptitle("Stability (20 repeats)", x=.07, ha="left", fontsize=16,
                 fontweight="bold", color=INK)
    dump(fig, "fig4_perturbation_stability.png")


def plate_plot(df):
    plates = sorted(df.plate.unique())
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1, 1.3]})
    a = df.groupby("plate").age.mean().loc[plates]
    hisp = df.groupby("plate").ethnicity.agg(lambda s: (s == "Hispanic - Mexican").mean()).loc[plates]
    bars = axs[0].bar([str(p) for p in plates], a,
                      color=[NEU if h == 0 else INK2 for h in hisp])
    axs[0].bar_label(bars, fmt="%.0f", padding=3, fontsize=9, color=INK2)
    axs[0].set_title("Mean age per plate (dark = Hispanic)")
    axs[0].set_xlabel("Plate")
    axs[0].set_ylabel("Mean real age")
    axs[0].grid(axis="x", visible=False)
    x = np.arange(len(plates))
    w = .38
    for i, clk in enumerate(["Horvath", "Hannum"]):
        v = df.groupby("plate")[f"{clk.lower()}_age_accel_resid"].mean().loc[plates]
        axs[1].bar(x + (i - .5) * w, v, w - .04, color=COLS[clk], label=clk)
    axs[1].axhline(0, color=NEU, lw=1.5)
    axs[1].set_xticks(x, [str(p) for p in plates])
    axs[1].set_xlabel("Plate")
    axs[1].grid(axis="x", visible=False)
    axs[1].set_ylabel("Age-adj residual")
    axs[1].set_title("Batch effect after age adjustment")
    axs[1].legend(loc="lower left")
    dump(fig, "fig5_plate_batch_effect.png")


def main():
    FIG.mkdir(exist_ok=True)
    df = pd.read_csv(PROC / "clock_predictions.csv")
    scatter_pred(df)
    residual_age(df)
    by_band(pd.read_csv(PROC / "summary_metrics.csv"))
    noise_plot(pd.read_csv(PROC / "perturbation_results.csv"))
    plate_plot(df)


if __name__ == "__main__":
    main()
