# Survival Hazard Research

> `design.md` documents why the model works the way it does.
> `methodology.md` is the report-facing description.
> This file is the evidence: current support and challenges for the
> model's design and constants.

## Overview

Survival Hazard models feeding episodes as survival events with
day-part-specific Weibull hazards. The key research questions are:

1. How well does the model forecast under canonical multi-window
   evaluation?
2. Do canonical replay results support the current
   `OVERNIGHT_SHAPE` and `DAYTIME_SHAPE` constants?
3. Do the internal Weibull fitting diagnostics point in the same
   direction as canonical replay, or do they diverge?
4. Do the volume-covariate and breastfeed-merge checks justify any
   change to the current production design?

## Last run

| Field | Value |
|---|---|
| Run date | 2026-04-23 |
| Export | `exports/export_narababy_silas_20260423.csv` |
| Dataset | `sha256:086c63c99ab5c4230dba94aa5ecf1d7b62d6d9f77d2a72d0e3920629def4096b` |
| Command | `.venv/bin/python -m feedcast.models.survival_hazard.analysis` |
| Canonical headline | 66.8 |
| Availability | 26/26 windows (100%) |
| Full output | [`artifacts/research_results.txt`](artifacts/research_results.txt) |

> **Staleness check:** if the current export differs from the one
> listed here, re-run the command above to refresh results.

## Methods

### Canonical evaluation and tuning

**Canonical evaluation** calls `score_model("survival_hazard")`
through the shared replay infrastructure. This produces a multi-window
aggregate (lookback 96h, half-life 36h, episode-boundary cutoffs) that
is directly comparable across all models. The research script enables
`parallel=True` for this path because window-level parallelism is safe
for a fixed constant set and keeps the canonical run practical.

**Canonical tuning** sweeps `OVERNIGHT_SHAPE` and `DAYTIME_SHAPE`
jointly via `tune_model()`. The current sweep is a mixed-resolution
198-candidate grid:

- `OVERNIGHT_SHAPE`: `2.0, 2.25, 2.5, 2.75, 3.0, 3.5, 4.0, 4.25, 4.5, 4.75, 5.0, 5.25, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0`
- `DAYTIME_SHAPE`: `1.0, 1.25, 1.375, 1.5, 1.625, 1.75, 1.875, 2.0, 2.5, 3.0, 3.5, 4.0`

The grid has been extended downward on overnight twice: the original
40-candidate grid bottomed out on the low corner, and the 20260416
sweep found the optimum below the 154-candidate grid's OS=3.0 floor.
The 20260420 sweep added `DAYTIME_SHAPE=1.375` as a quarter-step
between 1.25 and 1.5 after ad hoc probes found the optimum sitting on
that seam. Scale is still estimated at runtime; only the fixed shape
parameters are tuned canonically.

### Objective comparison contract

Canonical and internal diagnostics answer different questions.
Canonical evaluation uses the shared replay stack: bottle-only scoring
events, episode-boundary cutoffs over the most recent 96 hours, and the
24-hour headline scorer applied to the shipped chained-median
forecaster. The internal diagnostics fit or test the gap distribution
more directly: weighted MLE on observed gaps and walk-forward gap/count
errors. When these objectives disagree, the comparison is between a
distribution-fit question and a shipped-forecast-quality question, not
between two equivalent estimators of the same target.

### Model-specific diagnostics

**Raw-gap Weibull fits** (Sections 1-4) establish the basic hazard
shape, the overnight/daytime regime split, and the volume-covariate
signal on the uncollapsed bottle-only event stream.

**Discrete hazard comparison** (Section 5) is a historical design
alternative. It asks whether a more flexible non-parametric hazard is
actually needed. On the current export it remains a useful baseline,
not a production contender.

**Raw walk-forward comparisons** (Sections 6-7) compare plain Weibull,
volume-adjusted Weibull, and the day-part split on gap MAE / feed-count
MAE. This is the main local evidence that the overnight/daytime split
is real and helpful.

**24h holdout replay** (Section 8) is a sanity check that the shipped
model can forecast the most recent full day from only prior data.

**Simulation-study constraint:** The analysis MLE and the shipped
forecaster validate different objects. Shape-recovery tests are
cleanest on direct day-part gap samples drawn from known Weibull
distributions. Shipped-forecast and replay tests should use
chronological histories and compare against the deterministic
median-path target, with the first forecast gap anchored to the last
feed's day-part rather than the cutoff wall clock.

