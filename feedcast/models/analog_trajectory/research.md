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
| Run date | 2026-04-20 |
| Export | `exports/export_narababy_silas_20260420.csv` |
| Dataset | `sha256:32f132d7269668c4a6a074d8defcd5f0be8f886f90be367325831c743867131a` |
| Command | `.venv/bin/python -m feedcast.models.analog_trajectory.analysis` |
| Canonical headline | 73.2 |
| Availability | 25/25 windows (100%) |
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
episode history at the canonical-best lookback (`9h`). This is the
simplest way to see how episode collapse changes the state space before
any tuning metric is applied.

## Results

### Canonical findings

The full canonical sweep selects:

| Parameter | Value |
|---|---|
| `HISTORY_MODE` | `episode` |
| `LOOKBACK_HOURS` | `12` |
| `FEATURE_WEIGHTS` | `means_only [0.5, 2, 0.5, 2, 1, 1]` |
| `K_NEIGHBORS` | `5` |
| `RECENCY_HALF_LIFE_HOURS` | `120` |
| `TRAJECTORY_LENGTH_METHOD` | `median` |
| `ALIGNMENT` | `time_offset` |

The current production configuration scores:

| Metric | Score |
|---|---|
| Headline | 73.2 |
| Count | 94.8 |
| Timing | 57.2 |

All 25 windows scored (100% availability).

This retune on the new export (`20260420`) recovers +8.4 headline
points over the prior constants (tuned on `20260416`), which had
degraded from `70.5` to `64.7` on the new data. Count dropped from
`92.9` to `90.7` and timing fell from `54.1` to `46.8` on the same
25-window canonical replay. Six constants changed: history mode (`raw`
to `episode`), lookback (`9h` to `12h`), weights (`gap_emphasis` to
`means_only`), K (`7` to `5`), recency (`36h` to `120h`), and alignment
(`gap` to `time_offset`). Trajectory length stays at `median`.

The raw-vs-episode canonical margin reversed to episode by +3.1 headline
points (`73.2` vs `70.1`) — the largest episode-favoring margin since
the 2026-04-01 retune. The two best candidates disagree on lookback
(12h vs 48h), weights (means_only vs recent_only), K (5 vs 3), recency
(120h vs 36h), and alignment (time_offset vs gap). They agree only on
trajectory length.

time_offset alignment leads gap by 0.6 headline points on the top
candidate (73.2 vs 72.6 at rank 4). The axis remains effectively tied:
6 of the top 10 use time_offset and 4 use gap.

The top of the canonical surface is tight: all top 10 candidates use
episode history, `lb=12h`, `k=5`, and median trajectory length. 7 of 10
use means_only weighting, with the rest using hour_emphasis. Recency
clusters at 120h (5 of 10), 240h (3 of 10), and 72h (2 of 10). The
regime-level signal is a shift back toward broader retrieval on a
cleaner, means-driven state representation.

`RECENCY_HALF_LIFE_HOURS=120` is interior on the production grid
`[36, 72, 120, 240]`: rank 6 uses hl=72 (72.4) and ranks 2-3 use
hl=240 (72.7 / 72.6), with hl=120 leading at 73.2. No same-axis
probe was needed because the grid brackets the winner on both sides.

This reverses the open question from the prior export's 36h interior
winner. The recency axis has now swung from 240h (three consecutive
exports) to 36h (one export) to 120h (this export). Tight recency was
a response to fast regime change between exports; broader recency fits
the current, more stable cadence.

Timing recovered substantially (`46.8` to `57.2`, +10.4 points),
matching the driver of the degradation on the prior config. Count also
improved (`90.7` to `94.8`, +4.1 points).

### Diagnostic findings

**Episode history is locally cleaner and now also canonically preferred:**
The best diagnostic episode configuration beats the best diagnostic raw
configuration on every local metric:

| Metric | Raw best | Episode best |
|---|---|---|
| `full_traj_MAE` | 1.417h | 1.064h |
| `gap1_MAE` | 0.738h | 0.656h |
| `traj3_MAE` | 0.759h | 0.660h |

The diagnostic/canonical disagreement on history mode is resolved on
this export: both surfaces prefer episode history. This is the first
time since 2026-04-01 that the two layers agree on history mode.

**Internal and canonical metrics still diverge on most other axes:** The
best episode diagnostic configuration is (`episode`, `48h`, `means_only`,
`k=7`, `36h`, `mean`, `gap`), while the shipped canonical configuration
is (`episode`, `12h`, `means_only`, `k=5`, `120h`, `median`,
`time_offset`). They agree on history mode (episode) and weighting
(means_only), but disagree on lookback, K, recency, trajectory length
method, and alignment. Weighting is a new point of agreement this
export as both surfaces moved to means_only.

**Feature distributions still show the episode advantage for retrieval:**
At the canonical-best 12-hour lookback, episode history produces larger
and tighter gap/volume signals than raw history:

- `last_gap`: `2.653 -> 2.990`
- `mean_gap`: `2.744 -> 3.052`
- `last_volume`: `3.368 -> 3.795`
- `mean_volume`: `3.417 -> 3.791`

Standard deviations also tighten under episode collapse (e.g. `last_gap`
std `0.973 -> 0.801`, `last_volume` std `1.053 -> 0.779`). These shifts
are consistent with cluster-internal top-ups being removed from the
state library, and the canonical advantage of raw (prior exports) has
faded because multi-feed clusters have become rare in the newest four
days (one cluster over Apr 17-20, vs roughly one per day earlier).

