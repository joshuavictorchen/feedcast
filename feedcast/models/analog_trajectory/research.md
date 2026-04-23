# Analog Trajectory Research

> `design.md` documents why the model works the way it does.
> `methodology.md` is the report-facing description.
> This file is the evidence: current support and challenges for the
> model's design and constants.

## Overview

Analog Trajectory forecasts by retrieving historical states with similar
feeding patterns and blending what happened next. The key research
questions are:

1. Which configuration wins under the canonical replay objective?
2. Does canonical replay still prefer raw history, or should the model
   build states from episode-collapsed history?
3. Does canonical replay agree with the local retrieval/blending
   diagnostic (`full_traj_MAE`) on the important design choices?
4. Does gap alignment still beat time-offset alignment on the current
   export?

## Last run

| Field | Value |
|---|---|
| Run date | 2026-04-23 |
| Export | `exports/export_narababy_silas_20260423.csv` |
| Dataset | `sha256:086c63c99ab5c4230dba94aa5ecf1d7b62d6d9f77d2a72d0e3920629def4096b` |
| Command | `.venv/bin/python -m feedcast.models.analog_trajectory.analysis` |
| Canonical headline | 70.9 |
| Availability | 26/26 windows (100%) |
| Full output | [`artifacts/research_results.txt`](artifacts/research_results.txt) |

> **Staleness check:** if the current export differs from the one listed
> here, re-run the command above to refresh results.

## Methods

### Canonical evaluation and tuning

**Canonical evaluation** calls `score_model("analog_trajectory")`
through the shared replay infrastructure. This produces the same
multi-window aggregate used elsewhere in the project: 96-hour replay
lookback, 36-hour window half-life, and episode-boundary cutoffs.

**Canonical tuning** last ran as a full 4704-candidate sweep via
`tune_model()` with candidate-parallel replay. The sweep covers every
production-relevant constant:

- `HISTORY_MODE`: `raw`, `episode`
- `LOOKBACK_HOURS`: `6`, `9`, `12`, `18`, `24`, `48`, `72`
- `FEATURE_WEIGHTS`: `equal`, `gap_emphasis`, `hour_emphasis`,
  `vol_deemphasis`, `gap_hour`, `recent_only`, `means_only`
- `K_NEIGHBORS`: `3`, `5`, `7`
- `RECENCY_HALF_LIFE_HOURS`: `36`, `72`, `120`, `240`
- `TRAJECTORY_LENGTH_METHOD`: `median`, `mean`
- `ALIGNMENT`: `gap`, `time_offset`

Candidates are ranked by availability tier first, then headline score.
On the current export, every analog candidate scored all 26 windows, so
headline score decides the ranking.

### Objective comparison contract

Canonical and internal diagnostics answer different questions.
Canonical evaluation uses the shared replay stack: bottle-only scoring
events, episode-boundary cutoffs over the most recent 96 hours, and the
24-hour headline scorer. The local sweeps optimize fold-causal
retrieval/blending diagnostics such as `full_traj_MAE`, `gap1_MAE`, and
`traj3_MAE` on raw or episode history. Because the canonical surface is
shallow, use the internal/canonical comparison mainly for regime-level
agreement and disagreement, not for strong exact-best-candidate claims.

### Diagnostic sweeps

The last recorded analysis ran two local `full_traj_MAE` sweeps:

- one 2352-config sweep on raw bottle history
- one 2352-config sweep on episode-collapsed history

These are fold-causal retrieval/blending diagnostics. They explain what
kind of state representation and neighbor behavior is locally clean, but
they do not choose shipped constants.

### Raw vs. episode comparison

The research script also compares feature distributions across raw and
episode history at the canonical-best lookback (`18h` on this export).
This is the simplest way to see how episode collapse changes the state
space before any tuning metric is applied.

## Results

### Canonical findings

The full canonical sweep selects:

| Parameter | Value |
|---|---|
| `HISTORY_MODE` | `raw` |
| `LOOKBACK_HOURS` | `18` |
| `FEATURE_WEIGHTS` | `recent_only [2, 0.5, 2, 0.5, 1, 1]` |
| `K_NEIGHBORS` | `5` |
| `RECENCY_HALF_LIFE_HOURS` | `240` |
| `TRAJECTORY_LENGTH_METHOD` | `median` |
| `ALIGNMENT` | `time_offset` |

The current production configuration scores:

| Metric | Score |
|---|---|
| Headline | 70.9 |
| Count | 92.8 |
| Timing | 54.8 |

All 26 windows scored (100% availability).

This retune on the new export (`20260423`) recovers +6.4 headline
points over the prior constants (tuned on `20260420`), which had
degraded from `73.2` to `64.5` on the new data. Count dropped from
`94.8` to `92.9` and timing fell from `57.2` to `45.9` on the 26-window
canonical replay. Four constants changed: history mode (`episode` to
`raw`), lookback (`12h` to `18h`), weights (`means_only` to
`recent_only`), and recency (`120h` to `240h`). K, trajectory length,
and alignment all held.

The raw-vs-episode canonical margin reversed to raw by +3.3 headline
points (`70.9` vs `67.6`). The two best candidates disagree on lookback
(18h vs 72h), weights (recent_only vs means_only), K (5 vs 7), recency
(240h vs 120h), trajectory length (median vs mean), and alignment
(time_offset vs gap). They share no axis agreement this export.

time_offset alignment leads gap by 0.3 headline points on the top
candidate (70.9 vs 70.6 at rank 3). The axis remains effectively tied:
6 of the top 10 use time_offset and 4 use gap.

The top of the canonical surface is tight at the top: all top 4
candidates use raw history, `lb=18h`, `recent_only` weighting, `k=5`,
`hl=240h`, and split only on trajectory length method and alignment.
Ranks 5-8 use lb=48h-72h with vol_deemphasis or means_only weighting.
8 of the top 10 use raw history; 7 of 10 use k=5; 6 of 10 use hl=240h.
The regime-level signal is a shift back toward raw history, broader
recency, and instantaneous-value weighting.

`RECENCY_HALF_LIFE_HOURS=240` is the high boundary of the production
grid `[36, 72, 120, 240]`. A targeted same-axis check at `[240, 360,
480, 720]` confirms 240h is interior with a monotonic decline above it:

| hl | Headline |
|----|----------|
| 240 | 70.9 |
| 360 | 69.4 |
| 480 | 68.4 |
| 720 | 67.1 |

hl=120 from the full sweep scored 70.3 at top-10 rank 6, so 240h is
bracketed on both sides. The recency axis has now swung from 240h
(three consecutive exports) to 36h to 120h to 240h across four
exports, covering the full production grid. Broader recency fits the
current data regime because cluster feeding has returned on Apr 21
evening and older cluster-feed history is needed in the neighbor pool.

Timing recovered substantially (`45.9` to `54.8`, +8.9 points),
matching the driver of the degradation on the prior config. Count
stayed essentially flat (`92.9` to `92.8`, -0.1 points).

### Diagnostic findings

**Episode history is locally cleaner but canonically dispreferred
again:** The best diagnostic episode configuration beats the best
diagnostic raw configuration on every local metric:

| Metric | Raw best | Episode best |
|---|---|---|
| `full_traj_MAE` | 1.414h | 1.070h |
| `gap1_MAE` | 0.738h | 0.655h |
| `traj3_MAE` | 0.756h | 0.665h |

The internal/canonical divergence on history mode reopens this export:
episode wins the local diagnostic but raw wins canonical replay by
+3.3 headline points (`70.9` vs `67.6`). This reverses the single-export
agreement seen on `20260420`.

**Internal and canonical metrics diverge on every axis:** The best raw
diagnostic configuration is (`raw`, `18h`, `means_only`, `k=7`, `36h`,
`median`, `time_offset`), while the shipped canonical configuration is
(`raw`, `18h`, `recent_only`, `k=5`, `240h`, `median`, `time_offset`).
They agree on history mode (raw), lookback (18h), trajectory length
(median), and alignment (time_offset). They disagree on weights, K,
and recency. This is the most agreement the two surfaces have shown
in several exports.

**Feature distributions still show the episode advantage for retrieval:**
At the canonical-best 18-hour lookback, episode history produces larger
and tighter gap/volume signals than raw history:

- `last_gap`: `2.678 -> 2.995`
- `mean_gap`: `2.735 -> 3.034`
- `last_volume`: `3.396 -> 3.798`
- `mean_volume`: `3.420 -> 3.792`

Standard deviations also tighten under episode collapse (e.g. `last_gap`
std `0.989 -> 0.829`, `last_volume` std `1.039 -> 0.770`). These shifts
are consistent with cluster-internal top-ups being removed from the
state library. Raw history has regained the canonical advantage because
cluster feeding has returned on Apr 21 evening (three bottles in 3.1h),
and the scoring events (bottle-only) reward models that predict those
cluster-internal events.