**Episode-level analysis** (Section 9) re-runs the key fitting and
walk-forward logic on cluster-collapsed episodes. This is the evidence
for the episode-history design choice in `design.md`.

**Episode-level volume overlay testing** (Section 9) asks a narrower
question than the canonical sweep: not "does volume matter at all,"
but "does the current scalar AFT overlay improve this model?" That is
why this section remains diagnostic even when the likelihood-ratio test
is significant.

**Breastfeed merge policy comparison** (Section 10) checks whether
merging estimated breastfeed volume into bottle events changes episode
boundaries. This matters here because the clustering rule's extension
arm depends on the later event's volume.

## Results

### Canonical findings

The current production constants (`OVERNIGHT_SHAPE=4.0`,
`DAYTIME_SHAPE=1.375`) score:

| Metric | Score |
|---|---|
| Headline | 66.8 |
| Count | 90.5 |
| Timing | 49.7 |

All 26 windows scored (100% availability). Headline improved +0.93
over the prior constants (5.5/1.375) on this export, with the gain
concentrated in timing (+1.68); count gave back 0.60. The prior
constants regressed from 69.47 on the 20260420 export to 65.87 here,
a -3.60 drop driven almost entirely by timing (-5.67).

The 216-candidate canonical sweep identifies `(2.0, 1.0)` as the
overall top at headline 68.12, +1.32 over the chosen interior plateau
point. Top 4 all sit at DT=1.0 across OS=2.0-2.75, spread 1.2
headline. The 5th-ranked candidate is the best DT>1 option:
`(3.5, 1.25)` at 66.91, slightly above the chosen `(4.0, 1.375)` at
66.80. The current point is interior: OS=3.5 scores 65.99 (local dip
at DT=1.375), OS=4.25 scores 66.74; DT=1.25 scores 66.38 and DT=1.5
scores 66.18.

`(2.0, 1.0)` was rejected despite its canonical advantage:

- **Count precision loss.** It predicts 10 feeds per 24h consistently
  vs 7.6 actual mean (and 7-9 actual range). The chosen `(4.0, 1.375)`
  predicts 9 consistently — still an overshoot, but a smaller one.
- **Structural boundary.** DT=1.0 is the exponential/memoryless shape;
  DT<1 inverts the hazard-increasing assumption this model is
  designed around. Dropping DT to 1.0 effectively abandons the
  day-part hazard distinction at the daytime regime.

Per-window outcomes under the chosen constants are mixed on the tail.
The top-weight window (04-22T07:11, weight 1.0) scores 70.5, the
second-highest (04-22T05:43, weight 0.972) scores 71.6, and the
third-highest (04-22T01:00, weight 0.888) scores 53.2 — the sharp
drop on the third-highest is the chained-median forecaster missing
the single-wake Apr 22-23 pattern, not a DT=1.375 issue (every
non-boundary candidate scores 53-63 on this window).

### Diagnostic findings

**Day-part split remains justified:** On the raw bottle-only event
stream, day-part split Weibull beats discrete hazard, plain Weibull,
and naive baselines on one-step walk-forward gap MAE:

| Model | gap1 MAE |
|---|---|
| Naive last-gap | 1.012h |
| Naive mean-3-gaps | 0.945h |
| Discrete hazard | 0.830h |
| Plain Weibull | 0.807h |
| Day-part split Weibull | 0.739h |

This still supports the overnight/daytime regime split in `design.md`
at the distribution level. Raw-fit overnight dropped to 4.75 (from
5.66 on the prior export), matching the broader softening signal.

**Episode history still adds signal but the delta is narrowing:** Raw
bottle-only events (350) collapse to 314 episode events, absorbing 36
cluster feeds. The direct day-part Weibull fits sharpen only modestly
after collapsing: overnight `4.75 -> 5.08`, daytime `2.25 -> 2.56`.
Compared to the prior export's raw->episode deltas (+0.58 overnight,
+0.50 daytime), the improvement has narrowed to +0.33 / +0.31. This
is consistent with cluster feeds becoming rare in the new window:
the agent insights report zero multi-feed clusters across Apr 17-22.

