# When does the epigenetic clock get your age wrong, and why?

**Team Neural Ninjas**, AI and Visualization Lab WS26, JKU Linz

| Student ID | Name | Pair | Phase I (assigned) | Phase II (assigned) |
|---|---|---|---|---|
| K12556511 | Ali Haider Warraich | A | AI-aided | human-only |
| K01421148 | Carola Gödeke | A | AI-aided | human-only |
| K12338096 | Abrar Ahmad | B | human-only | AI-aided |
| K12557466 | Haseeb Ahmed | B | human-only | AI-aided |

Actual GenAI use differed from the assigned Phase II roles. This is documented in [`ai_reflection_final.md`](ai_reflection_final.md) (section 2) and [`ai-interactions/phase2/`](ai-interactions/phase2/).

**Where to find what**

| | Pair A | Pair B |
|---|---|---|
| Phase I code | [`scripts/`](scripts/) 01–06, [`visualization/`](visualization/) | [`pair-b/scripts/`](pair-b/scripts/) 01–03 |
| Phase II code | [`scripts/`](scripts/) 07 (Ali), 08–10 (Carola); views 2–3 in [`visualization/`](visualization/) | [`pair-b/scripts/04_phase2_analysis.py`](pair-b/scripts/04_phase2_analysis.py), [`pair-b/scripts/05_cpg_contributions_abrar.py`](pair-b/scripts/05_cpg_contributions_abrar.py), [`pair-b/visualization/phase2_explorer.html`](pair-b/visualization/phase2_explorer.html) |
| Results write-up | this README | [`pair-b/README.md`](pair-b/README.md) |
| GenAI records | [`ai-interactions/phase1/`](ai-interactions/phase1/) | [`ai-interactions/phase2/`](ai-interactions/phase2/) |
| Reflection | [`ai_reflection_midpoint.md`](ai_reflection_midpoint.md) (Phase I, incl. pair comparison) | [`ai_reflection_final.md`](ai_reflection_final.md) (both phases) |
| Final presentation | [`presentation/`](presentation/) | same |


---

## Task

Epigenetic clocks are pre-trained models that estimate a person's age from DNA methylation measured at a few hundred CpG sites in blood. They are widely used but not perfect. We treat two published clocks as the **AI models under investigation**:

- **VIS4AI, Phase I (black box, this midpoint):** find *where* and *for whom* the clocks are wrong, using an interactive visualization.
  - **RQ1:** For which people, age ranges or groups do the clocks make large errors? Are the errors systematic (bias) or random?
  - **RQ2:** How stable are the predictions when the input is perturbed (measurement noise, missing CpGs)?
- **VIS4AI, Phase II (white box, next):** explain the errors by showing which CpG sites drive each prediction (contribution waterfall) and how those sites behave across age.
  - **RQ3:** Which CpG sites push a wrong prediction up or down, and why do they fail for the affected group?
- **AI4VIS:** one pair works with generative AI, the other without; the pairs swap in Phase II. See [`ai-interactions/`](ai-interactions/), [`ai_reflection_midpoint.md`](ai_reflection_midpoint.md) and [`ai_reflection_final.md`](ai_reflection_final.md).

**Working hypothesis:** the clocks are linear, but some CpGs stop changing in old age (saturation), so the clocks underestimate very old people.

## Models

Both models are pre-trained and published. We do not train them; we apply and analyse them. Both are linear in the CpG beta values (0 = unmethylated, 1 = fully methylated).