**Recent_only weighting replaces means_only at the top:** The prior
export's top cluster used means_only `[0.5, 2, 0.5, 2, 1, 1]`, which
emphasized rolling mean_gap and mean_volume. The current top 4 instead
cluster on recent_only `[2, 0.5, 2, 0.5, 1, 1]`, which emphasizes the
instantaneous last_gap and last_volume over their means. This is a
regime-level shift back toward the volatility-friendly weighting: when
the cadence becomes volatile again (cluster feeding, rapid gap
alternation), the latest event is the most informative signal; when
the cadence is stable, averaged values separate analogs more reliably.

### Simulation-study findings

`tests/simulation/test_analog_trajectory.py` validates the Analog
Trajectory implementation against a synthetic DGP where the analog
hypothesis is exactly true. The DGP is a clean bottle-only
alternating-archetype schedule: two distinct state archetypes repeat
across 14 days, each with a characteristic subsequent trajectory.

Both archetypes anchor at the same hour (`08:00`). This forces
retrieval to separate states using recent gap/volume structure rather
than `sin_hour`/`cos_hour`. If the archetypes differed by time-of-day,
the test would mostly validate the hour features instead of the
intended recurrence signal.

The suite validates three properties on that conforming DGP:

- **Retrieval correctness:** the nearest-neighbor search recovers
  same-archetype historical anchors exactly under a focused retrieval
  regime.
- **Forecast conformance:** the public forecaster reproduces the
  planted future for a new occurrence of the archetype under that same
  regime.
- **Canonical diagnostic:** replay on a targeted grid rewards focused
  retrieval over deliberately blurrier alternatives.

These results confirm that **the implementation behaves correctly on
clean hypothesis-conforming data**. They do not validate the production
episode configuration end to end: the fixture uses raw history and
omits clustered top-ups to isolate analog retrieval from episode
collapse. All synthetic gaps stay above the clustering-extension
boundary, so `HISTORY_MODE="episode"` is effectively a no-op on this
DGP.

The canonical diagnostic also reinforces a finding from the real-data
sweep: the analog canonical surface is shallow. Small fixture changes
move the exact top-ranked candidate while preserving the broader
ordering that focused retrieval beats blurrier retrieval. Regime-level
assertions are therefore more defensible than exact-best-candidate
assertions.

## Conclusions

**Disposition: Change.** Analog Trajectory ships updated constants:

- `HISTORY_MODE = "raw"`
- `LOOKBACK_HOURS = 18`
- `FEATURE_WEIGHTS = recent_only [2, 0.5, 2, 0.5, 1, 1]`
- `K_NEIGHBORS = 5`
- `RECENCY_HALF_LIFE_HOURS = 240`
- `TRAJECTORY_LENGTH_METHOD = "median"`
- `ALIGNMENT = "time_offset"`

The retune on the new export moved four constants: history mode
(`episode` to `raw`), lookback (`12h` to `18h`), weights (`means_only`
to `recent_only`), and recency (`120h` to `240h`). K, trajectory
length, and alignment all held. Headline recovered from `64.5` to
`70.9` (+6.4), with count essentially flat (`92.9` to `92.8`) and
timing improving from `45.9` to `54.8` (+8.9). The improvement is
entirely from timing, matching the driver of the degradation.

The history-mode flip is the most consequential change. Cluster feeding
has returned in the newest four days — three bottles within 3.1h on
Apr 21 evening (17:49, 19:13 cluster, followed by a 5.8h overnight
gap). Raw history regains the cluster-preservation advantage because
the canonical scorer evaluates against bottle-only events, including
cluster-internal ones. Episode collapse still wins every local
diagnostic, reopening the internal/canonical divergence on this axis.

The recency half-life has moved again: 240h (three exports) to 36h
(one export) to 120h (one export) to 240h (this export). The axis has
now covered the full production grid across four consecutive exports.
240h is interior with a monotonic decline above it (hl=360 scores
69.4, hl=480 scores 68.4, hl=720 scores 67.1). Broader recency fits
the current data regime because the baby's older cluster-feed history
from Apr 10-14 is informative again now that cluster patterns have
returned.

