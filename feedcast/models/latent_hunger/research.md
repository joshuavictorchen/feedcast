# Latent Hunger Research

> `design.md` documents why the model works the way it does.
> `methodology.md` is the report-facing description.
> This file is the evidence: current support and challenges for the
> model's design and constants.

## Overview

Latent Hunger models feeding as a hidden hunger state that rises over
time and is partially reset by each feed. The key research questions
are:

1. How well does the model forecast under canonical multi-window
   evaluation?
2. Is the production `SATIETY_RATE` well-tuned under canonical scoring?
3. Do the internal walk-forward diagnostics (gap MAE, feed count MAE)
   agree with canonical ranking direction?
4. Does the evidence still support the multiplicative satiety design
   over the additive alternative?

## Last run

| Field | Value |
|---|---|
| Run date | 2026-04-23 |
| Export | `exports/export_narababy_silas_20260423.csv` |
| Dataset | `sha256:086c63c99ab5c4230dba94aa5ecf1d7b62d6d9f77d2a72d0e3920629def4096b` |
| Command | `.venv/bin/python -m feedcast.models.latent_hunger.analysis` |
| Canonical headline | 65.0 |
| Availability | 26/26 windows (100%) |
| Full output | [`artifacts/research_results.txt`](artifacts/research_results.txt) |

> **Staleness check:** if the current export differs from the one
> listed here, re-run the command above to refresh results.

## Methods

### Canonical evaluation and tuning

**Canonical evaluation** calls `score_model("latent_hunger")` through
the shared replay infrastructure. This produces a multi-window
aggregate (lookback 96h, half-life 36h, episode-boundary cutoffs) that
is directly comparable across all models.

**Canonical tuning** last ran as a multi-stage sweep via `run_replay.py`:
a coarse sweep (0.03–3.0) to characterize the landscape, then a refined
sweep (0.04–0.18) to map the active plateau, then a joint
sr × half-life cross-check (sr=0.07–0.11, hl=72–240) at the plateau
interior.

Growth rate is estimated at runtime from recent episodes and is not
overridable via constant overrides, so it is not part of the sweep.
Candidates are ranked by availability tier first, then headline score.

### Objective comparison contract

Canonical and internal diagnostics answer different questions. Canonical
evaluation uses the shared replay stack: bottle-only scoring events,
episode-boundary cutoffs over the most recent 96 hours, and the 24-hour
headline scorer. The local diagnostics use the model's own merged,
episode-collapsed history and optimize walk-forward gap/count errors
such as `gap1_MAE`, `gap3_MAE`, and feed-count MAE. When these
objectives disagree, interpret the result as a comparison between
different targets rather than as a silent tie-break between equivalent
metrics.

### Model-specific diagnostics

**Breastfeed merge impact** (Section 1) documents which events gain
attributed breastfeed volume. Currently negligible (3/350 events).

**Volume-to-gap relationship** (Section 2) measures the correlation
between feed volume and subsequent gap. This is the empirical basis for
the volume-sensitive satiety model — the design question `design.md`
addresses in its multiplicative vs. additive comparison.

**Circadian structure** (Section 3) bins gaps and volumes by time of
day. This is the evidence for the circadian modulation design decision:
volume already correlates with time-of-day (larger overnight feeds ->
longer gaps), so explicit circadian modulation adds no benefit.

**Additive vs. multiplicative satiety** (Section 4) runs parallel grid
searches to compare the two satiety models on walk-forward gap MAE.
This is the evidence for the multiplicative design choice in
`design.md`. The key signal is `pred_std`: additive collapses to
near-constant predictions while multiplicative produces meaningful
volume-sensitive variation.

**Multiplicative + circadian** (Section 5) tests whether adding
circadian modulation on top of volume sensitivity improves walk-forward
accuracy. Joint-refined parameters are the best the non-episode
exploratory search can achieve.

**Lookback window sensitivity** (Section 6) compares fitting on
different history windows (3-14 days vs. full). Informs the
`LOOKBACK_DAYS` and `RECENCY_HALF_LIFE_HOURS` choices in `design.md`.

**24h holdout** (Section 7) simulates a true holdout forecast from 24h
before cutoff, re-fitting parameters from only prior data. Tests
whether the model generalizes beyond the training window.

