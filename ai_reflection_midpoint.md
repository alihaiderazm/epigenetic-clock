# Reflection on GenAI usage: Phase I (midpoint)

**AI-aided pair (Phase I):**
- Ali Haider Warraich, K12556511
- Carola Gödeke, K01421148

**Team:** Neural Ninjas · **Assistant:** Claude (Anthropic), via Claude Code in VS Code

**Human-only pair (Phase I):**
- Abrar Ahmad, K12338096
- Haseeb Ahmed, K12557466

**Detailed records:** [`ai-interactions/phase1/`](ai-interactions/phase1/)

---

## 1. How we used GenAI

We used Claude for three things in Phase I:

1. **Concept** (Carola): drafting the project concept, team brief and a first interactive sketch with invented data.
2. **Implementation** (Ali): the assistant ran in the editor with access to files and the terminal. It downloaded the GEO data, wrote the Python pipeline, applied both clocks, computed metrics and a perturbation test, and built the interactive D3 view.
3. **Verification and submission:** cross-checking against the official methylclock R package, producing the figures and the progress video, and structuring this repository.

The questions, the scope and the acceptance of every result stayed with us. The assistant proposed and executed; we decided what to keep.

## 2. What worked well

- **Rich context was the most effective prompt.** Our kickoff prompt was a short instruction, but it came with the full concept document attached. From that, the AI derived the midpoint deliverables in our own timeline: filterable predicted-vs-real view, noise slider, first findings. It also respected the scope we had set (core only, extras later).
- **Speed on engineering work.** Streaming a 1.2 GB matrix, implementing the Horvath age transformation and making a browser view that recomputes both clocks live would have taken us much longer. That left time to think about the findings.
- **Careful details we had not asked for.**
  - It used the exact published Horvath intercept instead of a rounded one.
  - Before reporting a "plate effect", it checked that plates are confounded with age and ethnicity, and reported the age-adjusted value (±3 y) instead of the misleading raw one (up to 8 y).
- **It checked its own output** when it could: it rendered the page in a headless browser and compared browser predictions with Python (≤ 0.02 y).

## 3. What did not work: failure patterns

- **Silent substitution.** Our concept named methylclock (R). R was not installed, so the AI re-implemented the clocks in Python and took the weights from another source. It wrote this into a documentation file but did not stop to ask. We only realised it when we asked: *"how did you apply methylclockData directly?"*
- **A bug in the AI's own verification.** The first cross-check script reported a Hannum weight mismatch of 44.7 while the predictions were identical. The script had read the chromosome column as the weight. The AI noticed the contradiction and fixed it, but a less consistent result could easily have gone unnoticed.
- **Drafts that need trimming.** The first video narration was 302 s, just over the 300 s limit.
- **Knowledge it cannot have.** Which pair uses AI, and what the non-AI pair did, had to come from us. The AI correctly left a visible TODO for Pair B rather than inventing their findings.

## 4. How we verified AI output

| AI output | How we checked it | Result |
|---|---|---|
| Python implementation of both clocks | official methylclock 1.18.0 on the same input | identical, max diff 0.0000 y |
| Clock coefficients (biolearn CSVs) | methylclockData 1.20.0 | identical (353 + intercept / 71) |
| Browser recomputation (noise slider) | compared with Python predictions | max diff 0.02 y (rounding) |
| "Batch effect" claim | plate × age × ethnicity table; age-adjusted residuals | raw effect mostly age; ±3 y remains |
| Charts, slides, UI | rendered and inspected visually | legend overlap, bullet alignment and small screenshot fixed |

## 5. Influence on our analysis

- The verification step changed how we read **Finding 2**. Hannum overestimates by +4.7 y on its own training data; without the cross-check we would have suspected our own code. Now we know it is real clock behaviour.
- The AI's confounding check changed **Finding 3** from "plates cause large errors" to "plates are confounded with age, and a smaller batch effect remains".
- The research questions, the hypothesis and the interpretation of the age-dependent bias (**Finding 1**) are ours, from the concept. The AI made them testable quickly.

