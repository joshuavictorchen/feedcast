# Slot Drift Research

> `design.md` documents why the model works the way it does.
> `methodology.md` is the report-facing description.
> This file is the evidence: current support and challenges for the
> model's design and constants.

## Overview

Slot Drift is a daily template model — it finds recurring feeding
episode slots and tracks their drift. The key research questions are:

1. How well does the model forecast under canonical multi-window
   evaluation?
2. Are the structural constants (`LOOKBACK_DAYS`,
   `MATCH_COST_THRESHOLD_HOURS`, `DRIFT_WEIGHT_HALF_LIFE_DAYS`)
   well-tuned?
3. Is the episode-level template stable enough to justify a fixed-slot
   approach?

## Last run

| Field | Value |
|---|---|
| Run date | 2026-04-23 |
| Export | `exports/export_narababy_silas_20260423.csv` |
| Dataset | `sha256:086c63c99ab5c4230dba94aa5ecf1d7b62d6d9f77d2a72d0e3920629def4096b` |
| Command | `.venv/bin/python -m feedcast.models.slot_drift.analysis` |
| Canonical headline | 73.8 |
| Availability | 26/26 windows (100%) |
| Full output | [`artifacts/research_results.txt`](artifacts/research_results.txt) |

> **Staleness check:** if the current export differs from the one
> listed here, re-run the command above to refresh results.

## Methods

### Canonical evaluation and tuning

**Canonical evaluation** calls `score_model("slot_drift")` through the
shared replay infrastructure. This produces a multi-window aggregate
(lookback 96h, half-life 36h, episode-boundary cutoffs) that is
directly comparable across all models.

**Canonical tuning** last ran as a 630-candidate joint sweep via
`tune_model()` on the 20260423 export, plus replay-CLI boundary checks
at finer resolution on all three axes:

- `DRIFT_WEIGHT_HALF_LIFE_DAYS`: `1.0`, `2.0`, `5.0`, `10.0`, `14.0`,
  `21.0`, `30.0`, `50.0`, `100.0`
- `MATCH_COST_THRESHOLD_HOURS`: `0.75`, `1.0`, `1.25`, `1.5`, `2.0`,
  `2.5`, `3.0`
- `LOOKBACK_DAYS`: `7`, `10`, `11`, `14`, `18`, `20`, `21`, `22`, `24`,
  `28`

