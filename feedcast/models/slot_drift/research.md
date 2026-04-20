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
| Run date | 2026-04-20 |
| Export | `exports/export_narababy_silas_20260420.csv` |
| Dataset | `sha256:32f132d7269668c4a6a074d8defcd5f0be8f886f90be367325831c743867131a` |
| Command | `.venv/bin/python -m feedcast.models.slot_drift.analysis` |
| Canonical headline | 74.3 |
| Availability | 25/25 windows (100%) |
| Full output | [`artifacts/research_results.txt`](artifacts/research_results.txt) |

> **Staleness check:** if the current export differs from the one
> listed here, re-run the command above to refresh results.

## Methods

### Canonical evaluation and tuning

**Canonical evaluation** calls `score_model("slot_drift")` through the
shared replay infrastructure. This produces a multi-window aggregate
(lookback 96h, half-life 36h, episode-boundary cutoffs) that is
directly comparable across all models.

**Canonical tuning** last ran as a 560-candidate joint sweep via
`tune_model()` on the 20260420 export, plus replay-CLI boundary checks
at finer resolution on all three axes:

- `DRIFT_WEIGHT_HALF_LIFE_DAYS`: `0.5`, `1.0`, `1.5`, `2.0`, `2.5`,
  `3.0`, `5.0`, `7.0`, `10.0`, `14.0`
- `MATCH_COST_THRESHOLD_HOURS`: `1.25`, `1.5`, `1.75`, `2.0`, `2.25`,
  `2.5`, `3.0`
- `LOOKBACK_DAYS`: `5`, `7`, `9`, `10`, `11`, `12`, `14`, `21`

DRIFT=1.0 is a sharp interior peak (0.75→71.7, 1.0→74.3, 1.25→73.3,
2.0→71.4). LOOKBACK=11 is a sharp interior peak (10→66.7, 11→74.3,
12→73.3, 14→71.6). THRESHOLD=3.0 sits on a wide plateau from 2.75
through 8.0+ with total variance 0.4 points (2.75→74.5, 3.0→74.3,
3.5→74.6, 4.5+→74.7); THRESHOLD=3.0 is retained as the rank-1 sweep
value and a principled plateau anchor that matches pre-20260416
historical practice.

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
20260420 export the real-data optimum has swung back to a short half-
life (`DRIFT_WEIGHT_HALF_LIFE_DAYS=1.0`) because directional drift has
re-emerged: all eight slot positions have shifted 0.2-0.5h later per
day over the preceding four days. Short half-life captures the linear
trend; long half-life averages it away. The **pipeline is sound**: it
correctly optimizes for whichever data it sees, and oscillates the
drift constant between short-recency and near-uniform weighting as the
underlying schedule alternates between drifting and stable regimes.
See the
[cross-model synthesis](../../research/simulation_study/research.md)
for the full classification across all four models.

## Results

### Canonical findings

Aggregate scores (weighted by recency, 36h half-life):

| Metric | Score |
|---|---|
| Headline | 74.3 |
| Count | 95.9 |
| Timing | 57.9 |

All 25 windows scored (100% availability).

The current production constants (`DRIFT_WEIGHT_HALF_LIFE_DAYS=1.0`,
`LOOKBACK_DAYS=11`, `MATCH_COST_THRESHOLD_HOURS=3.0`) are rank 1 in
the 560-candidate sweep. DRIFT=1.0 is a sharp interior peak
(0.75→71.7, 1.0→74.3, 1.25→73.3, 2.0→71.4). LOOKBACK=11 is a sharp
interior peak (10→66.7, 11→74.3, 12→73.3, 14→71.6); LOOKBACK=21
(73.8) is a secondary peak that sits above the 12-14 shoulder because
slot_count determination uses unweighted median, and extra history
stabilizes the median at 8 without meaningfully affecting the now
near-zero-weight drift estimation for older days. THRESHOLD=3.0 sits
on a wide plateau from 2.75 through 8.0+ (2.75→74.5, 3.0→74.3,
3.5→74.6, 4.5+→74.7, variance 0.4 points).

Per-window timing scores range from 43.8 to 70.7. The most recent
windows (April 19) score 55-70 timing; April 18 scores 45-66; April 17
scores 44-59. The largest improvements over the prior constants
concentrate on Apr 18 afternoon cutoffs (timing lifted from 43-49 to
54-66 range) and Apr 19 mornings (47-50 → 61-70), where directional
drift capture corrects the template for the late-shifting pattern.

### Diagnostic findings

**Directional schedule shift:** Over the preceding four days, episode-
level template seed days moved from [Apr 8, Apr 15] (on the 20260416
export) to [Apr 15, 16, 18] (on this export). Slot positions are
0.7-1.9h later across the board, implying an average ~0.2-0.5h per
slot per day later-shift. This is the signal the shorter drift half-
life now captures.

