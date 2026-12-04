# Record 3: Pair A view 3, linking, verdict, and fixes to Carola's scripts (03.12.2026)

**Whose deliverable:** Pair A (assigned human-only in Phase II) · **Commits:** `4778ee5`, `0052094`

## Prompts (verbatim)
> check which of the phase 2 tasks of ali is not done. do it without writing comments. do the code so it looks human generated instead of ai generated code. follow the best practices.

> Okay do the code now.

> verify the carola work and see if it is working correctly?

> fix the issues

> create a modern look design for index html. Make it look better and professional.

> fix this issue. Also remove dark and light mode. keep light mode only. And make it interactive as a tool not a presentation.

## What the AI produced
- **View 3 (aging DNA):** beta vs. age for any of the 418 CpGs, with 5-year band means, young and old fit lines, a saturation badge and an age slider.
- **Linking (A7):** one shared state links the views: person → waterfall → CpG → aging-DNA view, and back.
- **Verdict (A8):** fig6–fig8 and `saturation_summary.csv`. Verdict "partly supported": saturating CpGs cause 63 % of Horvath's post-70 slowdown, but both clocks are already compressed under 60.
- **Review of Carola's scripts 08–10.** Carola wrote them and uploaded them on 30.11 as `*-2.py` files in the repo root.
  - The math was correct: the per-CpG differences add up exactly to the group gap.
  - **Found:**
    - the scripts crash where they were uploaded;
    - the plan's group contrast compares 80+ people with people of all ages, so it mostly measures age;
    - its caption describes red bars that do not exist;
    - the `weight` column is empty for the 6 CpGs shared by both clocks;
    - the blue/red colours clash with Horvath's blue.
  - **Fixed all of these** after "fix the issues": moved the scripts to `scripts/`, corrected the captions, colours and column. It pointed out that editing Carola's files broke the plan's ownership rule, and that Carola should be told.
- **UI restyle** of Pair A's page (commit `0052094`, "ui improvement").

## Decisions
| AI suggestion | Decision | Why |
|---|---|---|
| Make the age-matched contrast (bad 80+ vs. good 80+) the main figure | accepted | The all-ages contrast is confounded by age |
| Verdict "partly supported" instead of "supported" | accepted | Compression under 60 explains part of the error |
| Restyle with dark mode | refined: light mode only, tool layout | Should look like an analysis tool, not a slide |

## What it shows
- The AI's review of Carola's code found a real analytical flaw: the group contrast was confounded by age. That flaw came from the plan the AI itself had written on 27.11.
- In this session the AI kept a log file (`ali_log.csv`), but it was never committed. This record replaces it.
