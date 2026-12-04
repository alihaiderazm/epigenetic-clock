# Record 2: Pair A saturation test and waterfall (27.11–28.11.2026)

**Whose deliverable:** Pair A (assigned human-only in Phase II) · **Commits:** `60e2bc8` (27.11), `9465db4` (28.11)

## Prompts (verbatim)
> work on a1, a2 and a3 tasks. write a code like normal human. dont write comments do the code so it looks like human generated.

> work on task a4 and a5

> open the browser and verify

## What the AI produced
| Task | Output |
|---|---|
| A1 | `scripts/07_saturation.py`: young (<60) vs. old (70+) slope per CpG; "saturates" if the old slope keeps < 50 % of the young slope. Result: 27/353 Horvath, 10/71 Hannum CpGs |
| A2 | `04_build_visualization_data.py` extended with mean betas and saturation flags |
| A3 | Contribution waterfall (view 2): all 71 Hannum CpGs, top 18 Horvath + "other" bar |
| A4 | Toggle "difference from average" vs. "raw w × β" |
| A5 | Note that Horvath bars are × 21 (exact for adults) |

## Suggestions and decisions
| AI suggestion | Decision | Why |
|---|---|---|
| Multiply Horvath weights by 21 in the importance score (deviation from the plan) | accepted | Puts both clocks in years |
| One row per clock for the 6 shared CpGs (424 rows, not 418) | accepted | Each clock weights them differently |
| Compute the mean beta in the browser, not from the rounded `means` field | accepted | Bars must add up exactly |
| Show a warning when a Horvath prediction is below 20 (non-linear range) | accepted | Bars only add up approximately there |

## Verification done by the AI
- For three people checked by hand, the bars added up to the view 1 prediction within 0.01 y.
- Headless Chrome: the oldest person (101 y) checked in both modes and both clocks; no console errors.

## What it shows
- Fast and careful on the engineering, including exactness checks we had not asked for.
- **The prompt asked for the code to look human-written.** That hides AI involvement, the opposite of what the AI4VIS comparison needs. We record it because it happened.
