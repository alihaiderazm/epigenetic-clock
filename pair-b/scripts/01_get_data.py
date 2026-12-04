from pathlib import Path
import shutil
import urllib.request
import gzip
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
WEIGHTS = ROOT / "data" / "clock_weights"
OUT = ROOT / "data" / "processed"

URLS = {
    RAW / "GSE40279_series_matrix.txt.gz":
        "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE40nnn/GSE40279/matrix/GSE40279_series_matrix.txt.gz",
    WEIGHTS / "Horvath1.csv":
        "https://raw.githubusercontent.com/bio-learn/biolearn/HEAD/biolearn/data/Horvath1.csv",
    WEIGHTS / "Hannum.csv":
        "https://raw.githubusercontent.com/bio-learn/biolearn/HEAD/biolearn/data/Hannum.csv",
}


def grab(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        print("skip", dest.name)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    print("dl", url)
    with urllib.request.urlopen(url) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f, length=1 << 20)
    tmp.replace(dest)
    print("ok", dest.name)


def clean(s):
    return [x.strip().strip('"') for x in s]


def load_cpg_sets():
    h = set(pd.read_csv(WEIGHTS / "Horvath1.csv")["CpGmarker"])
    n = set(pd.read_csv(WEIGHTS / "Hannum.csv")["CpGmarker"])
    return {"Horvath": h, "Hannum": n}


def parse_meta(lines, n):
    d = {}
    for row in lines:
        k = row[0].split(":", 1)[0].strip()
        d[k] = [x.split(":", 1)[1].strip() if ":" in x else None for x in row]
        assert len(d[k]) == n
    return d


def pull_matrix():
    OUT.mkdir(parents=True, exist_ok=True)
    clocks = load_cpg_sets()
    needed = set().union(*clocks.values())

    header = {}
    chars = []
    kept = {}
    nrows = 0

    with gzip.open(RAW / "GSE40279_series_matrix.txt.gz", "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("!series_matrix_table_begin"):
                break
            if line.startswith("!Sample_"):
                key, *vals = line.rstrip("\n").split("\t")
                vals = clean(vals)
                if key == "!Sample_characteristics_ch1":
                    chars.append(vals)
                else:
                    header[key] = vals

        cols = clean(next(f).rstrip("\n").split("\t"))[1:]
        for line in f:
            if line.startswith("!series_matrix_table_end"):
                break
            nrows += 1
            cpg, rest = line.split("\t", 1)
            cpg = cpg.strip('"')
            if cpg in needed:
                kept[cpg] = rest.rstrip("\n").split("\t")

    ids = header["!Sample_geo_accession"]
    assert ids == cols
    meta = parse_meta(chars, len(ids))

    samples = pd.DataFrame({
        "sample_id": ids,
        "title": header["!Sample_title"],
        "age": pd.to_numeric(meta["age (y)"]),
        "sex": meta["gender"],
        "ethnicity": meta["ethnicity"],
        "plate": meta["plate"],
        "source": meta["source"],
    })
    samples.to_csv(OUT / "samples.csv", index=False)

    betas = pd.DataFrame.from_dict(kept, orient="index", columns=ids)
    betas = betas.apply(pd.to_numeric, errors="coerce")
    betas.index.name = "cpg"
    betas.sort_index().to_csv(OUT / "clock_cpg_betas.csv")

    rows = []
    for clk, cpgs in clocks.items():
        for c in sorted(cpgs):
            ok = c in betas.index
            miss = int(betas.loc[c].isna().sum()) if ok else len(ids)
            rows.append({"clock": clk, "cpg": c, "present_in_data": ok, "n_missing_values": miss})
    pd.DataFrame(rows).to_csv(OUT / "cpg_availability.csv", index=False)

    print(f"scanned {nrows} rows, kept {len(betas)} CpGs, {len(samples)} samples")
    print("beta range", np.nanmin(betas.values), "-", np.nanmax(betas.values))


if __name__ == "__main__":
    for path, url in URLS.items():
        grab(url, path)
    if (RAW / "GSE40279_series_matrix.txt.gz").exists():
        pull_matrix()
    else:
        print("raw matrix missing - only weights downloaded")