LOOKBACK=21 is a sharp interior peak (20→70.8, 21→74.0, 22→68.1).
DRIFT forms a gentle monotonic rise toward an asymptote near 74.3
(14→73.0, 21→73.5, 30→73.8, 50→74.0, 100→74.2, 500→74.3); the elbow
is around DRIFT=30 where per-step gains drop below 0.15. DRIFT=30 is
selected as the smallest value on the plateau that preserves moderate
recency weighting (oldest day of 21 carries 61% of yesterday's weight),
matching the 20260416 precedent of preferring the smallest plateau
value over the asymptote. THRESHOLD=1.0 is a sharp interior peak
(0.9→72.8, 1.0→73.8, 1.1→73.7, 1.25→72.4, 1.5→67.4) with a 6.4-point
cliff at 1.5.

`MIN_COMPLETE_DAYS` is not swept because it is a minimum-data guard,
not a tuning knob.

### Model-specific diagnostics

**Daily feed and episode counts** show the raw and episode-collapsed
feed counts per day, providing context for template stability.

**Template construction** reports which days were used to build the
template and the resulting slot positions. The template is built from
days matching the canonical slot count (median daily episode count).

**Trial alignment** matches each day's episodes against the template
using Hungarian assignment with the production cost threshold. Reports
matched/unmatched counts and maximum assignment cost per day. This
validates whether the template is a reasonable fit for the observed
feeding pattern.

**Raw vs. episode comparison** reports both raw-feed and episode-level
statistics side by side, confirming the episode collapsing decision
documented in `design.md`.

### Simulation study

Synthetic validation uses two fixtures. Deterministic linear-drift
histories verify slot count recovery, template construction, and
next-day drift extrapolation. Canonical replay needs a different
fixture: materially non-zero per-slot drift plus bounded Gaussian
jitter so `LOOKBACK_DAYS`, `MATCH_COST_THRESHOLD_HOURS`, and
`DRIFT_WEIGHT_HALF_LIFE_DAYS` are meaningfully distinguishable (zero
jitter or small drift lets many parameter combinations tie).

Prior simulation runs found the synthetic DGP prefers long drift
half-life (e.g., 7.0 days) and short lookback (e.g., 7 days). On the
20260423 export the real-data optimum has swung back to near-uniform
weighting (`DRIFT_WEIGHT_HALF_LIFE_DAYS=30.0`) because the directional
later-shift trend observed on the prior export has faded: the last six
complete days (Apr 17-22) show episode times oscillating around
stable slot positions rather than drifting systematically, and the
last three (Apr 20-22) all hold 8 episodes with similar timing. Short
half-life captures linear trends; long half-life is correct when there
is no trend to capture. The **pipeline is sound**: it correctly
optimizes for whichever data it sees, and oscillates the drift
constant between short-recency and near-uniform weighting as the
underlying schedule alternates between drifting and stable regimes.
See the
[cross-model synthesis](../../research/simulation_study/research.md)
for the full classification across all four models.

## Results

### Canonical findings

Aggregate scores (weighted by recency, 36h half-life):

| Metric | Score |
|---|---|
| Headline | 73.8 |
| Count | 89.4 |
| Timing | 61.1 |

All 26 windows scored (100% availability).

The current production constants (`DRIFT_WEIGHT_HALF_LIFE_DAYS=30.0`,
`LOOKBACK_DAYS=21`, `MATCH_COST_THRESHOLD_HOURS=1.0`) are rank 3 in
the 630-candidate sweep, 0.4 headline below the rank-1 configuration
(`DRIFT=100.0`, same LOOKBACK and THRESHOLD) which scores 74.2.
DRIFT=30 is the smallest value on the plateau that preserves moderate
recency weighting. At LOOKBACK=21, DRIFT=30 gives the oldest day
61% of yesterday's weight, whereas DRIFT=100 gives 86%. LOOKBACK=21
is a sharp interior peak (20→70.8, 21→74.0, 22→68.1). THRESHOLD=1.0
is a sharp interior peak (0.9→72.8, 1.0→73.8, 1.1→73.7, 1.25→72.4)
with a 6.4-point cliff at 1.5.

Per-window timing scores range from 45.7 to 70.1. The most recent
windows (April 22 morning) score 62-67; April 21 windows score 42-65;
April 20 windows score 35-68. The largest weakness is concentrated on
the April 20 early-morning cutoffs where timing falls to 34-36; the
template's slot 8 position at 20:25 doesn't match the late-night
feeds on Apr 15/16/19 (23:48-23:59) that are intermittently present
in the actual data.

### Diagnostic findings

**Fading directional trend:** Episode times over the last six days
(Apr 17-22) show oscillation rather than systematic drift. Slot
positions over this window: slot 1 (last feed of previous day
through first feed of current day) hovers around 02:30-03:30; slots
2-7 vary within 20-40 minutes; slot 8 bifurcates between early
evening (19:13-19:51) and late evening (23:22-23:57), reflecting the
intermittent absence of the late-night feed on 7-episode days. This
is the fading of the directional later-shift trend that drove the
prior export's shift to DRIFT=1.0.

**Episode template stability:** 8 slots from a median of 8 episodes
per day (21 days), using the episode-level template. 8 of 21 days
match the median episode count of 8, providing a robust seed. The
21-day episode counts are [8, 9, 7, 7, 10, 7, 8, 9, 7, 7, 9, 9, 9,
8, 8, 7, 8, 9, 8, 8, 8]; the most recent seven days [7, 8, 9, 8, 8,
8, 8] cluster tightly on 8.

**Alignment quality with 1.0h threshold:** At the tight 1.0h
threshold, 2-7 episodes per day remain unmatched during template
trial alignment. This is expected at the episode-collapsed LOOKBACK=21
scope. The template is anchored to the 8 days with exactly 8
episodes, and 9-episode and 7-episode days have at least one
episode that cannot fit cleanly into an 8-slot template. The tight
threshold keeps template refinement clean by excluding these
outlier matches; at DRIFT=30 the unmatched-heavy older days
contribute little to drift estimation anyway.

**Raw vs. episode comparison:** Raw feeds produce a median of 9 per
day (mean 8.7); episodes produce a median of 8 (mean 8.1). Episode
collapsing removes 0-3 cluster-internal feeds per day, consistent
with prior exports.

## Conclusions

**Disposition: Change.** Constants updated to
`DRIFT_WEIGHT_HALF_LIFE_DAYS=30.0`, `LOOKBACK_DAYS=21`,
`MATCH_COST_THRESHOLD_HOURS=1.0`.

The DRIFT=1.0 (short-recency) regime degraded on this export because
the directional later-shift trend faded. Episode times over the last
six days (Apr 17-22) oscillate rather than drift; the last three days
hold steady at 8 episodes. Headline with the prior constants fell
from 74.3 to 66.3 (timing −8.0, count −6.9). This is the tell-tale
signature of short-recency weighting amplifying day-to-day jitter in
the absence of a real trend.

Near-uniform drift weighting (DRIFT=30 at LOOKBACK=21 gives oldest
day 61% of yesterday's weight) averages slot positions across the
stable regime instead of chasing jitter. Wider lookback (21 days)
stabilizes the slot_count median at 8 across sustained episode-count
variability (7-10 range over 21 days; 8-9 over the last seven).
Tight threshold (1.0h) rejects outlier matches that would pull the
refined template toward atypical days (e.g., Apr 17 with only 7
episodes); the 6.4-point cliff at THR=1.5 confirms this is a
first-order effect on current data.

All three metrics improved: headline +7.5 (66.3→73.8), count +0.4
(89.0→89.4), timing +11.2 (49.9→61.1). The count-timing gap narrowed
to 28.3 points from 38.0 as stable-regime tuning favored timing
accuracy over count fit compared to the prior short-recency regime.

## Open questions

### Model-local

- **Drift half-life trajectory:** The drift half-life has followed the
  trajectory 3.0→1.0→0.25→0.80→7.0→5.0→2.5→10.0→1.0→30.0, oscillating
  between short-recency (trending regimes) and near-uniform (stable
  regimes) as the baby's schedule alternates between drifting and
  settling. The prior export's open question (monitor whether
  directional drift persists) resolved on this export: the trend
  faded within three days, and the optimum swung back to near-uniform
  weighting at DRIFT=30. Future exports should continue tracking this
  alternation. The 20260416 and 20260423 stable-regime tunings
  (DRIFT=10 at LB=11 and DRIFT=30 at LB=21 respectively) both place
  the oldest day at ~50-61% weight, suggesting the stable regime
  prefers a consistent oldest-day-weight target rather than a fixed
  half-life.
- **LOOKBACK has doubled in the stable regime:** The optimum has
  moved 5→7→10→14→11→21 across recent exports, with LOOKBACK=21
  emerging as a sharp interior peak on this export. The jump from
  LB=11 to LB=21 reflects the 21-day window including an additional
  block of 8-episode days (Apr 2, Apr 7-8) that reinforce the
  slot_count=8 median. Monitor whether this continues to hold or
  reverts as newer data accumulates.
- **Template seed at slot_count=8:** 8 of 21 days match the median
  (up from 3 of 11 on the prior export), providing a much more
  robust seed. The wider lookback is a meaningful improvement in seed
  stability.
- **THRESHOLD cliff at 1.5:** THRESHOLD=1.0 is a sharp interior peak
  with a 6.4-point cliff down to 1.5 (73.8 → 67.4). This is a much
  sharper THRESHOLD gradient than on the prior export (wide plateau
  from 2.75 upward at DRIFT=1.0). The sharpness is mechanistically
  consistent: at DRIFT=30 older days still carry meaningful weight
  in template refinement, so admitting their higher-cost matches
  distorts the refined template; at DRIFT=1.0 older days have near-
  zero weight and the threshold choice is nearly free. Tracking this
  gradient sharpness across drift regimes may formalize the
  "THRESHOLD plateau width as drift-regime indicator" observation
  flagged on the prior export.

### Cross-cutting

- **Timing as shared bottleneck:** Count (89.4) still outperforms
  timing (61.1) but the gap has narrowed to 28.3 points (from 38.0
  on the prior export). The stable regime benefits timing directly
  (timing +11.2) while count tuning trades neutral (+0.4). This
  pattern (stable-regime tuning narrows the count-timing gap,
  drift-regime tuning widens it) strengthens the hypothesis flagged
  on the prior export: the timing-variance bottleneck is at least
  partially driven by the evaluation period's drift state rather than
  being a fixed property of the data. Slot Drift's swing between
  short-DRIFT and long-DRIFT regimes continues to serve as a
  diagnostic for the broader timing-variance research item.
