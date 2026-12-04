from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
WEIGHTS = ROOT / "data" / "clock_weights"

YOUNG_BELOW = 60
OLD_FROM = 70
KEEP_RATIO = 0.5
MIN_YOUNG_SLOPE = 0.005
YEARS_PER_UNIT = {"Horvath": 21.0, "Hannum": 1.0}


def slopes(age, betas):
    x = (age - age.mean()) / 10
    y = betas - betas.mean(axis=1, keepdims=True)
    return y @ x / (x @ x)


def main():
    samples = pd.read_csv(PROC / "samples.csv")
    betas = pd.read_csv(PROC / "clock_cpg_betas.csv", index_col="cpg")[samples.sample_id]
    betas = betas.T.fillna(betas.median(axis=1)).T
    age = samples.age.to_numpy(float)
    young = age < YOUNG_BELOW
    old = age >= OLD_FROM
    b = betas.to_numpy(float)

    fit = pd.DataFrame({
        "slope_young": slopes(age[young], b[:, young]),
        "slope_old": slopes(age[old], b[:, old]),
    }, index=betas.index)

    rows = []
    for clock, file in [("Horvath", "Horvath1.csv"), ("Hannum", "Hannum.csv")]:
        w = pd.read_csv(WEIGHTS / file).set_index("CpGmarker")["CoefficientTraining"]
        w = w.loc[w.index.intersection(fit.index)]
        df = fit.loc[w.index].copy()
        df.insert(0, "weight", w)
        df.insert(0, "clock", clock)
        clear = df.slope_young.abs() >= MIN_YOUNG_SLOPE
        df["slope_loss"] = np.where(clear, 1 - df.slope_old / df.slope_young, np.nan)
        same_sign = np.sign(df.slope_old) == np.sign(df.slope_young)
        df["saturates"] = clear & same_sign & (df.slope_old.abs() < KEEP_RATIO * df.slope_young.abs())
        df["importance"] = df.weight.abs() * YEARS_PER_UNIT[clock] * (df.slope_young - df.slope_old).abs()
        rows.append(df)

    out = pd.concat(rows).rename_axis("cpg").reset_index()
    out = out[["cpg", "clock", "weight", "slope_young", "slope_old", "slope_loss", "saturates", "importance"]]
    out.round(6).to_csv(PROC / "cpg_saturation.csv", index=False)

    print(f"young: n={young.sum()} (age < {YOUNG_BELOW}), old: n={old.sum()} (age >= {OLD_FROM})")
    pd.set_option("display.width", 160)
    for clock, df in out.groupby("clock", sort=False):
        sat = df[df.saturates]
        share = df.loc[df.saturates, "weight"].abs().sum() / df.weight.abs().sum()
        print(f"\n{clock}: {len(sat)} of {len(df)} CpGs saturate, {share:.0%} of total |weight|")
        print(sat.sort_values("importance", ascending=False).head(10).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
