from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
WDIR = ROOT / "data" / "clock_weights"
VIZ = ROOT / "visualization"

INTERCEPT = 0.695507258
ADULT = 20
ERR_CUT = 8
BANDS = [0, 40, 50, 60, 70, 80, 200]
BAND_NAMES = ["<40", "40-49", "50-59", "60-69", "70-79", "80+"]
SEED = 40279


def undo_transform(x):
    return np.where(x < 0, (1 + ADULT) * np.exp(x) - 1, (1 + ADULT) * x + ADULT)


def read_weights():
    d = {}
    for name, f in [("Horvath", "Horvath1.csv"), ("Hannum", "Hannum.csv")]:
        d[name] = pd.read_csv(WDIR / f).set_index("CpGmarker")["CoefficientTraining"]
    return d


def apply_clock(name, w, mat):
    s = w.values @ mat
    if name == "Horvath":
        return undo_transform(s + INTERCEPT)
    return s


def score(y, yhat):
    e = yhat - y
    return {
        "n": len(y),
        "mae": np.mean(np.abs(e)),
        "median_ae": np.median(np.abs(e)),
        "r": np.corrcoef(y, yhat)[0, 1] if len(y) > 2 else np.nan,
        "bias_mean_residual": np.mean(e),
        "share_err_gt_8y": np.mean(np.abs(e) > ERR_CUT),
    }


def main():
    samples = pd.read_csv(PROC / "samples.csv")
    betas = pd.read_csv(PROC / "clock_cpg_betas.csv", index_col="cpg")[samples.sample_id]
    wdict = read_weights()

    miss = betas.isna()
    imp = (miss.sum(axis=1).rename("n_imputed_values").reset_index()
           .query("n_imputed_values > 0"))
    imp.to_csv(PROC / "imputation_report.csv", index=False)
    meds = betas.median(axis=1)
    betas = betas.T.fillna(meds).T

    y = samples.age.to_numpy(float)
    out = samples.copy()
    mats = {}

    for name, w in wdict.items():
        common = w.index.intersection(betas.index)
        if len(common) < len(w):
            print("warn", name, "missing", len(w) - len(common), "CpGs")
        w = w.loc[common]
        wdict[name] = w
        m = betas.loc[common].to_numpy(float)
        mats[name] = m
        pred = apply_clock(name, w, m)
        k = name.lower()
        out[f"{k}_pred"] = pred
        out[f"{k}_residual"] = pred - y
        a, b = np.polyfit(y, pred, 1)
        out[f"{k}_age_accel_resid"] = pred - (a * y + b)

    out["age_band"] = pd.cut(out.age, BANDS, right=False, labels=BAND_NAMES)
    out.round(4).to_csv(PROC / "clock_predictions.csv", index=False)

    rows = []
    for name in wdict:
        pred = out[f"{name.lower()}_pred"].to_numpy()
        rows.append({"clock": name, "group_by": "all", "group": "all", **score(y, pred)})
        for col in ["sex", "ethnicity", "age_band", "plate"]:
            for g, idx in out.groupby(col, observed=True).groups.items():
                i = out.index.get_indexer(idx)
                rows.append({"clock": name, "group_by": col, "group": g, **score(y[i], pred[i])})
    pd.DataFrame(rows).round(3).to_csv(PROC / "summary_metrics.csv", index=False)

    rng = np.random.default_rng(SEED)
    pert = []
    for name, w in wdict.items():
        m = mats[name]
        base = apply_clock(name, w, m)
        med = meds.loc[w.index].to_numpy()[:, None]
        for sd in [0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1]:
            for drop in [0, 0.05, 0.1, 0.2, 0.3, 0.5]:
                nrep = 20 if (sd or drop) else 1
                for r in range(nrep):
                    bb = np.clip(m + rng.normal(0, sd, m.shape), 0, 1) if sd else m.copy()
                    if drop:
                        mask = rng.random(len(w)) < drop
                        bb[mask] = np.broadcast_to(med[mask], bb[mask].shape)
                    p = apply_clock(name, w, bb)
                    pert.append({
                        "clock": name, "noise_sd": sd, "drop_frac": drop, "rep": r,
                        "mae": np.mean(np.abs(p - y)),
                        "bias": np.mean(p - y),
                        "mean_abs_shift": np.mean(np.abs(p - base)),
                        "r": np.corrcoef(y, p)[0, 1],
                    })
    pert = (pd.DataFrame(pert)
            .groupby(["clock", "noise_sd", "drop_frac"])
            .agg(mae=("mae", "mean"), mae_sd=("mae", "std"),
                 bias=("bias", "mean"), mean_abs_shift=("mean_abs_shift", "mean"),
                 r=("r", "mean"))
            .reset_index())
    pert.round(4).to_csv(PROC / "perturbation_results.csv", index=False)

    print("imputed", int(miss.values.sum()), "cells")
    sm = pd.read_csv(PROC / "summary_metrics.csv")
    print(sm[sm.group_by == "all"].round(2).to_string(index=False))

    # pack data for the browser tool
    pred = pd.read_csv(PROC / "clock_predictions.csv")
    betas2 = pd.read_csv(PROC / "clock_cpg_betas.csv", index_col="cpg")[pred.sample_id]
    betas2 = betas2.T.fillna(betas2.median(axis=1)).T
    pert2 = pd.read_csv(PROC / "perturbation_results.csv")

    weights = {}
    for name, f in [("Horvath", "Horvath1.csv"), ("Hannum", "Hannum.csv")]:
        w = pd.read_csv(WDIR / f).set_index("CpGmarker")["CoefficientTraining"]
        w = w.loc[w.index.intersection(betas2.index)]
        weights[name] = {"cpgs": list(w.index), "w": [float(x) for x in w.values]}

    payload = {
        "dataset": "GSE40279",
        "horvathIntercept": INTERCEPT,
        "samples": [
            {
                "id": r.sample_id, "age": r.age, "sex": r.sex,
                "ethnicity": r.ethnicity, "plate": str(r.plate),
                "Horvath": round(r.horvath_pred, 2), "Hannum": round(r.hannum_pred, 2),
            }
            for r in pred.itertuples()
        ],
        "weights": weights,
        "betas": {c: [round(float(v), 4) for v in row] for c, row in betas2.iterrows()},
        "medians": {c: round(float(v), 4) for c, v in betas2.median(axis=1).items()},
        "perturbation": pert2.round(3).to_dict(orient="records"),
    }
    VIZ.mkdir(exist_ok=True)
    (VIZ / "data.js").write_text(
        "window.CLOCK_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    print("wrote visualization/data.js")


if __name__ == "__main__":
    main()
