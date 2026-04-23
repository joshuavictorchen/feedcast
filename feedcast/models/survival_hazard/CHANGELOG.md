# Changelog

Tracks behavior-level changes to the Survival Hazard model. Add newest entries first.

## Soften overnight shape as bedtime gap variability widens | 2026-04-23

### Problem

The 20260423 export (20 new rows vs the 20260420 export) regressed the
current constants (ON=5.5, DT=1.375): canonical headline dropped from
69.47 to 65.87 (-3.60). Count held (90.75 -> 91.09, +0.34) but timing
slipped sharply (53.72 -> 48.05, -5.67). The agent insights point to a
real pattern shift rather than noise: the bedtime-to-first-night gap
stretched from 4.3-4.8h across Apr 17-19 to 5.8h on Apr 21 and 6.6h on
Apr 22, and Apr 22-23 was a single-wake overnight covering 11.5h
(19:36 -> 02:09 -> 07:11). Two consecutive nights with a much longer
first stretch, plus one single-wake night, broadens the overnight gap
distribution's right tail.

### Research

Ran four sweep rounds on `exports/export_narababy_silas_20260423.csv`:

1. Broad 42-candidate grid (OVERNIGHT 3.0-8.0, DAYTIME 1.0-3.0):
   best at (4.0, 1.375) headline 66.80 (+0.93). Top 15 all sit at
   OS=3.0-8.0 with DT=1.0-1.5, spread 0.91 headline; the surface is
   markedly flat across OS.
2. Fine 45-candidate grid (OVERNIGHT 3.0-5.0 x 0.25, DAYTIME 1.0-1.5):
   best at (3.5, 1.25) headline 66.91 (+1.04). OS=4.0 interior at
   DT=1.375 (OS=3.5=65.99 dip, OS=4.25=66.74).
3. Quarter-step probe (OVERNIGHT 3.25-4.25, DAYTIME 1.25-1.5):
   confirms tight plateau from (3.5, 1.25) to (4.0, 1.375), spread
   0.29 headline across the top 5.
4. Sub-grid boundary probe (OVERNIGHT 1.25-2.0, DAYTIME 0.75-1.125):
   identifies corner winner (2.0, 1.0) at headline 68.12 (+2.25). This
   is the 216-candidate analysis sweep's overall top as well. DT=1.0
   is the exponential/memoryless boundary; DT<1 inverts the
   hazard-increasing assumption and is not biologically plausible.
   OS=2.0 is interior on the extended probe (OS=1.75 scores 67.20,
   OS=2.25 scores 67.35 per the broader grid).

Episode-level MLE: overnight 5.08, daytime 2.56. The overnight MLE
dropped -1.16 units from the prior export (6.24 -> 5.08), the first
substantive MLE shift in the tracked history (prior exports: 5.96 ->
6.02 -> 6.24). The raw/episode overnight delta also narrowed (+0.58
prior -> +0.33 here), consistent with cluster feeds becoming rare.
Both canonical and MLE moved softer in the same direction, so the
canonical-preferred softening is not divergence from the underlying
distribution; it is tracking it.

| Metric | Current (5.5, 1.375) | Interior (4.0, 1.375) | Canonical top (2.0, 1.0) |
|---|---|---|---|
| Headline | 65.87 | 66.80 | 68.12 |
| Count | 91.09 | 90.49 | 85.63 |
| Timing | 48.05 | 49.73 | 54.56 |
| Mean predicted episodes/24h | 9.0 | 9.0 | 10.0 |
| Mean actual episodes/24h | 7.6 | 7.6 | 7.6 |

Availability unchanged at 26/26.

Rejected (2.0, 1.0) despite +1.32 headline advantage over (4.0, 1.375):
the canonical top over-predicts 10 feeds consistently vs the recent
7-8/day actual. Dropping DT to 1.0 also abandons the day-part
hazard-increasing structure that this model is designed around.
Chose (4.0, 1.375) as the interior plateau pick with DT unchanged and
count precision preserved. This keeps the model responsive to the
softening overnight signal (OS moves 1.08 units above the new MLE,
vs 1.5 units below prior MLE) without chasing the DT=1.0 boundary.