**Naive baseline comparison** (Section 8) benchmarks against last-gap
and mean-3-gap predictors, establishing that the model adds value
beyond simple heuristics.

**Volume prediction strategy** (Section 9) compares global vs.
recency-weighted median volumes. Informs the simulation volume choice.

**Simulation-study constraint:** Synthetic recovery tests must include
varying observed volumes; otherwise the growth-rate estimator can absorb
the satiety effect and make `SATIETY_RATE` unidentifiable. Synthetic
forecast and canonical checks should end in a constant-volume tail,
because the production forecaster simulates future gaps at the recent
median volume rather than a varying future volume sequence.

**Episode-level comparison** (Section 10) contrasts raw-event and
episode-collapsed performance. This is the evidence for the episode-
level history design decision in `design.md` — the most impactful
single change in the model's history (~20% gap MAE improvement).

## Results

### Canonical findings

On the 20260423 export, the canonical landscape kept the same shape it
took on the 20260420 export (a low-sr active plateau with a shallow
high-sr tail) and shifted up by about 1.5 headline points across the
board. The active plateau widened from sr=0.04–0.12 to sr=0.04–0.18, and
production sr=0.08 sits interior to it:

| sr | headline | count | timing |
|---|---|---|---|
| 0.03 | 63.91 | 84.45 | 48.61 |
| **0.04** | **65.01** | **86.67** | **49.66** |
| **0.05** | **65.02** | **86.67** | **49.68** |
| **0.06** | **65.02** | **86.67** | **49.67** |
| **0.08** (production) | **65.03** | **87.07** | **49.48** |
| **0.10** | **65.04** | **87.07** | **49.49** |
| **0.12** | **65.03** | **87.07** | **49.47** |
| **0.15** | **64.99** | **87.91** | **48.95** |
| **0.18** | **64.98** | **87.91** | **48.93** |
| 0.25 | 65.00 | 87.59 | 49.07 |
| 0.40 | 64.68 | 88.38 | 48.11 |
| 0.55 | 64.14 | 88.73 | 47.02 |
| 0.80 | 63.36 | 88.53 | 46.11 |
| 1.00 | 63.00 | 88.77 | 45.53 |
| 1.20 | 62.66 | 88.36 | 45.28 |
| 1.50 | 62.38 | 88.36 | 44.89 |
| 2.00 | 62.18 | 89.26 | 43.97 |
| 3.00 | 62.03 | 89.53 | 43.68 |

All 26 windows scored at 100% availability. Across the sr=0.04–0.18
plateau, headline varies by only 0.06 points (64.98–65.04), four times
wider and four times flatter than the 0.32-point plateau on the 20260420
export. The sr=0.03 count-collapse pattern is still present (84.45 count
vs. 87.07 on the plateau) and is still avoided as a production choice.

The sr≥0.25 tail has dropped further relative to the plateau
(constant-gap limit at sr=3.0 scores 62.03, three full headline points
below the plateau), confirming that the low-sr regime remains the active
surface and the high-sr saturation regime is non-competitive.

A half-life cross-check at sr=0.07/0.09/0.10/0.11 paired with
hl=72/120/168/240 showed hl=72 as the per-row best (top candidate
sr=0.07, hl=72 at headline 65.09) but only 0.06 points above production
sr=0.08, hl=168 (65.03). hl=240 underperforms by ~0.05 across all sr.
The landscape is essentially flat along the half-life axis inside this
neighborhood, so `RECENCY_HALF_LIFE_HOURS=168` is retained.

Per-window performance shows no systematic weakness in the new
long-overnight windows. The 2026-04-22T01:00 overnight anchor scores
headline 68.8 (timing 59.0) and the 2026-04-21T19:13 bedtime anchor
scores headline 74.0 (timing 70.0). The weakest windows sit in mid-day
cluster-prone stretches (53.5, 53.9, 55.7, all at low replay weight),
not at the evening-to-overnight transition. This is a different pattern
from the 20260420 export, where late-evening windows were the timing
bottleneck.

### Diagnostic findings

**Multiplicative vs. additive:** Multiplicative satiety (gap1_MAE=0.860h,
pred_std=0.405h at raw level) still outperforms additive (gap1_MAE=0.866h,
pred_std near 0) on prediction diversity. Additive collapses to
near-constant gaps. The design rationale in `design.md` still holds.