Recent_only weighting replaces means_only at the top. The shift away
from rolling-mean emphasis back toward instantaneous values tracks
the transition from the stable 2-3h cadence on `20260420` to the
current cluster/recovery alternation. When the cadence becomes
volatile again, the latest event carries more signal than any rolling
mean.

time_offset alignment leads gap by 0.3 headline points, continuing
the long-standing pattern of alignment oscillating between exports.
The axis is effectively tied.

The internal/canonical divergence narrowed on lookback (both 18h),
trajectory length (both median), and alignment (both time_offset)
but reopens on history mode, weights, K, and recency. Canonical
replay continues to be the shipping gate.

## Open questions

### Model-local

- **Recency half-life covers the full production grid across four
  exports.** The optimum has now moved 240h -> 36h -> 120h -> 240h
  across four consecutive exports. The same-axis probe at
  `[240, 360, 480, 720]` confirms 240h is interior on this export. The
  axis has visited every grid value in the last four exports, which
  strongly suggests the signal is not driven by a slow drift in an
  underlying regime but by export-to-export data composition. A smoother
  adaptation strategy (e.g., a median over the last N export winners,
  or a hand-set value with an acceptability band) may outperform
  export-by-export retuning if the oscillation continues.
- **Constant churn between exports continues.** The optimal constant
  combination has now shifted on every one of the last eight exports.
  Four constants changed this export (history, lookback, weights,
  recency). K, trajectory length, and alignment held. Only trajectory
  length (median) has held for more than two consecutive exports. The
  shallow canonical surface means small data changes can move the exact
  winner, and no individual constant is stable enough to call a
  long-term choice.
- **Gap/time_offset alignment remains effectively tied.** The top 10
  split 6/4 between alignments, and the headline margin is 0.3 points
  at the best config. This axis has oscillated across every recent
  export and is expected to continue doing so.
- **Raw-vs-episode margin flipped again.** Raw leads by +3.3 headline
  points on this export (70.9 vs 67.6), reversing the prior export's
  +3.1 episode lead. The flip tracks the return of cluster feeding on
  Apr 21 evening. This axis has flipped on five of the last seven
  exports and is driven almost entirely by cluster-feeding frequency
  in the scoring window.
- **Top-up/cluster windows still the hardest cases.** The last-10-state
  neighbor-quality table shows the Apr 21 17:49 state (gap=1.7h,
  vol=2.0oz, cluster-internal top-up) produces the largest step-2
  error (2.75h) in the recent set, and the Apr 21 19:13 state
  (gap=1.4h, end of cluster) produces the next largest (2.11h at step
  1). Cluster-adjacent states remain the hardest cases, and the recent
  neighbor distances (d=1.57-2.16 on the Apr 22 01:00 state) indicate
  the state library has no close analogs for these transitions.
- **How robust is the model once archetypes overlap or drift?** The
  simulation suite validates clean recurrence, not ambiguous or
  contaminated states. The next synthetic extensions should test
  near-miss archetypes, gradual archetype evolution, and top-up
  contamination.

### Cross-cutting

- **Timing as shared bottleneck:** Count is `92.8`; timing is `54.8`.
  Timing remains the binding constraint. Both numbers regressed vs the
  prior shipped export (count -2.0, timing -2.4), partly reflecting
  that the new canonical replay windows include the hard Apr 21 evening
  cluster. The count-vs-timing asymmetry still dominates the headline
  across all five models (see `feedcast/research/README.md`).
- **Cluster-feeding frequency drives history-mode choice.** The analog
  model's history-mode flip back to raw coincides with cluster feeding
  returning on Apr 21 evening. This is the second flip in three exports
  and is the strongest single predictor of history-mode choice. Other
  models that choose between raw and episode history likely face the
  same decision on the current export.
- **Broader recency remains the signal.** The analog model's retune
  moved recency from 120h up to 240h, crossing the high boundary of
  the prior production grid. If other base models (slot_drift,
  latent_hunger, survival_hazard) have parameters controlling
  historical weight decay, they may benefit from similar widening now
  that the neighbor pool needs to reach back into older cluster-feed
  history from Apr 10-14.
- **Recent_only weighting replaces means_only at the top.** The shift
  from rolling-mean emphasis back to instantaneous last_gap and
  last_volume tracks the transition from stable to volatile cadence
  on this export. Other models may encode an analogous "latest vs
  averaged" tradeoff and could benefit from rechecking that choice
  whenever cluster feeding returns.