Holdout (04/22 07:11 cutoff) predicted 10 vs actual 8 feeds with 2.01h
mean timing error. First-gap prediction was excellent (0.19h), but the
last two predicted feeds (pred=21:16 vs actual=02:09 and pred=00:27 vs
actual=07:11) err by 4.89h and 6.73h because the model expects two
overnight feeds but Apr 22-23 had a single-wake-up pattern. The
chained-median forecaster cannot represent "one wake-up or two"
probabilistically; that is a structural open question.

Secondary finding: the episode-level volume LR held at 2.484 (not
significant), continuing the weakening trend tracked by the
cross-cutting volume-gap article.

### Solution

Updated production shapes:

- `OVERNIGHT_SHAPE`: 5.5 to 4.0
- `DAYTIME_SHAPE`: unchanged at 1.375

Overnight softens toward but stays above the new MLE (5.08). The
-1.5-unit overnight swing continues the tracked oscillation but
aligns with a real MLE drop this export (-1.16 units), not only a
production-forecaster artifact. The oscillation sequence (4.75 -> 7.5
-> 4.5 -> 6.0 -> 2.75 -> 5.5 -> 4.0) now spans 4.75 shape units; the
fixed-shape architecture's stability remains an open question. If the
next export requires another >=1.5-unit swing, the fixed-shape
architecture is the live candidate for replacement.

## Sharpen overnight shape as feeding consolidates | 2026-04-20

### Problem

The 20260420 export (32 new rows vs the 20260416 export) reversed the
canonical replay landscape. With the prior constants (ON=2.75,
DT=1.625), the new export scored 66.99 headline (-1.52 vs the 68.52
recorded on 20260416). Count held at 89.93 but timing slipped to 50.74.
The current-run agent insights show a clear consolidation signal:
evening-to-first-night gaps stretched to 4.3-4.8h across three
consecutive nights (Apr 17-19), deep-night cadence held at 3.3-3.7h,
and cluster feeds became rare (one in four days).

### Research

Ran three sweep rounds on `exports/export_narababy_silas_20260420.csv`:

1. Broad 72-candidate grid (OVERNIGHT 2.0-7.0, DAYTIME 1.0-3.5):
   best at (6.0, 1.25) headline 69.30 (+2.31). Top 11 all sit at
   OS=5.0-7.0 with DT=1.25-1.5, spread 0.5 headline.
2. Fine 35-candidate grid (OVERNIGHT 5.0-8.0 x 0.5, DAYTIME 1.125-1.625):
   best at (5.5, 1.375) headline 69.47 (+2.47). OS=5.5 interior
   (OS=5.0=69.13, OS=6.0=69.40); DT=1.375 interior (DT=1.25=69.40,
   DT=1.5=68.81).
3. Quarter-step probe (OVERNIGHT 4.0-6.5, DAYTIME 1.3125-1.4375):
   best at (6.0, 1.3125) headline 69.64. The (5.5, 1.375) point is
   0.17 below the DT=1.3125 optimum, inside plateau noise, and sits
   on the grid's quarter-step rhythm (other DT values 1.625, 1.875).

The 216-candidate analysis sweep (grid extended to include DT=1.375)
confirms (5.5, 1.375) as the best standard-grid candidate.

Episode-level MLE: overnight 6.24, daytime 3.06. Overnight MLE moved
only 0.22 units from the prior export (6.02 -> 6.24), but canonical
overnight swung 2.75 units (2.75 -> 5.5), re-converging to within 0.74
of the MLE after last export's 3.27-unit divergence.

| Metric | Previous (2.75, 1.625) | Updated (5.5, 1.375) | Delta |
|---|---|---|---|
| Headline | 66.99 | 69.47 | +2.47 |
| Count | 89.93 | 90.75 | +0.82 |
| Timing | 50.74 | 53.72 | +2.98 |

