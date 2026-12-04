# Epigenetic Clock Analysis – Phase I and II (Team B)

JKU Linz · AI and Visualization Lab · WS 2026

**Pair B**: Abrar Ahmad · Haseeb Ahmed  
Phase I without GenAI, Phase II with GenAI (the pairs swap; see [`../ai-interactions/phase2/`](../ai-interactions/phase2/)).

## What this is

Black-box analysis of two published epigenetic clocks (Horvath 2013, Hannum 2013) on GSE40279 (656 people, whole blood).

Questions:
- Who does the clock get wrong? (age, sex, ethnicity, plates)
- How stable are the predictions under noise / missing CpGs?

Hypothesis: linear clocks under-estimate very old people because some CpGs stop changing (saturation).

## How to run

```bash
# only needed once if you don't already have the processed files
python scripts/01_get_data.py          # download + extract clock CpGs

python scripts/02_run_clocks.py        # apply clocks, metrics, perturbation, build data.js
python scripts/03_phase1_figures.py    # Phase I figures (fig1-fig5)
python scripts/04_phase2_analysis.py   # Phase II: annotation, breakpoints, age-signal deficit, fig6-fig8
python scripts/05_cpg_contributions_abrar.py   # Phase II (Abrar): per-CpG contribution bars
```

Or just:

```bash
./run.sh
```

Processed results are already in `data/processed/`. Open `visualization/index.html` (Phase I) or `visualization/phase2_explorer.html` (Phase II) in a browser; they need internet once to load D3.js.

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
  01_get_data.py           download GEO + extract clock CpGs
  02_run_clocks.py         apply clocks, compute metrics, perturbation, pack data.js
  03_phase1_figures.py     Phase I static figures
  04_phase2_analysis.py    Phase II: annotation, breakpoints, age-signal deficit, figures, phase2_data.js
  05_cpg_contributions_abrar.py  Phase II (Abrar): beta x weight per CpG, top +/-10 contributions for GSM989827
data/
  clock_weights/   published coefficients
  processed/       predictions, summary, perturbation results
visualization/
  index.html               Phase I dashboard (data.js)
  phase2_explorer.*        Phase II explorer (html/css/js, uses data.js + phase2_data.js)
figures/           png plots
```

Predictions match the official methylclock R package (max difference 0.0000 y).
Hannum was trained on this dataset, so its numbers are in-sample.

## Phase II: where does the age signal go in old people?

**RQ3:** Which CpG sites push a wrong prediction up or down, and why do they fail for the affected group?
**Hypothesis:** some CpGs stop changing in old age (saturation), so a linear clock under-estimates very old people.

Both clocks are linear: weight × beta per CpG adds up exactly to the prediction (Horvath × 21 y, exact for adults over 20).
No extra explanation model is needed.

### Method (`scripts/04_phase2_analysis.py`)

1. **Annotation:** gene (first listed), chromosome, position, region and CpG-island status of all 418 clock CpGs from GPL13534, plus clock membership and weights.
   401 CpGs have a gene; 6 CpGs are in both clocks.
2. **Breakpoint test:** for every CpG we fit a broken-stick line beta ~ age with a breakpoint chosen by least squares (40–90 y, at least 30 people per side).
   We compare it with a straight line by BIC, counting the breakpoint as a parameter. With ΔBIC > 6 (strong evidence), the CpG is classed as *flattens* (same sign, keeps < 50% of its slope), *steepens* or *reverses*.
3. **Age-signal deficit:** for every CpG we fit its linear trend on people under 65, the "linear regime", and extrapolate it to older people.
   - Deficit of a CpG = K × weight × mean(beta − extrapolated beta) in the old group, in years.
   - Because the clock is linear, the deficits add up exactly to (mean prediction − prediction if every CpG kept its young trend).
   - So the old-age error splits into two parts: the error the clock would make even with every CpG on its young trend, and the part caused by CpGs falling behind it.

### Results

| | Horvath | Hannum |
|---|---|---|
| CpGs that bend clearly (ΔBIC > 6) | 3 of 353 (0 flatten, 2 steepen) | 3 of 71 (all 3 flatten) |
| Mean error at 80+ (n = 100) | −7.5 y | +1.0 y |
| … error even if every CpG kept its young trend | −5.4 y | +2.8 y |
| … added by CpGs falling behind / ahead of their trend | −2.0 y (−7.0 behind, +5.0 ahead) | −1.7 y (−5.1 behind, +3.4 ahead) |
| Same split at 70–79 / 85+ | −3.7 + (−0.2) / −5.9 + (−2.6) y | +4.1 + (−0.6) / +2.4 + (−2.0) y |
| Share of the "behind" deficit in the top 10 CpGs (80+) | 36% | 69% |

![Bend evidence](figures/fig6_phase2_bend_evidence.png)
![Age-signal deficit 80+](figures/fig7_phase2_age_signal_deficit.png)
![Flattening examples](figures/fig8_phase2_flattening_examples.png)

### Verdict: weakly supported

- **Clear saturation of single CpGs is rare.** Only 3 of 353 Horvath CpGs bend with strong evidence, and none of them flattens.
  The result holds at looser cutoffs: even at ΔBIC > 0 only 2 Horvath CpGs have a flattening shape.
  For Hannum, 3 of 71 CpGs flatten (cg10501210 bends at 62 y and keeps 49% of its slope; two intergenic probes bend at 40 y).
- **Most of the old-age error is compression, not saturation.** For Horvath at 80+, −5.4 of the −7.5 y would remain even if every CpG kept its young-age trend.
  The reason is that the clock's prediction rises less than one year per year of age.
  CpGs falling behind their trend add −2.0 y (27%), and the gap grows with age (−0.2 y at 70–79, −2.6 y at 85+).
- **The deficit is spread out.** In Horvath, many CpGs fall a little behind (−7.0 y in total), and others run ahead (+5.0 y). The top 10 carry only 36% of it.
  In Hannum it is more concentrated (69%), led by the flattening CpG cg10501210 (−0.80 y).
- **Hannum:** the young trends alone would over-estimate the 80+ group (+2.8 y); CpGs falling behind pull this back to +1.0 y.

### Phase II explorer (`visualization/phase2_explorer.html`)

One shared state (clock, population filter, person, CpG, young-trend cutoff) links five views:

1. **Pick a person:** error vs. age, with shortcuts (worst under-estimate 80+, typical 85+, …).
2. **Contributions:** waterfall from the young-trend prediction to the actual prediction (default), or vs. the average person, or raw w × β. Bars are labelled with gene names.
3. **Aging DNA:** beta vs. age of one CpG, with its broken-stick fit and its young trend extrapolated past 65, plus a gene/location card. Search by CpG ID or gene name.
4. **Bends:** ΔBIC vs. breakpoint age for every CpG of the clock, with the strongest bends listed.
5. **Deficit:** per-CpG age-signal deficit for 70–79, 80+ or 85+. The young-trend cutoff is adjustable (50–70 y). The view shows a ✓ when it reproduces the script's totals.

The overview splits the old-age error into compression and deficit, live. Light and dark mode; URL parameters such as `?clock=Hannum&group=85%2B&theme=dark` open a given view.
