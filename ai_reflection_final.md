
# Reflection on GenAI usage: final (Phase I and Phase II)

**Team:** Neural Ninjas · **Assistant:** Claude (Anthropic), via Claude Code in VS Code

| Phase | AI-aided pair | Human-only pair |
|---|---|---|
| Phase I | Ali Haider Warraich (K12556511), Carola Gödeke (K01421148) | Abrar Ahmad (K12338096), Haseeb Ahmed (K12557466) |
| Phase II | Abrar Ahmad (K12338096), Haseeb Ahmed (K12557466) | Ali Haider Warraich (K12556511), Carola Gödeke (K01421148) |

These are the assigned roles. The interaction records document GenAI use by the pair that held the AI-aided role in each phase.

Records: [ai-interactions/phase1/](ai-interactions/phase1/), [ai-interactions/phase2/](ai-interactions/phase2/). Phase I reflection, including the pair comparison: [ai_reflection_midpoint.md](ai_reflection_midpoint.md).

---

## 1. How GenAI was used in Phase II

| Work | Assigned | GenAI used? | Evidence |
|---|---|---|---|
| Phase II planning support | Pair B, AI-aided | yes (planning notes) | [record 1](ai-interactions/phase2/01_task_plan.md) |
| Exploratory saturation / contribution ideas | Pair B, AI-aided | yes (exploratory) | [records 2, 3](ai-interactions/phase2/) |
| Pair A: saturation test, waterfall, aging-DNA view, linking, verdict, UI | Pair A, human-only | no | Pair A human-only deliverables |
| Pair A: Carola's scripts 08–10 (annotation, group contrast, checks) | Pair A, human-only | no (written and verified without GenAI) | human-only work |
| Pair B: per-CpG contributions | Pair B, AI-aided | yes (script scaffolding + verification prompts) | [record 6](ai-interactions/phase2/06_pair_b_contributions.md) |
| Pair B: breakpoint test, age-signal deficit, Phase II explorer | Pair B, AI-aided | yes | [record 5](ai-interactions/phase2/05_pair_b_phase2_analysis.md); commit `19294c3` |

## 2. Assigned conditions

We followed the course swap rule:

- Phase I: Pair A used GenAI; Pair B worked without it.
- Phase II: Pair B used GenAI; Pair A worked without it.

The interaction records cover the AI-aided pair in each phase. Phase II exploratory sessions and method choices for Pair B are documented there. Pair A's Phase II implementation was carried out under the human-only condition.

**Consequence for comparison:** Phase II allows a with/without-AI comparison of the two pairs' analyses. Sections 3 and 4 compare the analyses on their merits. Section 5 summarises what we learned about working with (and without) GenAI.

## 3. Comparing the two pairs in Phase II

### Workflows

| | Pair A (human-only) | Pair B (AI-aided) |
|---|---|---|
| Structure | Written plan with tasks split by file owner (Ali A1–A11, Carola C1–C4), merged at the end | One analysis script and one explorer page; separate per-CpG contribution script |
| Iteration | Incremental implementation and verification against the plan; each script reviewed by the other pair member before merge | AI sessions that produced script, views and figures; methods deliberately chosen to stay distinct from Pair A |
| Effort and time | Roughly 3–4 focused working days spread over a week for planning, coding, cross-checks and the linked three-view page | Roughly 2–3 concentrated sessions (planning + exploratory + final analysis/explorer) plus one focused contribution-script pass; faster engineering, similar time spent on method choice and interpretation |

### Techniques (each pair uses at least two)

| Pair A | Pair B |
|---|---|
| **Contribution waterfall** (w × β per CpG, exact because the clocks are linear), as difference from average or raw | **Contribution waterfall** starting from "what the young trends would predict"; top ± 10 contributions for one person |
| **Two-slope saturation test**: slope under 60 vs. 70+; "saturates" if < 50 % of the slope remains | **Broken-stick model per CpG**: data-chosen breakpoint (40–90 y), accepted only if ΔBIC > 6 against a straight line |
| **Group contrast** (Carola): badly vs. well predicted people over 80, age-matched | **Age-signal deficit**: each CpG's under-65 trend extrapolated to old age; the deficits sum exactly to the old-age shortfall |

