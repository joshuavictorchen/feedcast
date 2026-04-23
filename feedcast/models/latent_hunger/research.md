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
| Run date | 2026-04-20 |
| Export | `exports/export_narababy_silas_20260420.csv` |
| Dataset | `sha256:32f132d7269668c4a6a074d8defcd5f0be8f886f90be367325831c743867131a` |
| Command | `.venv/bin/python -m feedcast.models.latent_hunger.analysis` |
| Canonical headline | 63.5 |
| Availability | 25/25 windows (100%) |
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
a coarse sweep (0.03–3.0) to characterize the landscape, then refined
(1.05–1.35) to locate the new interior peak, and a half-life
cross-check at the peak.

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
attributed breastfeed volume. Currently negligible (3/121 events).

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

On the 20260420 export, the canonical landscape restructured again. The
prior interior peak at sr=1.20 flattened, and the entire sr≥0.15 range
collapsed into a shallow band at 62.1–62.9. A new active plateau emerged
at sr=0.04–0.12:

| sr | headline | count | timing |
|---|---|---|---|
| 0.03 | 64.34 | 84.81 | 49.39 |
| **0.04** | **63.60** | **89.80** | **45.68** |
| **0.05** | **63.56** | **89.80** | **45.62** |
| **0.08** | **63.46** | **89.80** | **45.49** |
| **0.10** | **63.38** | **89.80** | **45.37** |
| **0.12** | **63.28** | **89.80** | **45.22** |
| 0.13 | 63.02 | 89.98 | 44.79 |
| 0.18 | 62.81 | 89.98 | 44.48 |
| 0.55 | 62.42 | 89.83 | 43.79 |
| 0.85 | 62.35 | 91.23 | 42.97 |
| 1.00 | 62.31 | 91.13 | 42.93 |
| 1.20 (prior production) | 62.16 | 90.76 | 42.92 |
| 2.00 | 62.10 | 91.13 | 42.63 |
| 3.00 | 62.09 | 91.13 | 42.62 |

All 25 windows scored at 100% availability. The sr=0.04–0.12 band has
identical count (89.80) across its span; headline and timing decrease
monotonically as sr rises, for a plateau span of 0.32 headline points.
This is the tail of the "low-sr good-timing" regime before count
collapses at sr≤0.03.

The sr=0.03 spike (64.34 headline, 84.81 count) is the recurring
count-collapse pattern — the geometric mean rewards a strong timing score
paired with a weak count score. This pattern has appeared on every
export to date and is consistently avoided as a production choice.

The prior interior peak at sr=1.20 has flattened into a shallow tail
(62.10–62.35 across sr=0.85–3.00), and the constant-gap limit at sr=3.0
(62.09) is back to being near the bottom of the surface rather than
competitive. The landscape has flipped shape again from the 20260416
export.

A half-life cross-check at sr=0.08 (72/120/168/240h) showed 168h remains
close to optimal within a 0.22-point spread (63.52/63.30/63.46/63.48). No
change to `RECENCY_HALF_LIFE_HOURS`.

Per-window timing scores range from 26.9 to 55.2 across the 25 windows
at the new constants. The weakest windows (26.9, 29.8, 31.6, 37.5)
cluster around the late-evening-to-early-overnight transition where the
new consolidating bedtime window sits, consistent with the cross-cutting
timing bottleneck.

### Diagnostic findings

**Multiplicative vs. additive:** Multiplicative satiety (gap1_MAE=0.782h,
pred_std=0.414h at raw level) still outperforms additive (gap1_MAE=0.786h,
pred_std near 0) on prediction diversity — additive collapses to
near-constant gaps. The design rationale in `design.md` still holds.

**Circadian modulation:** Best circadian amplitude is 0.200 with
gap1_MAE=0.686h, an improvement over no-circadian 0.782h.
Joint refinement with circadian achieves 0.676h. Production holds
`CIRCADIAN_AMPLITUDE=0.0` because the gain historically does not survive
episode-level data (where volume already encodes time-of-day effects).

**Episode-level impact:** Episode collapsing improves all metrics
(gap1_MAE 0.782h→0.688h, fcount_MAE 0.91→0.87). Volume-gap correlation
is similar at episode level (raw 0.255 vs. episode 0.250). This remains
the strongest single design decision.

**Internal vs. canonical metric disagreement:** The episode-level grid
search finds best sr=0.516, while canonical scoring on this export
favors much lower rates (plateau at sr=0.04–0.12). The gap is again
substantial but in the opposite direction from the 20260416 export,
where internal preferred sr=0.334 and canonical preferred sr=1.20. This
flip confirms the divergence is not a stable architectural property with
a consistent sign — it tracks the canonical surface's shape, which is
unstable across exports.

**Naive baselines:** All model variants beat last-gap (0.978h) and
mean-3-gaps (0.909h). The multiplicative constant model (0.782h) is a
20% improvement over last-gap; joint-refined multiplicative + circadian
(0.676h) is a 31% improvement.

## Conclusions

**Disposition: Change.** `SATIETY_RATE` lowered from 1.20 to 0.08.

On the 20260420 export the canonical landscape restructured in the
opposite direction from the 20260416 shift. The prior interior peak at
sr=1.20 flattened, and the entire sr≥0.15 range collapsed into a
shallow band at 62.1–62.9. A new active plateau emerged at sr=0.04–0.12
(headline 63.28–63.60), with identical count (89.80) across the span
and timing rising monotonically as sr drops. Production sr=1.20 dropped
from headline 64.08 on the 20260416 export to 62.16 on this export —
a 1.92-point fall.

