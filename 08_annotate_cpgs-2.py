import gzip
import io
import shutil
import sys
import urllib.request
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
WEIGHTS_DIR = ROOT / "data" / "clock_weights"
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
FIGURES = ROOT / "figures"

BETAS_FILE = PROCESSED / "clock_cpg_betas.csv"
ANNOT_CACHE = RAW / "GPL13534_annotation.txt.gz"

OUT_ANNOTATION = PROCESSED / "cpg_annotation.csv"
OUT_TOP = PROCESSED / "top_cpgs.csv"
OUT_FIG = FIGURES / "fig_top_cpgs.png"

ANNOT_URLS = [
    "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi"
    "?acc=GPL13534&targ=self&form=text&view=data",
    "https://ftp.ncbi.nlm.nih.gov/geo/platforms/GPL13nnn/GPL13534/suppl/"
    "GPL13534_HumanMethylation450_15017482_v.1.1.csv.gz",
]

ANNOT_COLUMNS = {
    "CHR": "chr",
    "MAPINFO": "position",
    "UCSC_RefGene_Name": "gene",
    "UCSC_RefGene_Group": "gene_region",
    "Relation_to_UCSC_CpG_Island": "island",
}

TOP_N = 20
YEARS_PER_UNIT = {"Horvath": 21.0, "Hannum": 1.0}
KNOWN_MARKERS = ["ELOVL2", "FHL2", "KLF14"]

COLOR_POS = "#257de0"
COLOR_NEG = "#ec4647"
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e5e5e5"


def load_weights(filename, clock):
    df = pd.read_csv(WEIGHTS_DIR / filename)
    df = df.rename(columns={"CpGmarker": "cpg", "CoefficientTraining": "weight"})
    df["cpg"] = df["cpg"].astype(str).str.strip()
    df = df[~df["cpg"].str.contains("intercept", case=False)]
    s = df.set_index("cpg")["weight"].astype(float)
    s.name = f"weight_{clock.lower()}"
    return s


def build_clock_table():
    horvath = load_weights("Horvath1.csv", "Horvath")
    hannum = load_weights("Hannum.csv", "Hannum")
    table = pd.concat([horvath, hannum], axis=1)
    table.index.name = "cpg"

    in_h = table["weight_horvath"].notna()
    in_n = table["weight_hannum"].notna()
    table["clock"] = "Horvath"
    table.loc[in_n & ~in_h, "clock"] = "Hannum"
    table.loc[in_h & in_n, "clock"] = "both"

    table["weight"] = table["weight_horvath"].where(table["clock"] == "Horvath")
    table.loc[table["clock"] == "Hannum", "weight"] = table["weight_hannum"]

    print(f"Horvath CpGs: {in_h.sum()}, Hannum CpGs: {in_n.sum()}, "
          f"shared: {(in_h & in_n).sum()}, union: {len(table)}")
    return table


def download_annotation():
    if ANNOT_CACHE.exists():
        print(f"Using cached annotation: {ANNOT_CACHE.relative_to(ROOT)}")
        return
    RAW.mkdir(parents=True, exist_ok=True)
    for url in ANNOT_URLS:
        print(f"Downloading GPL13534 annotation from\n  {url}\n"
              "  (a few hundred MB, this can take some minutes) ...")
        tmp = ANNOT_CACHE.with_suffix(".part")
        try:
            with urllib.request.urlopen(url, timeout=120) as resp:
                is_gz = url.endswith(".gz")
                with open(tmp, "wb") as out:
                    if is_gz:
                        shutil.copyfileobj(resp, out)
                    else:
                        with gzip.open(out, "wb") as gz:
                            shutil.copyfileobj(resp, gz)
            tmp.rename(ANNOT_CACHE)
            print("  done.")
            return
        except Exception as err:
            print(f"  failed: {err}")
            if tmp.exists():
                tmp.unlink()
    sys.exit(
        "Could not download GPL13534. Download the 'full table' manually from\n"
        "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GPL13534\n"
        f"gzip it and save it as {ANNOT_CACHE}"
    )