**Internal MLE and canonical replay are softening together:** The
episode-level MLE fit prefers shapes `(5.08, 2.56)`; canonical replay
picks `(4.0, 1.375)` as the interior plateau choice (with `(2.0, 1.0)`
as the sweep corner winner if DT=1.0 were acceptable). The overnight
MLE dropped -1.16 units from the prior export (6.24 -> 5.08), the
first substantive MLE shift in the tracked history
(prior: 5.96 -> 6.02 -> 6.24). Canonical overnight dropped -1.5 units
(5.5 -> 4.0). Both moved in the same direction and by a similar
magnitude — the canonical-preferred softening is not divergence from
the data-generating distribution; it is tracking it. The overnight
canonical/MLE gap (1.08 units) is inside the range seen across recent
exports (0.04 - 3.27 units).

The softening aligns with the agent insights: the bedtime-to-first-
night gap stretched from 4.3-4.8h on Apr 17-19 to 5.8h on Apr 21 and
6.6h on Apr 22, and Apr 22-23 was a single-wake overnight covering
11.5h. Variability in overnight gaps broadened; a softer Weibull
accommodates the wider right tail.

**Half-life trade-off stays real:** In the episode-level walk-forward
diagnostic, the current `168h` is best on both gap1 MAE (`0.742h`) and
feed-count MAE (`0.83`). The ordering is clean: every shorter
half-life scores materially worse on both metrics
(48h=0.934/1.39, 72h=0.858/1.13, 120h=0.781/0.91).

**Volume overlay remains rejected, and the LR signal stays weak:**
On episode-level data, the scalar AFT volume overlay's LR statistic
is 2.484 on this export (vs 3.001 on 20260420 and 14.643 on 20260416),
still not significant at p<0.05. Every positive beta continues to
worsen walk-forward performance relative to the no-volume baseline,
so the disposition is unchanged. The raw-event LR statistic also
stayed low at 0.725. If the effect keeps weakening on future exports,
the cross-cutting volume-gap article's "supported but modest"
conclusion may need revisiting.

**Breastfeed merge still does nothing structural:** Bottle-only and
breastfeed-merged inputs produce identical episode boundaries on the
current export. Only three episode volumes differ, and because the
current production model does not use a volume covariate, merge
policy has no effect on its forecasts.

**Holdout: count overshoot concentrated on the overnight section.**
The shipped model predicts 10 feeds vs 8 actual in the 24h holdout
ending 04-22T07:11 (count error 2), with 2.01h mean timing error on
8 matched pairs. The first six gap predictions are excellent
(errors 0.19h, 0.72h, 1.27h, 1.06h, 0.88h, 0.38h). The last two err
sharply (4.89h at 21:16 vs 02:09 and 6.73h at 00:27 vs 07:11) because
the actual Apr 22-23 overnight was a single-wake-up pattern while
the chained median predicts two overnight feeds spaced ~3.2h apart.
The chained-median forecaster cannot represent "one wake-up or two"
probabilistically — this is a structural limit, not a shape-tuning
issue.

## Conclusions

**Disposition: Re-tuned.** `OVERNIGHT_SHAPE` changed from `5.5` to
`4.0`. `DAYTIME_SHAPE` unchanged at `1.375`.

The 20260423 export (20 new rows vs the 20260420 export) regressed
the prior constants (5.5/1.375) from 69.47 to 65.87 headline
(-3.60), driven almost entirely by timing (-5.67). The 216-candidate
canonical sweep identifies `(2.0, 1.0)` as the overall top at 68.12,
but that point is rejected for count precision (10 predicted vs 7-8
actual per day) and for abandoning the day-part hazard-increasing
structure at the DT=1.0 exponential boundary. The chosen `(4.0, 1.375)`
is the interior plateau pick: +0.93 headline over current, +1.68
timing, -0.60 count, with DT unchanged.

The -1.5-unit overnight swing continues the tracked oscillation but
coincides with a matching -1.16-unit MLE drop on this export (overnight
MLE 6.24 -> 5.08). For the first time in the recent series the MLE
and canonical moved together and by similar magnitudes, so the
softening reflects a real distributional shift, not only a
production-forecaster artifact. The daytime MLE also softened
(3.06 -> 2.56), but DT did not need to move — the daytime
MLE/canonical gap stays in the range it has occupied across the
tracked history, and agent insights confirm daytime cadence is
unchanged at 1.5-3h.