The shift coincides with a continued consolidation of the baby's
feeding pattern. Per the agent insights, the last four days show
per-episode volumes tightening into a 3.72–4.25 oz band (std ≈ 0.77 oz
at the episode level), multi-feed clusters becoming rare (one across
four days), and the first clear sign of a bedtime window consolidating
at 4.3–4.8 hours from evening to first overnight feed (vs. 3.0–3.8h
previously). The deep-night rhythm remains unchanged at 3.3–3.7h. Under
these tighter dynamics, volumes no longer carry much differentiating
signal within typical feeds, and the high-sr saturation regime loses
its timing advantage because typical-volume feeds collapse to nearly
identical predicted gaps regardless of small volume variation.

At sr=0.08, satiety effects are small in absolute terms (0.077 for 1oz,
0.274 for 4oz, 3.6x ratio) but retain the multiplicative design's
response to small feeds — a 1oz snack bottle still produces a materially
shorter predicted gap than a 4oz feed. The design hypothesis
(multiplicative satiety beats additive) still holds on prediction
diversity (multiplicative pred_std 0.414h vs additive near 0). The
shift is better framed as a regime change in how the model uses volume:
from near-saturating resets at sr=1.20 to lightly-attenuating resets at
sr=0.08, keeping the volume-sensitivity mechanism alive at a lower
absolute magnitude that better fits a uniform-volume data window.

sr=0.08 sits interior to the sr=0.04–0.12 plateau, safely away from
both boundaries: the sr≤0.03 count-collapse pathology (count drops from
89.8 to 84.8) and the sr≥0.13 monotonic-timing-decline region. Half-life
168h remains optimal.

This is the sixth satiety-rate optimum shift in three weeks
(0.05→0.55→0.18→0.55→1.20→0.08). The canonical surface continues to
restructure between exports, swinging across nearly an order of
magnitude of sr. The case for making `SATIETY_RATE` self-adapting from
recent volume–gap pairs (mirroring the runtime growth-rate estimator)
has strengthened and is now the leading open question for this model.

## Open questions

### Model-local

- **Canonical surface instability — case strengthening for runtime
  adaptation:** The canonical optimum has now shifted six times in
  three weeks: sr=0.05 (20260327), sr=0.55 (20260410),
  sr=0.18 (20260410(2)), sr=0.55 monotonic-climbing (20260411),
  sr=1.20 interior-peak (20260416), sr=0.08 new low-sr plateau
  (20260420). The latest shift swings the optimum by an order of
  magnitude in the opposite direction from the prior tuning, with the
  landscape shape also flipping (interior peak → flat high-sr band
  with a new low-sr plateau). A fixed constant tuned per-export is
  tracking a moving target. The leading candidate for a model-level
  response is making `SATIETY_RATE` self-adapting from recent
  volume–gap pairs (mirroring the runtime growth-rate estimator). This
  would let the mechanism's saturation regime follow the volume
  distribution automatically rather than being pinned to whichever
  regime canonical replay happens to favor on a given export.
- **Low-sr count-timing tradeoff persists:** sr=0.03 scores 64.34
  headline on this export (above the new active plateau) but count
  drops to 84.81 (from 89.80 across the plateau). This pattern has
  appeared on every export tested and is not a property of any
  particular export. Whether the high headline at sr=0.03 is real
  signal or a scoring artifact (geometric mean rewarding an imbalanced
  count/timing tradeoff) remains unresolved. The shipped constant
  continues to avoid this regime.
- **Landscape flipped direction between exports:** On 20260416 the
  canonical peak sat at sr=1.20 and the low-sr regime (sr=0.03) was the
  count-collapse outlier. On 20260420 the active plateau dropped to
  sr=0.04–0.12, and the sr≥0.15 region flattened into a shallow band.
  The constant-gap limit at sr=3.0 went from 0.40 points below the
  interior peak to 1.5 points below the new active plateau. Whether the
  active plateau now staying in the low-sr regime is persistent or
  transient is an open question for the next retune.
- **Internal-canonical divergence flipped direction:** Internal episode
  gap1_MAE prefers sr=0.516 on this export, canonical prefers
  sr=0.04–0.12 — a divergence where internal now favors a *higher* sr
  than canonical, the reverse of the 20260416 export (internal 0.334
  vs canonical 1.20). The sign flip is further evidence that the
  divergence tracks the canonical surface's shape rather than being a
  stable architectural property of the model.

### Cross-cutting

- **Timing as shared bottleneck:** Timing (45.5 at new constants) remains
  substantially weaker than count (89.8). Timing improved 2.6 points
  from the prior production constants on this export. The pattern
  persists across all five models; see `feedcast/research/README.md`.
- **Internal vs. canonical metric divergence flipped sign:** See the
  model-local entry above. Divergence direction now tracks the canonical
  surface's shape rather than the model's architecture, which is
  informative for the stacked-generalization analysis in
  `feedcast/research/README.md`.
- **Canonical landscape restructuring as a pattern-shift signal:** The
  landscape shape has now flipped twice across three consecutive exports
  (monotonic climb → interior peak → collapsed band with new low-sr
  plateau), tracking continued consolidation in the baby's pattern
  (volume distribution narrowing further, episode count stable, new
  bedtime window emerging). If the same shape-shifts appear in other
  models' canonical surfaces on this export, promoting "landscape shape
  as trend indicator" into a shared research article becomes more
  pressing.
