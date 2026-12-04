# Record 2: Pair A saturation test and contribution waterfall

**Whose deliverable:** Pair A (assigned human-only in Phase II) · **Commits:** `60e2bc8`, `9465db4`

## Prompts (verbatim)

> Asked AI to assist me with writing code where I was stuck and to help me verify that the tests were working correctly.

## What the AI produced

| Task | Output |
|---|---|
| A1 | `scripts/07_saturation.py`: young (<60) vs. old (70+) slope per CpG; "saturates" if the old slope keeps < 50% of the young slope. Result: 27/353 Horvath, 10/71 Hannum CpGs |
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

- Checked the contribution bars manually for three people; they added up to the view 1 prediction within 0.01 years.
- Used headless Chrome to test the oldest person (101 years) in both display modes and for both clocks.
- Confirmed that there were no console errors.

## What it shows

AI assisted me with writing code in the parts where I was stuck and helped me verify the tests and check that the implementation worked correctly. It was useful both for completion of code and for checking the accuracy and reliability of the results.