The overnight oscillation sequence
(4.75 -> 7.5 -> 4.5 -> 6.0 -> 2.75 -> 5.5 -> 4.0) now spans 4.75
shape units across seven exports. The latest swing (-1.5) is inside
the `>=1.5-unit` threshold noted in the prior research.md as the
trigger for reconsidering the fixed-shape architecture. The trend
is toward softer overnight shapes: the last three canonical picks
(2.75, 5.5, 4.0) have a declining envelope and now track the dropping
MLE. An adaptive-shape or shape-from-recent-variance formulation
is the natural next experiment if softening continues.

## Open questions

### Model-local

- **Fixed-shape architecture stability.** The overnight oscillation
  (4.75 -> 7.5 -> 4.5 -> 6.0 -> 2.75 -> 5.5 -> 4.0) now spans 4.75
  shape units across seven exports. The latest -1.5-unit swing hits
  the threshold flagged last cycle as the trigger for reconsidering
  fixed shapes. Unlike earlier swings, this one coincides with a
  -1.16-unit MLE drop, so the softening is not only a
  production-forecaster artifact. Candidate interventions: adaptive
  shape estimation within the lookback window, a longer lookback for
  shape estimation (to absorb week-to-week noise), or a shape
  floor/ceiling to bound the oscillation. Each changes the model
  structure, not just a constant.
- **Chained-median cannot represent the "one wake-up or two" pattern.**
  The holdout 24h (04-22T07:11 cutoff) predicts 10 vs 8 actual with
  first-gap error of only 0.19h; the error is in the overnight
  section where the model generates two predicted feeds (21:16 and
  00:27) against a single actual feed at 02:09. The chained-median
  design emits a deterministic sequence of medians; it cannot express
  a 50/50 one-vs-two wake-up probability. Softer shapes widen each
  gap median but do not reduce the number of chained steps fitting
  in a 24h horizon. If single-wake overnights continue, a structural
  change (e.g. stochastic chain termination, or a count-calibrated
  stop rule) would help more than further shape softening.
- **Canonical prefers DT=1.0 boundary but structurally we cannot go
  there.** The 216-candidate sweep's top 4 all sit at DT=1.0
  (exponential/memoryless). Softening DT to 1.0 would score +1.32
  headline but over-predict count substantially and abandon the
  day-part hazard-increasing design premise. The size of this
  boundary preference suggests the production forecaster is bumping
  into the chained-median structural limit (previous bullet), not
  that daytime is actually memoryless.
- **Can volume help under a different formulation?** The scalar AFT
  overlay's LR has declined across the last three exports
  (14.6 -> 3.0 -> 2.5), now well below significance. Every positive
  beta continues to worsen walk-forward. A residual or
  regime-specific volume term may still be worth testing, but the
  declining LR reduces urgency. Treat as a new model idea, not a
  tweak to the rejected overlay.

### Cross-cutting

- **MLE/canonical overnight gap now tracks together, for the first
  time in the tracked series.** History of MLE vs canonical overnight:
  20260413 (5.96 vs 6.0, gap 0.04), 20260416 (6.02 vs 2.75, gap 3.27),
  20260420 (6.24 vs 5.5, gap 0.74), 20260423 (5.08 vs 4.0, gap 1.08).
  Across the first three exports, the MLE moved <0.3 units; the
  variation was almost entirely in what the 96h production window
  rewarded. This export is the first substantive MLE shift
  (-1.16 units) and it moves in the same direction as canonical
  (-1.5 units). The canonical-preferred softening is tracking a real
  distributional shift rather than diverging from it. The
  stacked-generalization question in
  `feedcast/research/README.md` remains the right frame for the
  overall divergence pattern, but this export weakens the reading
  that canonical replay's overnight shape is unrelated to
  distributional regularity.
- **Volume-gap LR test continues weakening.** Raw-event LR is 0.725
  on this export (vs 0.73 prior, 2.18 earlier); episode-level LR is
  2.484 (vs 3.001 prior, 14.643 two exports back). Neither is
  significant. The cross-cutting `volume_gap_relationship/` article
  currently rates the effect as supported but modest; the continued
  weakening makes the earlier "supported" reading look increasingly
  like a data artifact from a narrow prior window.
- **Timing as shared bottleneck:** Timing (49.7) continues to lag
  count (90.5). The gap widened slightly on this tune (41.1 point
  spread here vs 37.0 on the prior export). This pattern persists
  across all models, see `feedcast/research/README.md`.