**Circadian modulation:** Best circadian amplitude is 0.250 with
gap1_MAE=0.731h, an improvement over no-circadian 0.860h. Joint
refinement with circadian achieves 0.719h. Production holds
`CIRCADIAN_AMPLITUDE=0.0` because the gain historically does not survive
episode-level data (where volume already encodes time-of-day effects).

**Episode-level impact:** Episode collapsing improves all metrics
(gap1_MAE 0.860h→0.793h, fcount_MAE 0.89→0.87). Volume-gap correlation
is similar at episode level (raw 0.252 vs. episode 0.238). This remains
the strongest single design decision.

**Internal vs. canonical metric disagreement:** The episode-level grid
search finds best sr=0.490 (gap1_MAE=0.793h), while canonical scoring on
this export favors much lower rates (plateau at sr=0.04–0.18). The sign
of the divergence matches the 20260420 export (internal higher than
canonical) rather than the 20260416 export (internal lower than
canonical). The magnitude tightened slightly: 0.49 vs. a plateau
interior of 0.08–0.10.

**Naive baselines:** All model variants beat last-gap (0.998h) and
mean-3-gaps (1.000h). The multiplicative constant model (0.860h) is a
14% improvement over last-gap; joint-refined multiplicative + circadian
(0.719h) is a 28% improvement.

**24h holdout:** The holdout simulation re-fits on data before
2026-04-22 05:43 and predicts 8 feeds where 7 occurred. Mean timing
error on the 7 paired predictions is 2.09h, dominated by a 9.88h miss
where the model predicted an early-morning feed at 02:03 but the next
actual event was a 16:10 afternoon feed. This is a direct consequence
of the Apr 22 overnight consolidation (11.5h single-wake window): the
holdout-fit growth rate (0.326) did not anticipate that the pattern
would extend further on the holdout day itself. The error is large but
localized.

## Conclusions

**Disposition: Keep.** `SATIETY_RATE=0.08`, `RECENCY_HALF_LIFE_HOURS=168`
retained.

On the 20260423 export the canonical landscape kept the same shape it
took on the 20260420 export. The active low-sr plateau persisted,
widened from sr=0.04–0.12 to sr=0.04–0.18, and flattened further (0.06
headline points across the plateau, vs. 0.32 previously). Production
sr=0.08 sits interior to the plateau and scores headline 65.03
(count 87.07, timing 49.48), a 1.57-point improvement over its
20260420 score (63.46) purely from holding the constant. The best
sweep candidate is sr=0.10 at headline 65.04, a 0.007-point gain that
is below the resolution of the canonical metric.

A joint sweep across sr=0.07–0.11 and hl=72–240 found sr=0.07 with
hl=72 marginally best at 65.09, a 0.06-point gain over production.
The scale of gain does not justify chasing the optimum: a 0.06-point
shift is within the per-export variation of the surface and is unstable
against the kind of pattern shifts that have restructured the landscape
on every prior retune. hl=168 has been optimal or near-optimal on every
export since it was adopted on 2026-03-27; deviating on a 0.06 gain
would trade a stable value for landscape noise.

The baby's pattern shifted substantially in the last 60 hours. Per the
agent insights, the bedtime-to-first-overnight gap jumped from
4.3–4.8h to 5.8h (Apr 21) and 6.6h (Apr 22), with an 11.5h single-wake
overnight on Apr 22→23. Volumes narrowed further (16/21 new feeds
exactly 4.00 oz). Despite this large shift, the canonical landscape
did not restructure: production sr=0.08 is still on the plateau, and
the plateau widened rather than moved. Two mechanisms explain the
absence of a landscape shift:

1. Near-uniform volume neutralizes the satiety mechanism's
   differentiation range. When almost every typical feed is 4 oz, the
   satiety effect at any low-to-moderate sr produces near-identical
   post-feed hunger states, so the headline score becomes insensitive
   to sr across the plateau.
2. The runtime growth-rate estimator absorbs the longer-gap signal
   directly. At sr=0.08 with the 4 oz median, the implied growth rate
   scales inversely with the observed gap, so a consolidating bedtime
   gap reduces the fitted growth rate without requiring a change in
   the fixed satiety constant.

