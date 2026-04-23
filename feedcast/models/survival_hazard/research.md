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
| Run date | 2026-04-20 |
| Export | `exports/export_narababy_silas_20260420.csv` |
| Dataset | `sha256:32f132d7269668c4a6a074d8defcd5f0be8f886f90be367325831c743867131a` |
| Command | `.venv/bin/python -m feedcast.models.survival_hazard.analysis` |
| Canonical headline | 69.5 |
| Availability | 25/25 windows (100%) |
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

The current production constants (`OVERNIGHT_SHAPE=5.5`,
`DAYTIME_SHAPE=1.375`) score:

| Metric | Score |
|---|---|
| Headline | 69.5 |
| Count | 90.8 |
| Timing | 53.7 |

All 25 windows scored (100% availability). Headline improved +2.47
over the prior constants (2.75/1.625) on the same export. Both
components improved: count +0.82, timing +2.98. The improvement is
broad-based across the middle of the weighted window range.

The 216-candidate canonical sweep identifies the current constants as
the unambiguous best. Top 5 all sit at OS=5.5-6.5 across DT=1.25-1.375,
spread 0.2 headline. The chosen point is interior in both dimensions:
OS=5.0 scores 69.13 and OS=6.0 scores 69.40 at the same DT; DT=1.25
scores 69.40 and DT=1.5 scores 68.81 at the same OS.

Per-window outcomes are mixed on the very highest-weight tail. The
top-weight window (04-19T18:05, weight 1.0) dropped from 66.4 to 57.6
headline: count improved (83.3 to 92.4) but timing collapsed
(52.9 to 35.9) because the sharper shapes bunch predicted feeds while
the actual 24h observed 8 feeds against the model's 9 predicted with
more irregular spacing. The second-highest (04-19T16:55, weight 0.978)
improved from 73.9 to 75.6. The strongest window (04-18T12:48, weight
0.569) scores 80.3 headline. The aggregate gain comes from mid-weight
windows where sharper shapes line up with Silas's consolidating night
rhythm.

### Diagnostic findings

**Day-part split remains justified:** On the raw bottle-only event
stream, day-part split Weibull beats discrete hazard, plain Weibull,
and naive baselines on one-step walk-forward gap MAE:

| Model | gap1 MAE |
|---|---|
| Naive last-gap | 0.978h |
| Naive mean-3-gaps | 0.909h |
| Discrete hazard | 0.799h |
| Plain Weibull | 0.787h |
| Day-part split Weibull | 0.711h |

This still supports the overnight/daytime regime split in `design.md`
at the distribution level. The production shapes are closer to the
raw-fit overnight value (5.66) than they were on the prior export.

**Episode history remains essential:** Raw bottle-only events (330)
collapse to 294 episode events, absorbing 36 cluster feeds. The direct
day-part Weibull fits sharpen materially after collapsing:
overnight `5.66 -> 6.24`, daytime `2.56 -> 3.06`. That remains the
cleanest evidence that raw feeds were contaminating the gap
distribution with cluster-internal noise.

**Internal fit and canonical replay have re-converged on overnight:**
The episode-level MLE fit prefers shapes (`6.24`, `3.06`), while
canonical replay selects (`5.5`, `1.375`). The overnight gap narrowed
sharply from 3.27 shape units on the prior export to 0.74 units here.
The MLE itself drifted slightly upward (6.02 -> 6.24). Almost all of
the re-convergence comes from canonical replay moving back toward the
MLE — overnight canonical jumped from 2.75 to 5.5, a 2.75-unit swing.
The daytime gap stayed roughly the same (MLE 3.06 vs canonical 1.375,
gap 1.68 vs prior 1.41).

The reversal matches the narrative in the latest agent insights: the
recent window shows overnight feeding consolidating (longer
evening-to-first-night gap at 4.3-4.8h across three consecutive
nights, stable deep-night cadence, and cluster feeds becoming rare).
That increase in regularity is exactly what sharper overnight shapes
reward under the production forecaster.

**Half-life trade-off stays real:** In the episode-level walk-forward
diagnostic, the current `168h` is best on both gap1 MAE (`0.651h`) and
feed-count MAE (`0.84`). All half-lives score within 0.04h on gap1,
but `168h` is materially better on feed-count vs `48h` (`0.84` vs
`1.20`).

**Volume overlay remains rejected, and the LR signal has weakened:**
On episode-level data, the scalar AFT volume overlay's LR statistic
dropped from 14.643 on 20260416 to 3.001 on 20260420, no longer
significant at p<0.05. Every positive beta still worsens walk-forward
performance relative to the no-volume baseline, so the disposition is
unchanged. This is a notable swing on a question the cross-cutting
volume-gap article tracks; the raw-event LR statistic also dropped
(2.18 -> 0.73). The overlay rejection is robust either way, but if the
effect keeps weakening on future exports, the cross-cutting conclusion
about a modest real signal may need revisiting.

**Breastfeed merge still does nothing structural:** Bottle-only and
breastfeed-merged inputs produce identical episode boundaries on the
current export. Only a handful of episode volumes differ, and because
the current production model does not use a volume covariate, merge
policy has no effect on its forecasts.

**Holdout: large count overshoot on the most recent 24h.** The shipped
model predicts 10 feeds vs 8 actual in the 24h holdout ending
04-19T18:05 (count error 2), with 3.00h mean timing error on 8 matched
pairs. The first-gap prediction is good (0.32h error at 19:31 vs
19:12 actual), but errors compound: the model's chained deterministic
medians of ~3.1h overnight and ~1.9h daytime drift ahead of actual
feeds that ran longer, so by the end of the horizon the predicted
feeds lead actuals by 4+ hours. The canonical aggregate is still the
shipping gate, not this single day. The holdout day's actual 8 feeds
vs the model's 10 is the counterpart to the 57.6 headline on the
top-weight window; the sharper shapes compress predictions more
tightly than the baby's current rhythm supports for this exact 24h
window.