Availability unchanged at 25/25.

First tune in the recent series where both count and timing improve
without a trade. Per-window outcomes are mixed on the tail: the
top-weight window (04-19T18:05, weight 1.0) dropped from 66.4 to 57.6
headline (count 83.3 -> 92.4 but timing 52.9 -> 35.9). The aggregate
gain comes from mid-weight windows where sharper shapes line up with
the consolidating overnight rhythm.

Holdout (04/19 18:05 cutoff) predicted 10 vs actual 8 feeds with 3.00h
mean timing error. First-gap prediction was good (0.32h error), but
chained deterministic medians of ~3.1h overnight and ~1.9h daytime run
predictions ahead of actuals. The canonical aggregate is the primary
shipping evidence, not this single day.

Secondary finding: the episode-level volume LR dropped from 14.64
(significant) to 3.00 (not significant) on this export. The volume
overlay remains rejected either way, but the weakened LR is a
notable swing on a question the cross-cutting volume-gap article
tracks.

### Solution

Updated production shapes:

- `OVERNIGHT_SHAPE`: 2.75 to 5.5
- `DAYTIME_SHAPE`: 1.625 to 1.375

Overnight swung back toward the MLE after last export's sharp
divergence, matching the consolidation signal in the agent insights.
Daytime is a mild further softening; the daytime MLE/canonical gap
stays in the same range it has occupied across the tracked history.

Extended the analysis script's `DAYTIME_SHAPE` grid to include 1.375
(quarter-step between 1.25 and 1.5) so the chosen value is reachable
from a single recorded sweep. The 198-candidate grid's previous
closest standard values (1.25 and 1.5) straddled the optimum.

The overnight oscillation (4.75 -> 7.5 -> 4.5 -> 6.0 -> 2.75 -> 5.5)
has widened in absolute range but the last two swings are nearly
symmetric around the ~6 MLE: -3.25 then +2.75. That is more
consistent with short-window noise than a sustained trend. The open
question about fixed-shape architecture stability remains live.

## Soften both shapes sharply for more variable feeding | 2026-04-16

### Problem

The 20260416 export (28 new rows vs the 20260413 export) shifted the
canonical replay landscape substantially. With the prior constants
(ON=6.0, DT=1.75), the new export scored 63.95 headline (-4.4 vs the
68.3 recorded on 20260413). Timing degraded most (50.1 to 44.7) while
count held (94.2 to 93.3). Per-window inspection showed the highest-
weight recent windows scored 45-57 headline with large timing errors,
and the shipped model routinely overpredicted (pred 9-10 vs actual 7-8).

### Research

Ran three sweep rounds on `exports/export_narababy_silas_20260416.csv`:

1. Coarse 56-candidate grid (OVERNIGHT 4.5-8.0, DAYTIME 1.0-3.0):
   best at (4.5, 1.25) headline 65.60 (+1.65). Every top-10 candidate
   had DT <= 1.5 and OS <= 6.5. Boundary winner on OS.
2. Fine 40-candidate grid (OVERNIGHT 3.0-5.25 x 0.25-0.5, DAYTIME
   1.0-1.5): best at (3.0, 1.5) headline 67.41 (+3.46). Still a
   boundary winner on OS.
3. Extension 24-candidate grid (OVERNIGHT 1.5-3.0, DAYTIME 1.25-1.75):
   best at (2.75, 1.625) headline 68.52 (+4.57). OS=2.75 is interior,
   with OS=2.5 scoring 67.76 and OS=3.0 scoring 67.79. DT=1.625 is
   interior: DT=1.5 scores 67.98 and DT=1.75 scores 67.86.

The 198-candidate analysis sweep (grid extended to include OS 2.0-2.75)
confirms (2.75, 1.625) as the unambiguous best. Top 5 all at OS=2.75
(spread 0.7 headline).