## 6. Best practices we take into Phase II

1. Give the AI the whole plan as context, but tell it to **ask before replacing any tool or data source** named in the plan.
2. After each AI-built step, ask a **provenance question**: "which source/tool did you actually use for X?"
3. Turn doubts into **reproducible checks** (a script with a number), and check that a verification result is consistent with the other evidence before trusting it.
4. Keep the **interaction log as we go.** Reconstructing it afterwards loses the reasons for decisions.

In Phase II we work **without** GenAI, while Abrar and Haseeb use it. We expect the Phase II tasks (contribution waterfall, aging-DNA view) to take us longer without AI. They also depend more on domain interpretation, where our own judgement mattered most in Phase I.

## 7. Comparing the two pairs (added for the final submission)

*Added after the midpoint feedback: "Complete the AI reflection by comparing the two pairs' workflows, visual choices and findings." Where we have no evidence for Pair B's side, the gap is marked **[Pair B]** for Abrar and Haseeb to fill in.*

### Workflows

| | Pair A (AI-aided) | Pair B (human-only) |
|---|---|---|
| Process | One long Claude Code session (09.11): download, parsing, clocks, metrics, perturbation, D3 tool, R cross-check, video | **[Pair B: how you worked, which tools, how long it took]** |
| Code | 498 lines of Python in 5 scripts plus a 60-line R cross-check; D3 page that recomputes both clocks in the browser | 462 lines of Python in 3 scripts (`pair-b/scripts/01–03`), committed 03.12 |
| Verification | Own cross-check against methylclock (0.0000 y); browser vs. Python (≤ 0.02 y) | No independent cross-check: `pair-b/data/processed/crosscheck_summary.csv` is Pair A's file. Agreement with Pair A's numbers was the de facto check |
| Interactive view | Built by the AI | `pair-b/visualization/index.html` is byte-identical to Pair A's midpoint page, so Pair B did **not** build its own interactive view |

### Visual choices

| Pair A | Pair B |
|---|---|
| Interactive predicted-vs-real scatter with filters and noise sliders | Static slide charts |
| Residual vs. age as a continuous scatter with 5-year band means; trend as **years per decade** (−2.0 / −1.6) | Bias per age band as grouped bars; trend as a single **residual–age correlation** (r = −0.51 / −0.48) |
| Error band shown as "off by > 8 y" highlighting per person | **Share off by > 8 y per age band** as bars. This made one thing obvious that Pair A's views showed but our slides never said: 57 % of under-40s are off by > 8 y on Hannum |
| Batch effect (plate) and stability (noise / missing CpGs) charts | Hannum bias by sex as a separate bar chart |

### Findings

- **Same core answer, independently computed numbers:** MAE 4.8 / 5.5 y, Horvath −7.5 y at 80+, Hannum +4.7 y, men +6.0 vs. women +3.6 y.
- **Only Pair A:** the official-package verification, the plate effect confounded with age (±3 y after adjustment), and the noise and missing-CpG stability (RQ2).
- **Pair B's emphasis that we missed:** Hannum's problem is mainly with the *young*; more than half of under-40s are off by > 8 y. Pair A framed Hannum as "overestimates almost everyone".

### What the comparison tells us about GenAI

- **Breadth:** with AI, Pair A covered both research questions plus verification and a live tool in one session. Pair B covered RQ1 only by the midpoint.
- **Confidence:** Pair A's confidence rested on a numeric check against the official package. Pair B's rested on reaching the same numbers as Pair A, which is a weaker kind of evidence.
- **Different framing:** the human-only pair chose simpler, more direct charts (per-band shares), and those surfaced a finding the AI-aided pair under-reported.
- **Not independent everywhere:** sharing Pair A's dashboard and cross-check file means the Phase I comparison is only clean for the slide charts and the scripts. **[Pair B: confirm or correct]**