## Conclusions

**Disposition: Re-tuned.** `OVERNIGHT_SHAPE` changed from `2.75` to
`5.5`. `DAYTIME_SHAPE` changed from `1.625` to `1.375`.

The 20260420 export (32 new rows vs the 20260416 export) reversed
the canonical replay landscape. With the prior constants (2.75/1.625),
the new export scored 66.99 headline (-1.52 vs 68.52 on 20260416).
With the updated constants (5.5/1.375), it scores 69.47 (+2.47). Both
components improved: count +0.82, timing +2.98. This is the first tune
in the recent series where both count and timing move in the same
direction without a trade.

The chosen point is interior on a tight plateau: the top 11 candidates
across OS=5.0-7.0 and DT=1.25-1.5 all score within 0.4 headline. A
finer probe (DT=1.3125) scored slightly higher (69.64) than the
adopted (5.5, 1.375) value (69.47), but the difference is inside the
plateau noise and 1.375 stays on the quarter-step grid already used
for other DT values (1.625, 1.875). Neighbors at OS=5.0 and OS=6.0
(DT=1.375) score 69.13 and 69.40 respectively; DT=1.25 scores 69.40
at OS=5.5 and DT=1.5 scores 68.81.

The overnight shape (5.5) re-converges with the episode-level MLE
(6.24) after one export of sharp divergence. The MLE has drifted only
slightly (6.02 -> 6.24), but canonical replay swung back 2.75 units
from 2.75 toward the MLE range. The 20260416 tune interpreted the
recent 96h as markedly irregular; the 20260420 data is consistent with
that irregularity being a single-window artifact rather than a
sustained shift. The daytime shape (1.375) is a modest further
softening from 1.625; the daytime MLE/canonical gap stays in the same
range it has occupied across the tracked history.

The overnight oscillation (4.75 -> 7.5 -> 4.5 -> 6.0 -> 2.75 -> 5.5)
has widened in absolute range (4.75 shape units) but the last two
swings are nearly symmetric: 2.75 down then 5.5 up. That matches the
picture of short-window noise inside a longer-run range centered on
the MLE (~6) rather than a genuine trend. It does not, however,
settle the case for a shape-adaptive or longer-lookback formulation.
If the next export requires another >=1.5-unit swing, the fixed-shape
architecture is the live candidate for replacement.

## Open questions

### Model-local

- **Overnight shape oscillation has widened in range but the last two
  swings are symmetric.** The sequence
  (4.75 -> 7.5 -> 4.5 -> 6.0 -> 2.75 -> 5.5) now spans 4.75 shape
  units. However, the last two swings are nearly equal-and-opposite
  around the ~6 MLE: -3.25 then +2.75. That is more consistent with
  short-window noise than with a monotonic trend. If the next export
  forces another >=1.5-unit swing, the fixed-shape architecture is the
  likely root cause. Candidate interventions: adaptive shape
  estimation within the lookback window, a longer lookback for shape
  (to absorb week-to-week noise), or a shape floor/ceiling to bound
  the oscillation. Each changes the model structure, not just a
  constant.
- **Holdout shows count overshoot under sharper shapes.** The shipped
  model predicts 10 feeds vs 8 actual for the 24h ending 04-19T18:05
  (count error 2), with 3.00h mean timing error on 8 matched pairs.
  The first-gap prediction was good (0.32h error), but chained
  deterministic medians of ~3.1h overnight and ~1.9h daytime run
  predictions ahead of actuals, and errors compound across the horizon.
  One day should not independently drive tuning, but the pattern now
  looks more like chain brittleness under sharp shapes than a
  first-gap conditional-survival problem.
- **Can volume help under a different formulation?** The scalar AFT
  overlay's LR dropped from 14.6 (significant) on 20260416 to 3.0 (not
  significant) on 20260420, and every positive beta still worsens
  walk-forward. A residual or regime-specific volume term may still be
  worth testing, but the weakened LR reduces the urgency. Treat as a
  new model idea, not a tweak to the rejected overlay.

### Cross-cutting

- **MLE/canonical overnight divergence narrowed sharply after one
  export of blowout.** 20260413: agreement (MLE 5.96, canonical 6.0,
  gap 0.04). 20260416: 3.27-unit divergence (MLE 6.02 vs canonical
  2.75). 20260420: gap back down to 0.74 (MLE 6.24 vs canonical 5.5).
  The MLE itself moved <0.3 units across all three exports; almost all
  of the variation is in what the production forecaster's 96h window
  rewards. The daytime gap stayed roughly constant (1.41 -> 1.68).
  This strengthens the reading that the production forecaster's
  chained-median mechanics interact with recent gap variability, and
  that canonical replay's overnight shape is not a direct measurement
  of overnight regularity. The stacked-generalization question in
  `feedcast/research/README.md` remains the right frame for whether
  this divergence is a deficiency to accept or an opportunity to
  exploit.
- **Volume-gap LR test weakened on this export.** Raw-event LR dropped
  from 2.18 to 0.73 (not significant in either export); episode-level
  LR dropped from 14.64 (significant) to 3.00 (not significant). The
  cross-cutting `volume_gap_relationship/` article rates the effect as
  supported but modest. If the effect keeps weakening on future
  exports, that conclusion may need revisiting.
- **Timing as shared bottleneck:** Timing (53.7) still lags count
  (90.8). This pattern persists across all models, see
  `feedcast/research/README.md`. The current tune improved both
  components (count +0.8, timing +3.0); there was no tradeoff this
  cycle.