Episode-level MLE: overnight 6.02, daytime 3.03. The overnight shape
diverges from canonical by 3.3 units, the largest gap in recent
history. The MLE is stable vs prior export (was 5.96), so the shift is
entirely in what recent windows reward, not in the underlying full-
history distribution.

| Metric | Previous (6.0, 1.75) | Updated (2.75, 1.625) | Delta |
|---|---|---|---|
| Headline | 63.95 | 68.52 | +4.57 |
| Count | 93.27 | 91.33 | -1.94 |
| Timing | 44.66 | 51.73 | +7.07 |

Availability unchanged at 26/26.

The improvement concentrates on the most recent high-weight windows.
The two highest-weight windows (04-15T20:57 wt=1.0 and 04-15T17:42
wt=0.94) improved from 45.8 and 45.5 to 72.4 and 64.3 respectively.
Timing on the top-weight window went from 22.8 to 59.8.

Holdout (04/15 20:57 cutoff) predicted 10 vs actual 9 feeds with 2.86h
mean timing error. The first-gap prediction was 1.9h early (22:04 vs
23:59 actual), and that error propagated through the chain. The
holdout day appears to have been unusually irregular; the canonical
aggregate is the primary shipping evidence, not this single day.

### Solution

Updated production shapes:

- `OVERNIGHT_SHAPE`: 6.0 to 2.75
- `DAYTIME_SHAPE`: 1.75 to 1.625

Both shapes moved sharply toward the exponential (memoryless) boundary,
reflecting a baby whose feeding has become markedly less predictable
over the most recent 96-hour window. The day-part split is narrower
but still present (OS=2.75 vs DT=1.625, both > 1 so hazard still
increases with elapsed time).

Extended the analysis script's `OVERNIGHT_SHAPE` grid downward
(added 2.0, 2.25, 2.5, 2.75) so the chosen value is reachable from a
single recorded sweep. The 154-candidate grid's previous lower bound
(3.0) would have missed the true optimum.

The overnight shape oscillation (4.75 to 7.5 to 4.5 to 6.0 to 2.75)
has widened rather than stabilized. The 20260413 conjecture that 6.0
was "structurally anchored" by MLE convergence does not survive this
export: canonical and MLE have diverged again, with canonical now
preferring shapes 3 units softer than the descriptive fit.

## Re-tune both shapes for shifted day-part patterns | 2026-04-13

### Problem

The 20260413 export (18 new rows vs the 20260411(1) export) showed
headline regression from 66.9 to 64.2 with the prior constants
(ON=4.5, DT=3.0). Timing degraded most (48.7 to 44.6). The baby's
overnight pattern regularized again while daytime feeding became more
variable, making both shapes suboptimal.

### Research

Ran three sweep rounds on `exports/export_narababy_silas_20260413.csv`:

1. Coarse 36-candidate grid (OVERNIGHT 3.0-8.0, DAYTIME 2.0-3.5):
   best at (5.5, 2.0) with headline 68.31 (+4.1). DAYTIME=2.0
   dominates all top candidates.
2. Fine 40-candidate grid (OVERNIGHT 4.5-6.5 x 0.25, DAYTIME 1.5-2.5):
   best at (6.5, 1.5) with headline 68.43. Broad plateau from ON 5.5-7.5
   at DT 1.5-2.0 (spread 0.4).
3. Boundary extension (OVERNIGHT 6.0-8.0, DAYTIME 1.0-1.75):
   DT=1.0 scores up to 69.2 (ON=8.0) but trades 3 count points for
   timing. DT=1.0 is the structural boundary (exponential, no memory).

The 154-candidate analysis sweep confirms the updated constants as
near-best. The boundary candidate (ON=8.0, DT=1.0) gains +0.9 headline
but with count 91.1 vs 94.2.

Episode-level MLE: overnight 5.96, daytime 3.47. The overnight MLE
converges with the production choice (6.0) for the first time.