The case for making `SATIETY_RATE` self-adapting from recent
volume–gap pairs remains the leading open question, but the
motivation has weakened on this export: the plateau is wide enough
that the current fixed constant performs indistinguishably from any
reasonable adaptive choice in the sr=0.04–0.18 range. If a future
export restructures the surface again (e.g., shifts back toward the
interior-peak regime at sr=1.0–1.3), the adaptive approach becomes
more valuable.

## Open questions

### Model-local

- **Canonical surface stabilizing after months of flips, weakening
  the case for runtime adaptation:** The canonical optimum has shifted six
  times in three weeks: sr=0.05 (20260327), sr=0.55 (20260410),
  sr=0.18 (20260410(2)), sr=0.55 monotonic-climbing (20260411),
  sr=1.20 interior-peak (20260416), sr=0.08 new low-sr plateau
  (20260420). On 20260423 the landscape held shape for the first time
  across two consecutive exports: the same low-sr plateau persisted
  and widened to sr=0.04–0.18. This is the first two-export run of
  landscape stability since the 20260327 baseline, which weakens the
  near-term case for making `SATIETY_RATE` self-adapting but does not
  invalidate it. One stable export is not a trend; if the next export
  restructures the surface again (especially a flip back toward the
  interior-peak regime), adaptive sr becomes the leading candidate
  again.
- **Low-sr count-timing tradeoff persists:** sr=0.03 scores 63.91
  headline on this export (below the new active plateau) with count
  collapsing to 84.45 (from 87.07 across the plateau). Unlike the
  20260420 export, on 20260423 the sr=0.03 spike is no longer above
  the plateau; the plateau's higher absolute scores now dominate the
  count-collapse outlier. The shipped constant continues to avoid this
  regime.
- **Landscape shape held between exports:** On 20260420 the active
  plateau sat at sr=0.04–0.12 with a 0.32-point span. On 20260423 the
  same plateau widened to sr=0.04–0.18 and flattened to a 0.06-point
  span. The sr≥0.25 tail dropped further relative to the plateau
  (sr=3.0 now 3.0 points below the plateau, up from 1.5). This is the
  first time since the 20260327 baseline that the landscape shape has
  been stable across two consecutive exports, suggesting the surface
  may be converging on a stable regime as the baby's pattern
  consolidates. Whether this stability persists is the key question
  for the next retune.
- **Internal-canonical divergence sign stable from prior export:**
  Internal episode gap1_MAE prefers sr=0.490 on this export; canonical
  prefers sr=0.04–0.18. Internal still favors a higher sr than
  canonical, matching the 20260420 direction. The magnitude tightened
  slightly (internal 0.49 vs canonical plateau interior 0.08–0.10).
  With the canonical surface also holding shape, the internal-canonical
  gap is now reading as a feature of this consolidating-pattern regime
  rather than tracking surface restructuring. Worth revisiting in the
  stacked-generalization investigation.

### Cross-cutting

- **Timing as shared bottleneck:** Timing (49.5 at production constants
  on 20260423) remains substantially weaker than count (87.1). Timing
  improved 4.0 points from its 20260420 value (45.5) purely from the
  baby's pattern consolidating; no constant changed. The pattern
  persists across all five models; see `feedcast/research/README.md`.
- **Internal vs. canonical metric divergence stable from prior
  export:** See the model-local entry above. For the first time across
  two consecutive exports, the divergence sign and rough magnitude
  held. If other models show the same stability on 20260423, the
  stacked-generalization investigation can read the current gap as a
  structural feature of this pattern regime rather than
  landscape-dependent noise.
- **Canonical landscape stability as a pattern-consolidation signal:**
  After three consecutive exports of landscape flips (20260411:
  monotonic climb → 20260416: interior peak → 20260420: collapsed band
  with low-sr plateau), the 20260423 export held the 20260420 shape.
  This coincides with the baby's pattern consolidating further:
  bedtime gap extending from 4.3–4.8h to 6.6h+ and volumes narrowing
  to mostly-4oz. If other models also show stabilized canonical
  surfaces on 20260423, "landscape-shape stability as
  pattern-consolidation indicator" becomes a promotion candidate for a
  shared research article.
