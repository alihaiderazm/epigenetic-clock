# Epigenetic Clock Analysis – Phase I (Team B)

JKU Linz · AI and Visualization Lab · WS 2026

**Pair B (no GenAI)**  
Abrar Ahmad · Haseeb Ahmed

## What this is

Black-box analysis of two published epigenetic clocks (Horvath 2013, Hannum 2013) on GSE40279 (656 people, whole blood).

Questions:
- Who does the clock get wrong? (age, sex, ethnicity, plates)
- How stable are the predictions under noise / missing CpGs?

Hypothesis: linear clocks under-estimate very old people because some CpGs stop changing (saturation).

## How to run

```bash
# only needed once if you don't already have the processed files
python scripts/get_data.py          # download + extract clock CpGs

python scripts/run_clocks.py        # apply clocks, metrics, perturbation, build data.js
python scripts/plots.py             # make the 5 static figures
```

Or just:

```bash
./run.sh
```

Processed results are already in `data/processed/`. Open `visualization/index.html` for the interactive tool.

## Results (quick)

| Clock   | MAE  | r    | Bias  | >8 y error |
|---------|------|------|-------|------------|
| Horvath | 4.8 y| 0.92 | −2.3 y| 18 %       |
| Hannum  | 5.5 y| 0.95 | +4.7 y| 25 %       |

- Both clocks lose ~2 years per decade of age.
- Horvath bias: +1.9 y under 40 → −7.5 y at 80+ (half of 80+ are off by >8 y).
- Hannum overestimates almost everyone (+4.7 y average), more in men.
- Realistic noise (SD 0.01–0.02) adds <1 y error. Horvath breaks faster under stronger noise.
- Plate effects mostly explained by age differences; residual ~±3 y after adjustment.

## Files

```
scripts/
  get_data.py      download GEO + extract clock CpGs
  run_clocks.py    apply clocks, compute metrics, perturbation, pack data.js
  plots.py         static figures
data/
  clock_weights/   published coefficients
  processed/       predictions, summary, perturbation results
visualization/     interactive dashboard (index.html + data.js)
figures/           png plots
```

Predictions match the official methylclock R package (max difference 0.0000 y).
Hannum was trained on this dataset, so its numbers are in-sample.