| Metric | Previous (4.5, 3.0) | Updated (6.0, 1.75) | Delta |
|---|---|---|---|
| Headline | 64.2 | 68.3 | +4.0 |
| Count | 93.3 | 94.2 | +0.9 |
| Timing | 44.6 | 50.1 | +5.5 |

Availability unchanged at 25/25.

Holdout improved: 9 predicted vs 9 actual (perfect count, was 8 vs 11),
0.54h mean timing error (unchanged from prior).

### Solution

Updated production shapes:

- `OVERNIGHT_SHAPE`: 4.5 to 6.0
- `DAYTIME_SHAPE`: 3.0 to 1.75

Overnight moved toward the center of the 5.5-7.5 plateau, converging
with the episode-level MLE (5.96). This convergence suggests the value
is structurally anchored rather than an artifact of replay weighting.

Daytime moved from 3.0 to 1.75, reflecting a return to more variable
daytime feeding. DT=1.75 sits at the center of the 1.5-2.0 plateau
with the widest overnight robustness (ON 5.5-8.0 all score 68.1+ at
DT=1.75).

## Soften overnight shape for less regular recent pattern | 2026-04-11

### Problem

The 20260411(1) export (8 new rows vs the earlier 20260411 export)
shifted the canonical replay landscape. On the prior export version,
the 154-candidate sweep found the surface flat around `OVERNIGHT_SHAPE=7.5`
(best improvement: +0.12). With the new data, `OVERNIGHT_SHAPE=4.0-5.0`
scores +1.2-1.6 better. Per-window analysis shows the improvement
concentrates in the 5 most recent, highest-weight windows (April 10-11),
where the baby's overnight feeding was less regular than the 7-day
lookback predicted.

### Research

Ran three sweep rounds on `exports/export_narababy_silas_20260411(1).csv`:

1. Coarse 20-candidate grid (OVERNIGHT 5.0-8.0, DAYTIME 2.0-3.5):
   best at (5.0, 3.0) — headline 66.815 (+1.19).
2. Fine 27-candidate grid (OVERNIGHT 4.0-6.0 × 0.25, DAYTIME 2.75-3.25):
   best at (4.0, 3.25) — headline 67.261 (+1.64).
3. Extension 15-candidate check (OVERNIGHT 3.0-4.0, DAYTIME 3.0-3.5):
   confirmed 4.0 is the interior optimum; scores drop below 3.5.

The optimum sits on a broad plateau from OVERNIGHT 4.0 to 5.0 (spread
0.45). Selected 4.5 (plateau center) to balance the trend signal against
oscillation risk — the shapes went 4.75 → 7.5 just yesterday.

Half-life sweep (48-240h) showed no improvement (+0.09 max), confirming
the regression is a shape issue, not a scale-estimation issue.

| Metric | Previous (`7.5`, `3.0`) | Updated (`4.5`, `3.0`) | Delta |
|---|---|---|---|
| Headline | 65.6 | 66.9 | +1.3 |
| Count | 93.6 | 93.4 | -0.3 |
| Timing | 47.1 | 48.7 | +1.6 |

Availability unchanged at 25/25.

The 154-candidate analysis sweep confirms the new baseline as near-best
(best improvement: +0.29 at DAYTIME=1.25/OVERNIGHT=3.5, which trades
count for timing). Episode-level MLE remains stable (6.04/3.63).

### Solution

Updated production shape:

- `OVERNIGHT_SHAPE`: `7.5 → 4.5`
- `DAYTIME_SHAPE`: unchanged at `3.0`

The baby's overnight regularity decreased in the latest data, pulling
the canonical optimum from the sharper shapes set yesterday back toward
the MLE range. The change reflects the emerging pattern rather than
chasing the exact replay peak.

## Re-tune shapes for regularizing feeding pattern | 2026-04-10

### Problem