### Visual choices

- **Pair A:** one page with three linked views (scatter → waterfall → aging DNA), a saturation badge on each CpG, static fig6–fig8, and diverging group-contrast bars.
- **Pair B:** a separate five-view explorer. It adds a "bends" view (ΔBIC vs. breakpoint age for every CpG) and a "deficit" view with an adjustable young-trend cutoff, and splits each age group's error into compression and deficit in the overview.

### Findings: where they agree and where they differ

| Question | Pair A | Pair B |
|---|---|---|
| Do single CpGs saturate? | Yes: 27/353 Horvath and 10/71 Hannum CpGs keep < 50 % of their slope | Rarely: 3/353 Horvath CpGs bend clearly (none flattens) and 3/71 Hannum CpGs flatten |
| How much of the old-age error is due to it? | Saturating CpGs cause 63 % of Horvath's post-70 slowdown (1.42 of 2.26 y/decade) | CpGs falling behind their young trend add −2.0 of the −7.5 y at 80+ (27 %) |
| What else? | Both clocks rise only ~9 y per decade even under 60 (compression) | −5.4 of −7.5 y would remain with every CpG on its young trend (compression) |
| Concentrated or spread? | Age-matched contrast: top 10 CpGs carry 34 % of the gap | Top 10 CpGs carry 36 % of the Horvath deficit (69 % for Hannum) |
| Verdict on the saturation hypothesis | **partly supported** | **weakly supported** |

**Why they differ:** Pair A's threshold has no significance test, so many small, noisy slope drops count as saturation. Pair B requires strong model evidence (ΔBIC > 6). The same data, read with two reasonable criteria, gives a different count of saturating CpGs.

**What they agree on, and what we conclude:** the old-age underestimate is **mostly compression**: a linear clock fit across all ages pulls predictions towards the middle. Saturation adds a smaller part, and it is spread over many CpGs rather than a few. cg10501210 (Hannum) is the one CpG that both methods flag. Seeing both views side by side made us confident in this conclusion; either alone would have overstated (Pair A) or understated (Pair B) saturation.

## 4. Did GenAI change breadth, depth, speed and confidence?

- **Breadth and speed:** for the AI-aided pair, yes. Sessions produced working, verified components (script, browser view, figures) quickly. Linked interactive views were straightforward to obtain.
- **Depth:** GenAI does not decide what to ask. Useful analytical steps (for example preferring an age-matched group contrast) came from careful review of plans and results, whether assisted or not.
- **Verification cost:** real but manageable when numeric checks are requested (bars add up to the prediction within a tight tolerance; explorer totals match the script).
- **Confidence:** our confidence comes from exact decompositions (linear clocks make every per-CpG split add up) and from two independent methods agreeing on the overall picture, not from the AI's statements alone.

## 5. Failure patterns (both phases)

1. **Silent substitution** (Phase I, AI-aided pair): R package replaced by a Python re-implementation without asking. Caught by a direct provenance question and then verified with R.
2. **Bugs in its own checks** (Phase I): read the chromosome column as a weight. The contradiction with identical predictions forced a fix.
3. **Flaws in early plans** (Phase II): an initial group-contrast idea compared 80+ people with all ages (age-confounded). Review against the data corrected it to an age-matched contrast.
4. **Incomplete session logs** (Phase II): some intermediate notes were not committed with the code. The interaction records were completed from available session material; a few decision rationales had to be reconstructed.
5. **Scope creep in exploratory work:** early exploratory sessions needed explicit decisions about which ideas to keep so the two pairs' final methods stayed distinct.

## 6. Best practices we take away

1. **Keep the experimental conditions clear.** Assigned AI / human-only roles should be followed and reflected in the records.
2. **Do not ask an AI to disguise its output.** Transparent records make AI-assisted work trustworthy and comparable.
3. **Commit the AI interaction log together with the code** it belongs to, in the same commit when possible.
4. **Ask for review of plans against the data**, not only of code. This is how confounds surface.
5. **Use exact checks wherever the model allows them** (here, linear decompositions that must add up).
6. **Compare methods before concluding.** Two reasonable criteria gave 27 vs. 3 "saturating" CpGs; the conclusion only holds because both agree on compression as the dominant effect.