def read_annotation(cpgs):
    wanted = set(cpgs)
    header, sep, rows = None, None, []
    with gzip.open(ANNOT_CACHE, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if header is None:
                for candidate in ("\t", ","):
                    fields = line.rstrip("\r\n").split(candidate)
                    if fields[0] in ("ID", "IlmnID") and "UCSC_RefGene_Name" in fields:
                        header, sep = fields, candidate
                        break
                continue
            if line.startswith(("!", "#", "[")):
                if header is not None and rows and line.startswith("["):
                    break
                continue
            first = line.split(sep, 1)[0]
            if first in wanted:
                rows.append(line.rstrip("\r\n"))
    if header is None:
        sys.exit("Annotation file has no recognisable header - delete "
                 f"{ANNOT_CACHE} and run again.")

    df = pd.read_csv(io.StringIO("\n".join(rows)), sep=sep, header=None,
                     names=header, dtype=str, keep_default_na=False)
    df = df.rename(columns={header[0]: "cpg"}).set_index("cpg")
    df = df[list(ANNOT_COLUMNS)].rename(columns=ANNOT_COLUMNS)

    for col in ("gene", "gene_region"):
        df[col] = df[col].str.split(";").str[0].str.strip()
    df["gene_region"] = df["gene_region"].replace("", "intergenic")
    df["island"] = df["island"].replace("", "OpenSea")
    df["position"] = pd.to_numeric(df["position"], errors="coerce").astype("Int64")
    return df


def annotate(clock_table):
    download_annotation()
    annot = read_annotation(clock_table.index)
    out = clock_table.join(annot, how="left").reset_index()
    out = out[["cpg", "clock", "weight", "weight_horvath", "weight_hannum",
               "chr", "position", "gene", "gene_region", "island"]]
    out.to_csv(OUT_ANNOTATION, index=False)

    missing = out["chr"].isna().sum()
    print(f"\nC1: wrote {len(out)} rows to {OUT_ANNOTATION.relative_to(ROOT)}"
          f" ({missing} CpGs not found in annotation)")
    genes = set(out["gene"].dropna())
    for marker in KNOWN_MARKERS:
        hits = out.loc[out["gene"] == marker, "cpg"].tolist()
        status = ", ".join(hits) if hits else "NOT FOUND"
        print(f"  {marker:7s} -> {status}")
    print(f"  CpGs without gene (intergenic): {(out['gene'].fillna('') == '').sum()}")
    return out


def top_cpgs(annotation):
    betas = pd.read_csv(BETAS_FILE, index_col=0)
    betas.index = betas.index.astype(str).str.strip()
    sd_beta = betas.std(axis=1)

    ann = annotation.set_index("cpg")
    tables = []
    for clock, wcol in (("Horvath", "weight_horvath"), ("Hannum", "weight_hannum")):
        w = ann[wcol].dropna()
        t = pd.DataFrame({
            "clock": clock,
            "cpg": w.index,
            "gene": ann.loc[w.index, "gene"].fillna("").values,
            "chr": ann.loc[w.index, "chr"].values,
            "weight": w.values,
            "sd_beta": sd_beta.reindex(w.index).values,
        })
        t["effect_years"] = (t["weight"].abs() * t["sd_beta"]
                             * YEARS_PER_UNIT[clock])
        t["in_both_clocks"] = ann.loc[w.index, "clock"].eq("both").values
        t = t.sort_values("effect_years", ascending=False).head(TOP_N)
        t.insert(1, "rank", range(1, len(t) + 1))
        tables.append(t)
    top = pd.concat(tables, ignore_index=True)
    top.to_csv(OUT_TOP, index=False)
    print(f"\nC2: wrote top {TOP_N} per clock to {OUT_TOP.relative_to(ROOT)}")
    n_shared = (annotation["clock"] == "both").sum()
    print(f"  Shared CpGs between Horvath and Hannum: {n_shared}  "
          "(-> write this number into the README)")
    return top


def label(row):
    gene = row["gene"] if row["gene"] else "intergenic"
    return f"{gene} ({row['cpg']})"


def plot_top(top):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(13, 7.5))
    for ax, clock in zip(axes, ("Horvath", "Hannum")):
        t = top[top["clock"] == clock].iloc[::-1]
        signed = t["effect_years"] * t["weight"].apply(lambda w: 1 if w >= 0 else -1)
        colors = [COLOR_POS if w >= 0 else COLOR_NEG for w in t["weight"]]
        ax.barh([label(r) for _, r in t.iterrows()], signed, color=colors,
                height=0.7)
        ax.axvline(0, color=TEXT_SECONDARY, linewidth=0.8)
        ax.set_title(f"{clock} clock - top {TOP_N} CpGs",
                     loc="left", color=TEXT_PRIMARY, fontsize=12, weight="bold")
        ax.set_xlabel("typical effect on predicted age (years) = |weight| x SD(beta)",
                      color=TEXT_SECONDARY, fontsize=9)
        ax.tick_params(colors=TEXT_PRIMARY, labelsize=8.5)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
        for tick, (_, r) in zip(ax.get_yticklabels(), t.iterrows()):
            if r["in_both_clocks"]:
                tick.set_fontweight("bold")

    handles = [plt.Rectangle((0, 0), 1, 1, color=COLOR_POS),
               plt.Rectangle((0, 0), 1, 1, color=COLOR_NEG)]
    fig.legend(handles, ["positive weight (more methylation -> older)",
                         "negative weight (more methylation -> younger)"],
               loc="lower center", ncol=2, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, 0.025))
    fig.text(0.5, 0.005, "Bold labels: CpG is used by both clocks. Horvath converted from "
             "transformed space (x 21 years, exact for adults over 20).",
             ha="center", fontsize=8, color=TEXT_SECONDARY)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT_FIG, dpi=200)
    plt.close(fig)
    print(f"  Figure saved to {OUT_FIG.relative_to(ROOT)}")


if __name__ == "__main__":
    clocks = build_clock_table()
    annotation = annotate(clocks)
    top = top_cpgs(annotation)
    plot_top(top)
    print("\nTop 5 per clock:")
    print(top.groupby("clock").head(5)[["clock", "rank", "gene", "cpg", "weight",
                                        "effect_years"]].to_string(index=False))