The 20260410 export showed a significant regression on the production
constants (`OVERNIGHT_SHAPE=4.75`, `DAYTIME_SHAPE=1.75`): canonical
headline dropped from 72.7 to 65.7 across 26 windows. The model
overpredicted episode count (9 predicted vs 7 actual in the latest
retrospective) and timing degraded sharply (47.3 vs previous 56.6).
The baby's feeding patterns have shifted toward fewer, more regularly
spaced feeds — consistent with growth — and the soft shapes from the
prior export no longer match.

### Research

Ran three canonical sweep rounds on `exports/export_narababy_silas_20260410.csv`:

1. Initial 99-candidate grid (OVERNIGHT 3.5–7.0, DAYTIME 1.25–3.0):
   best at boundary corner (7.0, 3.0) — headline 73.1.
2. Extended 36-candidate grid (OVERNIGHT 6.5–9.0, DAYTIME 2.5–5.0):
   best at (7.5, 3.0) — headline 73.3. DAYTIME interior (2.5 and 3.5
   both worse). OVERNIGHT peaks at 7.5, drops at 8.5+ and below 6.5.
3. Fine-grained 15-candidate confirmation (OVERNIGHT 7.0–8.0 × 0.25,
   DAYTIME 2.75–3.25 × 0.25): flat plateau from 7.0 to 8.0 at
   DAYTIME=3.0 (spread 0.15 points). Selected 7.5 as plateau center.

The 154-candidate analysis sweep confirms baseline=best (no further
improvement found).

| Metric | Previous (`4.75`, `1.75`) | Updated (`7.5`, `3.0`) | Delta |
|---|---|---|---|
| Headline | 65.7 | 73.3 | +7.6 |
| Count | 92.3 | 97.5 | +5.2 |
| Timing | 47.3 | 55.8 | +8.5 |

Availability unchanged at 26/26.

The episode-level MLE on this export is overnight 6.0, daytime 3.54.
The canonical/MLE gap has narrowed dramatically from the prior export
(where canonical was 4.75/1.75 vs MLE 7.2/3.4) — both now agree the
baby's feeding rhythm is more regular than the prior soft shapes
reflected.

### Solution

Updated production shapes:

- `OVERNIGHT_SHAPE`: `4.75 → 7.5`
- `DAYTIME_SHAPE`: `1.75 → 3.0`

Both shapes moved sharply toward the episode-level MLE, reflecting a
baby whose feeding patterns have regularized with growth. The day-part
split remains intact — overnight is still more regular than daytime.

## Re-tune shape parameters with wider canonical sweep | 2026-03-31

### Problem

The initial canonical tuning grid was too narrow for the current
export. A wider replay run put the best candidate at the lowest-tested
corner of the original grid (`OVERNIGHT_SHAPE=4.0`, `DAYTIME_SHAPE=2.0`),
which meant the evidence did not support stopping there. The production
constants (`6.54`, `3.04`) were materially behind the canonical replay
objective on the current dataset.

### Research

Re-ran `research.py` on `exports/export_narababy_silas_20260327.csv`
with `parallel=True` enabled for canonical score/tune calls. Expanded
the canonical sweep to a mixed-resolution 154-candidate grid:

- `OVERNIGHT_SHAPE`: `3.0, 3.5, 4.0, 4.25, 4.5, 4.75, 5.0, 5.25, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0`
- `DAYTIME_SHAPE`: `1.0, 1.25, 1.5, 1.625, 1.75, 1.875, 2.0, 2.5, 3.0, 3.5, 4.0`

Best canonical result:

- Baseline (`6.54`, `3.04`): headline `65.672`, count `92.810`, timing `47.417`
- Winner (`4.75`, `1.75`): headline `72.653`, count `94.347`, timing `56.572`
- Delta: `+6.981` headline, `+1.537` count, `+9.155` timing
- Availability: unchanged at `24/24`

The episode-level MLE fit remains much higher (`7.2296`, `3.4225` on
the current export), so the direct gap-distribution fit and the
canonical 24h forecast objective still diverge for this model.

### Solution

Updated production shapes:

- `OVERNIGHT_SHAPE`: `6.54 → 4.75`
- `DAYTIME_SHAPE`: `3.04 → 1.75`

The day-part split stays intact — overnight remains more regular than
daytime — but both regimes are softened because canonical replay favors
better 24-hour trajectory matching over the sharper episode-level MLE
fit.

## Add canonical multi-window evaluation and tuning | 2026-03-28

### Problem

Research script selected parameters by minimizing internal `gap1_mae`
(walk-forward gap error), a different metric than the canonical
`score_forecast()` used by replay and the tracker. Shape parameters
optimized for single-gap accuracy may not optimize full 24h trajectory
quality (episode count, timing, horizon weighting).

### Solution

Added two canonical sections to research.py:

1. **Canonical evaluation** — calls `score_model("survival_hazard")` with
   production constants. Reports aggregate headline/count/timing scores
   across multi-window evaluation with per-window breakdown.

2. **Canonical parameter tuning** — calls `tune_model()` to jointly sweep
   `OVERNIGHT_SHAPE` (4.0–8.0, 8 values) and `DAYTIME_SHAPE` (2.0–4.0,
   5 values) = 40 candidates via multi-window canonical scoring. Scale is
   runtime-estimated and not overridable. Candidates ranked by availability
   tier first, then headline score.

Existing internal diagnostics (walk-forward gap1/gap3/fcount MAE, Weibull
fits, discrete hazard comparison, day-part analysis, volume covariate
tests) are preserved as diagnostic tools.

No model behavior change — only the research script is modified.

## Episode-level history and re-tuned parameters | 2026-03-27

### Problem

Cluster-internal gaps (50–70 min top-ups) contaminated the Weibull gap
distribution. The raw dataset included 17 cluster-internal feeds that
biased shape estimates downward and scale estimates toward shorter gaps.
The overnight shape was particularly affected: 3.92 on raw data vs 6.54
on episode-level data. The half-life of 72h was too short for the now-
cleaner episode-level gaps.

### Research

Updated `research.py` to add episode-level analysis (Section 9):
- Fixed the production/research input mismatch (was breastfeed-merged,
  now bottle-only matching production).
- 97 raw events collapse to 80 episode events.
- Episode-level Weibull fits show higher shapes because cluster-
  internal short gaps no longer depress regularity. Research-best
  under 168h weighting: overnight 6.74, daytime 3.20.
- Walk-forward gap1_MAE by half-life: 48h=0.686, 72h=0.663,
  120h=0.644, **168h=0.636** (best). Same Latent Hunger pattern:
  broader averaging works with clean data.
- Volume covariate: LR test significant on episode data (LR=6.65,
  beta=0.091), but the tested scalar AFT overlay degrades predictions
  at every positive beta in day-part walk-forward. Not shipped.

### Solution

Switched to episode-level history via `episodes_as_events()` at
function entry. All model computation (scale estimation, conditional
survival, simulation volume) operates on episode-level data.

Re-tuned parameters:
- `OVERNIGHT_SHAPE`: 7.31 → 6.54 (episode-level fit from initial
  research run under 72h weighting; research-best under 168h is
  6.74, but 6.54 scores better in replay: 81.458 vs 80.584)
- `DAYTIME_SHAPE`: 2.33 → 3.04 (same provenance; research-best
  under 168h is 3.20)
- `RECENCY_HALF_LIFE_HOURS`: 72 → 168 (walk-forward best)

Diagnostics key renamed: `total_fit_gaps` → `total_fit_episode_gaps`.

Replay gate (20260325 export, 03/24→03/25 window):

| Metric | Baseline (raw) | Episode-level | Delta |
|--------|----------------|---------------|-------|
| Headline | 80.029 | 81.458 | +1.429 |
| Count F1 | 95.41 | 100.0 | +4.59 |
| Timing | 67.128 | 66.354 | -0.774 |
| Episodes | 10/9/9 | 9/9/9 | perfect |