| | Horvath clock | Hannum clock |
|---|---|---|
| Paper | Horvath, *Genome Biology* 2013, [doi:10.1186/gb-2013-14-10-r115](https://doi.org/10.1186/gb-2013-14-10-r115) | Hannum et al., *Molecular Cell* 2013, [doi:10.1016/j.molcel.2012.10.016](https://doi.org/10.1016/j.molcel.2012.10.016) |
| CpG sites | 353 + intercept (0.695507258) | 71, no intercept |
| Trained on | many tissues (elastic net) | whole blood (elastic net), **on GSE40279 itself** |
| Output | `anti_trafo(intercept + Σ w·β)`; for adults that is `21·s + 20` | `Σ w·β` (years) |
| Implementation | Python ([`scripts/03_compute_clocks.py`](scripts/03_compute_clocks.py)) | same |

Weights: the published coefficients, from the [biolearn](https://github.com/bio-learn/biolearn) CSVs (`data/clock_weights/`).

**Verification:** coefficients and all 656 predictions are identical to the official R package [methylclock](https://bioconductor.org/packages/methylclock) 1.18.0 / methylclockData 1.20.0, with max difference 0.0000 years ([`scripts/05_methylclock_crosscheck.R`](scripts/05_methylclock_crosscheck.R), [`data/processed/crosscheck_summary.csv`](data/processed/crosscheck_summary.csv)).

## Datasets

| Dataset | Content | Use |
|---|---|---|
| [GSE40279](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE40279) | 656 people, whole blood, Illumina 450K; age 19–101, sex, ethnicity (Caucasian-European / Hispanic-Mexican), 9 processing plates. Values: BeadStudio average beta | Core dataset (Phase I and II). **Caveat:** Hannum was trained on it, so Hannum results are in-sample |
| [GSE87571](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE87571) | 732 people, whole blood, 450K | Planned extra, not done: independent test set |
| [GPL13534](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GPL13534) | 450K chip annotation | Phase II: gene, chromosome and region of every clock CpG (both pairs) |

The 1.2 GB GSE40279 series matrix is **not** committed (`.gitignore`); `scripts/01_download_data.py` downloads it. Everything derived from it is in `data/processed/`. All 418 clock CpGs are present with 0 missing values, so no imputation was needed.

## Phase I results

| Clock | MAE | Median AE | r | Bias | Off by > 8 y |
|---|---|---|---|---|---|
| Horvath | 4.8 y | 3.9 y | 0.92 | −2.3 y | 18 % |
| Hannum | 5.5 y | 5.1 y | 0.95 | +4.7 y | 25 % |

1. **The error depends on age (RQ1, hypothesis supported).**
   - Both clocks lose about 2 years per decade (Horvath −2.0, Hannum −1.6 y/decade).
   - Horvath's bias goes from +1.9 y (<40) to **−7.5 y (80+)**; half of the over-80s are off by more than 8 y.
   - This is systematic bias, not noise.

   ![Residual by age](figures/fig2_residual_by_age.png)
2. **Hannum overestimates almost everyone (+4.7 y),** despite being in-sample.
   - methylclock gives identical values, so this is clock behaviour, not an implementation error.
   - Hannum only looks best at 80+ because the offset cancels the old-age underestimate.
   - It overestimates men more than women (+6.0 vs. +3.6 y).

   ![Error per age band](figures/fig3_error_by_age_band.png)
3. **Batch effect, confounded with age.**
   - Mean age per plate ranges from 39 to 76 y, and all Hispanic participants are on plates 5, 6 and 9.
   - After removing the age trend, a ±3 y plate effect remains.

   ![Plate effect](figures/fig5_plate_batch_effect.png)
4. **Stability (RQ2).**
   - At realistic array noise (SD 0.01–0.02), MAE grows by less than 1 y.
   - Under stronger noise, Horvath degrades about twice as fast as Hannum: its weights are larger and are ×21 in years.
   - Missing CpGs (median-imputed) hurt both clocks equally.

   ![Perturbation](figures/fig4_perturbation_stability.png)

All charts: [`figures/`](figures/). Predicted vs. real age: [`figures/fig1_predicted_vs_real.png`](figures/fig1_predicted_vs_real.png).

## Interactive visualization

Open [`visualization/index.html`](visualization/index.html) in a browser. It needs no server, but needs internet once to load D3.js.

- **Filters:** clock, sex, ethnicity, age range, big-error threshold.
- **Perturbation:** noise and missing-CpG sliders recompute both clocks live in the browser.
- **View 1 (where is it wrong?):** predicted vs. real age and error by age for both clocks; stability chart; metrics per age band / sex / ethnicity / plate.
- **View 2 (why?):** contribution waterfall of the selected person (see Phase II below).
- **View 3 (what does the DNA do?):** beta vs. age for one CpG (see Phase II below).

![UI](figures/ui_overview.png)

## Repository structure

```
├── README.md                    task, models, datasets, results (this file)
├── team-info.json, workload.json
├── ai-interactions/
│   ├── phase1/                  Phase I records (AI-aided pair A)
│   └── phase2/                  Phase II records (AI-aided pair B, plus Pair A's AI use)
├── ai_reflection_midpoint.md    reflection on GenAI use in Phase I, incl. pair comparison
├── ai_reflection_final.md       updated reflection: both phases, both pairs
├── presentation/                final slide deck (10 min)
├── scripts/
│   ├── 01_download_data.py          GEO data + clock weights
│   ├── 02_extract_clock_cpgs.py     stream 473k×656 matrix → 418 clock CpGs + sample table
│   ├── 03_compute_clocks.py         clocks, residuals, group metrics, perturbation test
│   ├── 04_build_visualization_data.py → visualization/data.js
│   ├── 05_methylclock_crosscheck.R  verification against methylclock (R)
│   ├── 06_make_figures.py           → figures/*.png, saturation_summary.csv
│   ├── 07_saturation.py             young vs. old slope per clock CpG → cpg_saturation.csv
│   ├── 08_annotate_cpgs.py          GPL13534 gene annotation + top-20 CpGs per clock
│   ├── 09_group_contrast.py         badly vs. well predicted 80+ (all ages and age-matched)
│   ├── 10_check_explanations.py     saturation, plate and age-band checks of the contrast
├── data/
│   ├── clock_weights/           Horvath1.csv, Hannum.csv
│   └── processed/               samples, clock CpG betas, predictions, metrics, perturbation, cross-check, saturation
├── visualization/               index.html + app.js + data.js (linked views 1–3)
├── figures/                     static charts + UI screenshots
└── pair-b/                      Pair B (Abrar, Haseeb): own pipeline, Phase I and II
    ├── scripts/                 01_get_data, 02_run_clocks, 03_phase1_figures (Phase I);
    │                            04_phase2_analysis, 05_cpg_contributions_abrar (Phase II)
    ├── data/processed/          Pair B outputs (breakpoints, age-signal deficit, …)
    ├── visualization/           index.html (Phase I), phase2_explorer.* (Phase II)
    └── figures/                 Pair B figures
```

## Reproduce

Requires Python ≥ 3.11 on Windows (PowerShell); R 4.6 is optional for the cross-check.

```powershell
powershell -ExecutionPolicy Bypass -File .\run_all.ps1       # scripts 01–04, 07 and 06 (~10 min, 1.2 GB download)
& "C:\Program Files\R\R-4.6.2\bin\Rscript.exe" scripts\05_methylclock_crosscheck.R   # needs BiocManager::install(c("methylclock","methylclockData"))
```

The scripts are plain Python and run on other systems too. Only `run_all.ps1` is Windows-specific; elsewhere run the scripts in the order above.

Pair B's pipeline runs from its own folder and uses its own copy of the processed data:

```bash
cd pair-b
python scripts/02_run_clocks.py && python scripts/03_phase1_figures.py && python scripts/04_phase2_analysis.py && python scripts/05_cpg_contributions_abrar.py
```

## Phase II: linked views and saturation

**RQ3:** Which CpG sites push a wrong prediction up or down, and why do they fail for the affected group?
**Working hypothesis:** some clock CpGs stop changing after about 70 (saturation). A linear clock cannot follow this, so it underestimates very old people.

### Linked views

One shared state (selected person, selected CpG, clock, filters, waterfall mode) drives all three views:
click a person in view 1 → view 2 shows their waterfall → click a bar → view 3 shows that CpG with the person highlighted.
Changing the clock or filters updates all three.

- **View 2, contribution waterfall.** Both clocks are linear, so weight × beta per CpG plus the intercept is exactly the prediction; no extra explanation model is needed.
  - *Difference from average* (default): bars are `w × (β − mean β)`. They start at the average person's prediction and add up to this person's prediction.
  - *Raw w × β*: bars plus the intercept add up to the predicted age.
  - Hannum shows all 71 CpGs. Horvath shows the 18 largest, with the rest combined into one bar.
  - Horvath values are converted to years (× 21). This is exact for adults over 20, because Horvath's age transformation is `age = 21 × sum + 20` there. The raw value is in the tooltip.
- **View 3, aging DNA.** Beta vs. age for any of the 418 CpGs (type or pick the ID), with:
  - the mean per 5-year band;
  - straight fits for people under 60 and 70 or older;
  - a saturation badge;
  - an age slider that shows the mean beta at that age.

### Saturation test ([`scripts/07_saturation.py`](scripts/07_saturation.py))

For every clock CpG, we fit beta vs. age separately for people under 60 (n = 247) and people 70 or older (n = 242).
A CpG **saturates** when the old slope has the same sign but keeps less than half of the young slope.
This only applies when the young slope is at least 0.005 beta per decade.
Importance = |weight| × years per unit × |slope_young − slope_old|.

Because the clocks are linear, the slope of the *prediction* vs. age in a group is exactly Σ weight × CpG slope.
So the old-age flattening of the prediction can be split CpG by CpG
([`data/processed/saturation_summary.csv`](data/processed/saturation_summary.csv)).

| | Horvath | Hannum |
|---|---|---|
| Saturating CpGs | 27 of 353 | 10 of 71 |
| Share of total \|weight\| | 7% | 20% |
| Prediction slope under 60 (ideal 10 y/decade) | 8.80 y/decade | 9.01 y/decade |
| Prediction slope at 70+ | 6.54 y/decade | 7.65 y/decade |
| Drop caused by saturating CpGs | 1.42 of 2.26 (63%) | 1.54 of 1.36 (114%) |
| Bias 70–79 / 80+ | −3.9 / −7.5 y | +3.4 / +1.0 y |

![Slopes](figures/fig6_saturation_slopes.png)
![Top saturating CpGs](figures/fig7_saturating_cpgs.png)
![Waterfall 85+](figures/fig8_waterfall_85plus.png)

### Verdict: partly supported

- **Saturation is real, and it causes most of the old-age flattening.** After 70, the Horvath prediction rises only 6.5 instead of 8.8 years per decade.
  - 63% of that loss comes from just 27 saturating CpGs, which carry 7% of the weight.
  - The top three examples are cg10501210, cg18473521 and cg01459453. They keep only 24–39% of their young slope (fig. 7).
  - For Hannum, the 10 saturating CpGs explain all of its flattening (114%), because the other CpGs speed up slightly after 70.
- **But saturation is not the whole story.** Both clocks already rise less than 10 years per decade under 60 (8.8 and 9.0).
  - This general compression toward the middle of the age range costs about 1.0–1.2 y/decade at every age. Saturation adds roughly another 1.4–1.5 y/decade after 70.
  - For Hannum, the flattening only shrinks its overall overestimate (+3.4 y at 70–79, +1.0 y at 80+); it does not produce an underestimate.
- **A typical 85+ person** (fig. 8: 90 y, Horvath predicts 81.4 y) is pushed *up* by almost every CpG relative to the average person, just not far enough. The error comes from too little age signal in old age, not from a few CpGs pulling the prediction down.

## Phase II, Pair B: breakpoints and age-signal deficit

Full write-up: [`pair-b/README.md`](pair-b/README.md). In short:

- **Broken-stick test per CpG** (breakpoint chosen from the data, accepted only if ΔBIC > 6): only 3 of 353 Horvath CpGs bend clearly, none of them flattening; 3 of 71 Hannum CpGs flatten.
- **Age-signal deficit:** of Horvath's −7.5 y at 80+, −5.4 y would remain even if every CpG kept its under-65 trend (compression), and −2.0 y comes from CpGs falling behind it. The gap grows with age (−0.2 y at 70–79, −2.6 y at 85+).
- **Verdict:** weakly supported.

![Age-signal deficit](pair-b/figures/fig7_phase2_age_signal_deficit.png)

## Combined Phase II conclusion

| | Pair A | Pair B |
|---|---|---|
| Saturating / flattening CpGs (Horvath) | 27 of 353 (threshold: < 50 % of slope kept) | 0 of 353 flatten (ΔBIC > 6) |
| Share of the old-age error due to CpGs falling behind | 63 % of the post-70 slowdown | 27 % of the 80+ error |
| Verdict | partly supported | weakly supported |

Both pairs agree that **most of the old-age underestimate is compression**: a linear clock fitted across all ages rises less than one year per year of age, so it pulls old people towards the middle. Saturation adds a smaller part, and it is spread over many CpGs. The two pairs' counts of saturating CpGs differ because Pair A's criterion has no significance test and Pair B's requires strong model evidence. The comparison is discussed in [`ai_reflection_final.md`](ai_reflection_final.md), section 3.