**Episode template stability:** 8 slots from a median of 8 episodes
per day (11 days), using the episode-level template. 3 of 11 days
match the median episode count of 8 (Apr 15, Apr 16, Apr 18),
providing a slightly more robust seed than the prior export's 2-day
seed (Apr 8, Apr 15). The 11-day episode counts are [9, 7, 7, 9, 9,
9, 8, 8, 7, 8, 9], with the most recent seven days [9, 9, 8, 8, 7, 8,
9] centered on 8.

**Alignment quality with 3.0h threshold:** Most days have 0-1
unmatched episodes at the episode level. Maximum assignment cost per
day ranges from 0.18h to 2.83h. The looser threshold admits four
days (Apr 11 at 2.50h, Apr 12 at 2.93h raw; Apr 9 at 2.83h and Apr 17
at 2.74h episode-level) that would have been rejected at the prior
2.25h limit; at DRIFT=1.0 these older days carry near-zero weight in
drift estimation, so admitting their matches primarily affects
equal-weighted template refinement without distorting drift.

**Raw vs. episode comparison:** Raw feeds produce a median of 9 per
day (mean 8.9); episodes produce a median of 8 (mean 8.2). Episode
collapsing removes 0-3 cluster-internal feeds per day, consistent
with prior exports.

## Conclusions

**Disposition: Change.** Constants updated to
`DRIFT_WEIGHT_HALF_LIFE_DAYS=1.0`, `LOOKBACK_DAYS=11`,
`MATCH_COST_THRESHOLD_HOURS=3.0`.

The DRIFT=10 (near-uniform weighting) regime degraded on this export
because directional drift has re-emerged. Episode template seed days
shifted from [Apr 8, Apr 15] to [Apr 15, 16, 18], slot positions moved
0.7-1.9h later over four days, and headline with the prior constants
fell from 76.2 to 66.0 (timing −13.7). This is the tell-tale signature
of near-uniform weighting trying to fit a trending signal.

Shorter half-life (1.0 day) gives yesterday 50% weight, two days ago
25%, three days ago 12.5%, so drift estimation tracks the current
trajectory instead of averaging across the pre-shift history. Looser
threshold (3.0h) admits the higher-cost matches that appear when the
template moves toward the late-shifted recent pattern; because DRIFT=1
gives older outliers near-zero weight, the admitted matches affect
template refinement but not drift estimation, and the sweep confirms
a wide plateau from 2.75h upward. LOOKBACK=11 is unchanged and
remains a sharp interior peak; the oldest days stabilize the median
episode count at 8 without dominating drift.

All three metrics improved: headline +8.3 (66.0→74.3), count +3.7
(92.2→95.9), timing +10.4 (47.5→57.9). The count-timing gap widened
to 38.0 points from 34.4, reversing the prior export's trend as
directional drift (previously masked by the tight-threshold /
plateau-drift combo) resurfaced as the dominant timing source.

## Open questions

### Model-local

- **Drift half-life trajectory:** The drift half-life has followed the
  trajectory 3.0→1.0→0.25→0.80→7.0→5.0→2.5→10.0→1.0, oscillating
  between short-recency (trending regimes) and near-uniform (stable
  regimes) as the baby's schedule alternates between drifting and
  settling. The prior export's open question (monitor for directional
  trend re-emergence) resolved on this export: directional drift
  reappeared, and the optimum swung back to DRIFT=1.0. Future exports
  should continue tracking this alternation. A sustained DRIFT<2
  regime across multiple exports would suggest a persistent drift phase
  worth studying separately.
- **Template seed at slot_count=8:** 3 of 11 days match the episode-
  level median of 8 (Apr 15, 16, 18), a modest improvement over the
  prior 2-day seed. If episode counts drift further up toward median 9,
  the seed may need a wider window or a tolerant rule.
- **LOOKBACK landscape volatility:** The optimum has moved 5→7→10→14→11
  across recent exports, and LOOKBACK=11 has now held across two
  exports while other constants shifted. At DRIFT=1.0 the drift-
  estimation dependence on LOOKBACK is weak (older days get near-zero
  weight); LOOKBACK=11 now primarily governs the unweighted slot-
  count median. Monitor whether this stability persists.
- **THRESHOLD plateau width as a drift-regime indicator:** On this
  export THRESHOLD plateaus from 2.75h to ∞ at DRIFT=1.0; on the prior
  export it peaked at 2.25h with a sharper interior at DRIFT=10. The
  wider plateau under short-recency drift is mechanistically consistent
  (old-day outliers carry near-zero weight) and may be a general
  signature of the regime, worth tracking as a diagnostic next time
  DRIFT extends.

### Cross-cutting

- **Timing as shared bottleneck:** Count (95.9) still substantially
  outperforms timing (57.9) and the gap has widened to 38.0 points
  (from 34.4 on the prior export) as directional drift reemerged and
  absorbed ~3 points of timing gain that count retained. This pattern
  persists across all five models — see `feedcast/research/README.md`.
  Slot Drift's swing between short-DRIFT and long-DRIFT regimes,
  tracked across exports, may serve as a diagnostic for the broader
  timing-variance research item: timing suffers more in trending
  regimes than stable ones, implying the timing-variance bottleneck is
  at least partially driven by the evaluation period's drift state
  rather than being a fixed property of the data.