**Means-only weighting replaces gap_emphasis at the top:** The prior
export's top cluster used gap_emphasis `[2, 2, 1, 1, 1, 1]`, which
emphasized the most recent gap. The current top 10 instead clusters on
means_only `[0.5, 2, 0.5, 2, 1, 1]`, which emphasizes rolling mean_gap
and mean_volume over their instantaneous counterparts. This is a
regime-level shift: when the cadence is volatile, the latest gap is the
most informative signal; when the cadence is stable, averaged values
separate analogs more reliably.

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

- `HISTORY_MODE = "episode"`
- `LOOKBACK_HOURS = 12`
- `FEATURE_WEIGHTS = means_only [0.5, 2, 0.5, 2, 1, 1]`
- `K_NEIGHBORS = 5`
- `RECENCY_HALF_LIFE_HOURS = 120`
- `TRAJECTORY_LENGTH_METHOD = "median"`
- `ALIGNMENT = "time_offset"`

The retune on the new export moved six constants: history mode (`raw`
to `episode`), lookback (`9h` to `12h`), weights (`gap_emphasis` to
`means_only`), K (`7` to `5`), recency (`36h` to `120h`), and alignment
(`gap` to `time_offset`). Only trajectory length (median) held.
Headline recovered from `64.7` to `73.2` (+8.4), with count improving
from `90.7` to `94.8` and timing improving from `46.8` to `57.2`. The
improvement is strong on both axes, with timing contributing the
majority of the headline lift (+10.4 points).

The history-mode flip is the most consequential change. Multi-feed
cluster events have become rare in the newest four days (one cluster
over Apr 17-20, down from roughly daily), so raw history no longer has
the cluster-preservation advantage that justified it on prior exports.
Episode collapse now wins both the diagnostic and canonical surfaces,
the first joint agreement on history mode since 2026-04-01.

The recency half-life has moved again: 240h (three exports) to 36h
(one export) to 120h (this export). Tight recency was a response to
fast regime change; broader recency fits the current, more stable
cadence. 120h is interior on the production grid (72h scores 72.4 and
240h scores 72.7). The swing across three exports is large but not
unexpected given how much the underlying pattern has shifted over the
same period.

Means-only weighting replaces gap_emphasis at the top. The shift away
from instantaneous-gap emphasis toward rolling means tracks the
transition from volatile short-gap patterns to a stable 2-3h daytime
cadence with a consolidating 4-5h bedtime gap.

time_offset alignment leads gap by 0.6 headline points, continuing the
long-standing pattern of alignment oscillating between exports. The
axis is effectively tied.

The internal/canonical divergence narrowed on history mode and weights
(both now agree) but remains on lookback, K, recency, trajectory
length, and alignment. Canonical replay continues to be the shipping
gate.

## Open questions

### Model-local

- **Recency half-life swung wildly again.** The optimum has now moved
  240h -> 36h -> 120h across the last three exports, covering most of
  the production grid. 120h is interior this export, so the grid is
  locally adequate. The larger question is whether the recency axis is
  driven by real regime shifts (cluster feeding density, bedtime gap
  consolidation) or by noise on a shallow canonical surface. Tracking
  the recency winner across the next several exports should clarify
  whether a smoother adaptation strategy is warranted in place of
  export-by-export retuning.
- **Constant churn between exports continues.** The optimal constant
  combination has now shifted on every one of the last seven exports.
  Six constants changed this export (history, lookback, weights, K,
  recency, alignment). Only trajectory length (median) has held for
  multiple consecutive exports. The shallow canonical surface means
  small data changes can move the exact winner, and no individual
  constant is stable enough to call a long-term choice.
- **Gap/time_offset alignment remains effectively tied.** The top 10
  split 6/4 between alignments, and the headline margin is 0.6 points
  at the best config. This axis has oscillated across every recent
  export and is expected to continue doing so.
- **Raw-vs-episode margin is now large enough to matter.** Episode leads
  by +3.1 headline points on this export, the largest margin since
  2026-04-01. Prior exports saw narrow raw leads while cluster feeding
  was more common. If cluster feeding remains rare in the next export,
  episode history may stabilize as the long-term choice; if clusters
  return, history mode may flip again.
- **Top-up/cluster windows still the hardest cases.** The last-10-state
  neighbor-quality table shows the Apr 18 19:51 state (gap=2.3h, near a
  cluster) produces the largest step-1 error in the recent set (1.26h).
  Cluster-adjacent states remain harder to retrieve than steady-state
  ones even with cluster-reduced data.
- **How robust is the model once archetypes overlap or drift?** The
  simulation suite validates clean recurrence, not ambiguous or
  contaminated states. The next synthetic extensions should test
  near-miss archetypes, gradual archetype evolution, and top-up
  contamination.

### Cross-cutting

- **Timing as shared bottleneck:** Count is `94.8`; timing is `57.2`.
  Timing remains the binding constraint but the gap narrowed further
  this export (timing +3.1 vs the prior shipped export, count +1.9).
  The count-vs-timing asymmetry still dominates the headline across all
  five models (see `feedcast/research/README.md`).
- **Cluster-feeding frequency drives history-mode choice.** The analog
  model's history-mode flip back to episode coincides with cluster
  feeding becoming rare in the newest four days. If other models that
  choose between raw and episode history encode this tradeoff, they
  likely face the same decision on the current export.
- **Broader recency may be returning across models.** The analog model's
  retune moved recency from 36h back up to 120h. If other base models
  (slot_drift, latent_hunger, survival_hazard) also have parameters
  controlling historical weight decay, they may benefit from a similar
  widening now that the baby's cadence has stabilized. This is the
  opposite signal from the prior export's "tighten recency everywhere"
  note.
- **Means-only weighting replaces gap_emphasis at the top.** The shift
  from emphasizing the most recent gap to emphasizing rolling-mean
  features tracks the transition from volatile to stable cadence.
  Other models may encode an analogous "latest vs averaged" tradeoff
  and could benefit from rechecking that choice.
