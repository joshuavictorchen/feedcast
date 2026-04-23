# Changelog

Tracks behavior-level changes to the Latent Hunger model. Add newest entries first.

## Lower SATIETY_RATE from 1.2 to 0.08 | 2026-04-20

### Problem

On the `20260420` export (four days of new data since the last tuning),
production `SATIETY_RATE=1.2` scored headline 62.16 — a 1.92-point drop
from 64.08 on the `20260416` export. The canonical landscape
restructured in the opposite direction from the prior retune: the
interior peak at sr=1.20 flattened, and the entire sr≥0.15 region
collapsed into a shallow band at 62.1–62.9 headline. A new active
plateau emerged at sr=0.04–0.12. The baby's pattern consolidated
further: per-episode volumes tightened into a 3.72–4.25 oz band (std
≈ 0.77 oz at the episode level), multi-feed clusters became rare (one
across four days), and the evening-to-first-overnight stretch extended
from 3.0–3.8h to 4.3–4.8h — the first clear sign of a consolidating
bedtime window.

### Research

Ran a combined sweep (0.01–3.0, then refined 0.04–0.14) on the
`20260420` export via `run_replay.py`. The landscape:

| sr | headline | count | timing |
|----|----------|-------|--------|
| 0.03 | 64.339 | 84.813 | 49.394 |
| **0.04** | **63.597** | **89.802** | **45.675** |
| **0.05** | **63.556** | **89.802** | **45.618** |
| **0.08** | **63.460** | **89.802** | **45.487** |
| **0.10** | **63.378** | **89.802** | **45.368** |
| **0.12** | **63.277** | **89.802** | **45.216** |
| 0.13 | 63.021 | 89.979 | 44.792 |
| 0.18 | 62.813 | 89.979 | 44.477 |
| 0.55 | 62.418 | 89.826 | 43.786 |
| 1.0 | 62.306 | 91.131 | 42.934 |
| 1.2 (prior) | 62.164 | 90.760 | 42.922 |
| 3.0 | 62.094 | 91.133 | 42.622 |

Two structural changes vs. the 20260416 sweep:

1. **Interior peak vanished; active plateau moved to low-sr.** sr=0.08
   (63.46) beats the prior production sr=1.20 (62.16) by 1.30 headline.
   The sr=0.04–0.12 band has identical count (89.80) and monotonically
   rising timing as sr drops. This is the tail of the
   "low-sr good-timing" regime before the count-collapse boundary.
2. **High-sr region flattened.** The prior plateau at sr=1.00–1.35
   (63.84–64.08) fell to 62.31–62.16, and the constant-gap limit at
   sr=3.0 (62.09) is back near the bottom of the surface rather than
   competitive.

The sr=0.03 spike (64.34 headline, 84.81 count) is the familiar
count-collapse outlier. Consistently avoided as a production choice.

A half-life cross-check at sr=0.08 (72/120/168/240h) showed 168h remains
close to optimal (63.52/63.30/63.46/63.48, span 0.22). No change to
`RECENCY_HALF_LIFE_HOURS`.

### Solution

Set `SATIETY_RATE=0.08`. Interior to the sr=0.04–0.12 plateau, safely
away from both the sr≤0.03 count-collapse boundary and the sr≥0.13
monotonic-timing-decline region. Headline +1.30 (62.16→63.46), timing
+2.57 (42.92→45.49), count −0.96 (90.76→89.80). All 25 windows scored at
100% availability.

At sr=0.08 the model operates in a lightly-attenuating satiety regime
(1oz → 0.077, 4oz → 0.274, 3.6x ratio, small absolute magnitudes). The
multiplicative design's volume-sensitivity mechanism stays alive — a
1oz snack bottle still produces a materially shorter predicted gap than
a 4oz feed — but the absolute magnitudes are small, which fits a data
window where typical feeds vary by well under an ounce and most of the
relevant timing variation comes from elapsed-time-since-last rather than
from volume differences.

This is the sixth satiety-rate optimum shift in three weeks
(0.05→0.55→0.18→0.55→1.20→0.08). The latest shift swings sr by an order
of magnitude in the opposite direction from the prior retune, and the
landscape shape flipped as well (interior peak → flat high-sr band with
a new low-sr plateau). The case for making `SATIETY_RATE` self-adapting
from recent volume–gap pairs (mirroring the runtime growth-rate
estimator) has strengthened and is now the leading open question for
this model.

## Raise SATIETY_RATE from 0.55 to 1.2 | 2026-04-16

### Problem

On the `20260416` export (five days of new data since the last tuning),
production `SATIETY_RATE=0.55` scored headline 62.98 — 0.1 points off
the 20260411 baseline but now clearly below a new interior peak. In the
broader 7-day window the baby's pattern consolidated: episode count
settled at 7–9 per day, per-episode volumes rose into a tight
3.77–4.16 oz band (4 oz as the new normal per the agent insights), and
cluster-feed events became rare. Under these tighter dynamics, the
canonical landscape no longer climbs monotonically toward the
constant-gap limit — a distinct non-degenerate peak emerged in the
sr=1.0–1.35 range.

### Research

Ran a combined sweep (0.03–3.0, then refined 1.05–1.35) on the
`20260416` export via `run_replay.py`. The landscape:

| sr | headline | count | timing |
|----|----------|-------|--------|
| 0.03 | 63.957 | 85.385 | 48.380 |
| 0.55 (prior) | 62.980 | 90.220 | 44.332 |
| 0.7 | 63.582 | 90.759 | 44.948 |
| 1.0 | 63.844 | 90.766 | 45.396 |
| **1.2** | **64.079** | **90.811** | **45.777** |
| 1.25 | 64.082 | 90.811 | 45.780 |
| 1.5 | 63.936 | 90.788 | 45.532 |
| 2.0 | 63.772 | 90.803 | 45.236 |
| 3.0 | 63.679 | 90.760 | 45.096 |

Two structural changes vs. the 20260411 sweep:

1. **Interior peak replaces monotonic climb.** sr=1.20 (64.08) beats the
   constant-gap limit at sr=3.0 (63.68). The model still earns its
   differentiated design hypothesis, just at a higher saturation
   regime — at sr=1.2, satiety effect is 0.70 for 1oz vs 0.99 for 4oz
   (1.4x range, nearly saturated for typical feeds, still informative
   for small snack bottles).
2. **sr=0.55 is now a local minimum in the 0.4–1.2 arm.** The old
   moderate plateau (0.40–0.70, 63.0–63.2) has flattened and been
   overtaken by the new plateau at 1.0–1.35 (63.8–64.1).

A half-life cross-check at sr=1.2 (72/120/168/240h) showed 168h remains
optimal (64.08 vs 62.76 / 63.73 / 63.75). No change to
`RECENCY_HALF_LIFE_HOURS`.

### Solution

Set `SATIETY_RATE=1.2`. Interior to the 1.0–1.35 plateau. Headline
+1.10 (62.98→64.08), timing +1.44 (44.33→45.78), count +0.59
(90.22→90.81). All 26 windows scored at 100% availability.

At sr=1.2 the model behaves as a near-constant-gap predictor for
typical feeds (3.5–5 oz), while still producing materially different
gaps for snack-sized feeds (1–2 oz → 0.70–0.91 satiety effect). That
matches the current data: snack clusters are rare and when they occur
the model should respond, but clean single feeds now dominate and
shouldn't be split into volume-dependent sub-regimes.

This is the fifth satiety-rate optimum shift in three weeks
(0.05→0.55→0.18→0.55 monotonic-climbing→1.2 interior-peak). The
canonical surface remains unstable across exports, but this shift is
backed by a structural change in the landscape rather than a plateau
drift.

## Raise SATIETY_RATE from 0.18 to 0.55 | 2026-04-11

### Problem

On the `20260411` export, production `SATIETY_RATE=0.18` scored headline
62.6, a 3.7-point drop from 66.3 on the prior export. The decline
affected all satiety rates (the constant-gap limit at sr>3 only reached
64.8), indicating a broader pattern shift. Within that context, the
canonical landscape climbed monotonically from sr=0.05 to the
constant-gap limit, with sr=0.18 sitting near the bottom of the range.

### Research

Ran a combined sweep (0.05-5.0) on the `20260411` export via
`run_replay.py`. The landscape:

| sr | headline | count | timing |
|----|----------|-------|--------|
| 0.18 (prior) | 62.629 | 94.682 | 41.872 |
| 0.40 | 63.028 | 94.923 | 42.263 |
| **0.55** | **63.109** | **94.801** | **42.441** |
| 0.70 | 63.158 | 94.785 | 42.524 |
| 0.80 | 63.279 | 94.773 | 42.708 |
| 2.0 | 64.691 | 94.923 | 44.691 |
| 5.0 (limit) | 64.796 | 94.923 | 44.850 |

The 0.40-0.70 range forms a gentle plateau (63.0-63.2) where volume
sensitivity is still meaningful. Above sr=0.80 the curve steepens as
the model converges toward a constant-gap predictor: at sr>3, all feeds
produce near-complete hunger resets and volume no longer differentiates
gap predictions. The full +2.2 headline gain to the constant-gap limit
was not adopted because it neutralizes the model's design hypothesis.

### Solution

Set `SATIETY_RATE=0.55`. Interior to the 0.40-0.70 plateau. Headline
+0.48 (62.63->63.11), timing +0.57 (41.87->42.44), count +0.12
(94.68->94.80). All 24 windows scored at 100% availability.

This is the fourth satiety-rate optimum shift in two weeks
(0.05->0.55->0.18->0.55). The value 0.55 was chosen because it has been
at or near optimal on 3 of the last 4 exports, sits in the moderate zone
that preserves volume sensitivity (2.1x ratio between 1oz and 4oz
satiety effects), and avoids chasing the constant-gap limit.

## Lower SATIETY_RATE from 0.55 to 0.18 | 2026-04-10

### Problem

On the `20260410(2)` export (7 hours of additional data beyond the
earlier `20260410` export), production `SATIETY_RATE=0.55` scored headline
65.2 — a 1.1-point drop from 66.3 on the earlier same-day export. The
canonical optimum shifted downward from the 0.5–0.8 plateau to a new
plateau at 0.12–0.20.

### Research

Ran a 17-candidate sweep (0.05–0.8, then refined 0.12–0.28) on the
`20260410(2)` export via `run_replay.py`. The landscape:

| sr | headline | count | timing |
|----|----------|-------|--------|
| 0.12 | 66.293 | 96.340 | 46.110 |
| 0.15 | 66.295 | 96.339 | 46.097 |
| **0.18** | **66.307** | **96.298** | **46.117** |
| 0.20 | 66.275 | 96.282 | 46.075 |
| 0.55 (prior) | 65.233 | 96.107 | 44.819 |

The plateau at sr=0.12–0.20 spans only 0.032 headline points. Below
that range, sr=0.03 scores headline 66.951 but count collapses to 84.5
(from 96.3), repeating the pattern where very low satiety rates neuter
volume sensitivity and degrade count accuracy despite improved timing.

### Solution

Set `SATIETY_RATE=0.18`. Chosen interior to the 0.12–0.20 plateau for
robustness. Headline +1.07 (65.23→66.31), timing +1.30 (44.82→46.12),
count +0.19 (96.11→96.30). All 25 windows scored at 100% availability.

This is the third satiety-rate optimum shift in two weeks (0.05→0.55→0.18),
confirming that the canonical surface is unstable across exports. The
baby's volume-gap dynamics are still evolving. At sr=0.18, satiety
effects are moderate (0.16 for 1oz, 0.51 for 4oz, 3.1x ratio),
preserving meaningful volume sensitivity without the over-reliance on
volume differentiation that degraded at sr=0.55 on this export.

## Raise SATIETY_RATE from 0.05 to 0.55 | 2026-04-10

### Problem

On the `20260410` export, production `SATIETY_RATE=0.05` scored headline
65.8 — a drop from 66.9 on the prior export. The canonical optimum
shifted upward: every rate from 0.3 to 0.8 outperformed 0.05. This
confirmed the open question in `research.md` that the low-rate preference
was export-specific rather than structural.

### Research

Ran a combined 19-candidate sweep (0.02–0.8) on the 20260410 export via
`run_replay.py`. The landscape:

| sr | headline | count | timing |
|----|----------|-------|--------|
| 0.05 (prior) | 65.798 | 96.254 | 45.526 |
| 0.3 | 66.103 | 96.334 | 45.935 |
| 0.5 | 66.265 | 95.281 | 46.727 |
| **0.55** | **66.308** | **95.280** | **46.807** |
| 0.6 | 66.302 | 95.278 | 46.817 |
| 0.8 | 66.339 | 95.232 | 46.932 |

Broad plateau from sr=0.5 to sr=0.8 (all within 0.074 headline points).
A half-life sweep at sr=0.55 (72–240h) showed negligible sensitivity
(0.2 points across the range); RECENCY_HALF_LIFE_HOURS kept at 168.

### Solution

Set `SATIETY_RATE=0.55`. Chosen interior to the plateau for robustness.
Headline +0.51 (65.80→66.31), timing +1.28 (45.53→46.81), count −0.97
(96.25→95.28). All 26 windows scored at 100% availability.

The improvement comes from stronger volume sensitivity: at sr=0.55 the
satiety effect is 0.42 for 1oz and 0.89 for 4oz (a 2.1× ratio with
large absolute effects), versus 0.05 and 0.18 at the prior sr=0.05
(a 3.7× ratio but small absolute effects). Larger absolute gap
differentiation improves timing on the canonical metric.

## Tune SATIETY_RATE from canonical multi-window sweep | 2026-03-31

### Problem

Production `SATIETY_RATE=0.257` was fitted on episode-level walk-forward
`gap1_mae`. Canonical multi-window evaluation (the authoritative metric)
had not been used for parameter selection.

### Solution

Ran 12-candidate canonical sweep via `tune_model()`. Best candidate
`SATIETY_RATE=0.05` improves headline +0.550 (66.3→66.9), driven by
count accuracy (+1.4). All 24 windows scored at 100% availability for
all candidates. The tuning surface is shallow (top 5 span 0.5 points).

The model retains meaningful volume sensitivity at sr=0.05 (satiety
effect scales ~3.7x from 1oz to 4oz), but the lower rate produces more
uniform gap predictions that score better on canonical episode-count
matching. Internal diagnostics (gap1_MAE) prefer higher satiety rates
(~0.6), but the canonical metric is authoritative. See `research.md`
for the full analysis.

## Add canonical multi-window evaluation and tuning | 2026-03-28

### Problem

Research script selected parameters by minimizing internal `gap1_mae`
(walk-forward gap error), a different metric than the canonical
`score_forecast()` used by replay and the tracker. Parameter choices
optimized for single-gap accuracy may not optimize full 24h trajectory
quality (episode count, timing, horizon weighting).

### Solution

Added two canonical sections to research.py:

1. **Canonical evaluation** — calls `score_model("latent_hunger")` with
   production constants. Reports aggregate headline/count/timing scores
   across multi-window evaluation with per-window breakdown.

2. **Canonical parameter tuning** — calls `tune_model()` to sweep
   `SATIETY_RATE` (0.05–0.8, 12 candidates) via multi-window canonical
   scoring. Growth rate is runtime-estimated and not overridable.
   Candidates ranked by availability tier first, then headline score.

Existing internal diagnostics (walk-forward gap1/gap3/fcount MAE,
additive vs multiplicative comparison, circadian analysis) are preserved
as diagnostic tools that explain *why* a parameter set works.

No model behavior change — only the research script is modified.

## Switch to episode-level history and re-tune parameters | 2026-03-27

### Problem

Growth rate estimation used raw consecutive-feed pairs. Cluster-internal
pairs (e.g., 3.0 oz feed → 50-min gap → 1.0 oz top-up) produced
artificially high implied growth rates from short gaps, biasing the
weighted average upward and predicting gaps shorter than the real
inter-episode rhythm. The satiety rate and recency half-life were both
tuned on this contaminated signal.

### Research

Episode-level grid search showed substantial improvements across all
walk-forward metrics: gap1_MAE 0.779 → 0.623 (−20%), gap3_MAE 0.823 →
0.655, fcount_MAE 1.75 → 1.41. Optimal satiety rate shifted from 0.800
(raw) to 0.257 (episode). Replay parameter sweeps confirmed the episode
× half-life interaction: raw data degrades at longer half-lives (73.4 →
64.7) while episode data improves (68.3 → 77.5).

### Solution

Three synergistic changes:

1. **Episode-level history** via `episodes_as_events()` — growth rate
   estimation, sim volume, and current hunger state all use inter-episode
   signals.
2. **SATIETY_RATE 0.386 → 0.257** — re-tuned on episode-level data.
   Lower rate fits the real volume-gap relationship without cluster
   inflation.
3. **RECENCY_HALF_LIFE_HOURS 48 → 168** — with cluster noise removed,
   growth rate estimation benefits from broader averaging. 168h =
   LOOKBACK_DAYS × 24, giving 50% weight at the lookback boundary.

Replay gate (`20260325` export, 03/24→03/25 window):

| Metric | Baseline (raw) | Episode-level | Delta |
|--------|----------------|---------------|-------|
| Headline | 73.351 | 78.471 | +5.120 |
| Count F1 | 94.242 | 100.0 | +5.758 |
| Timing | 57.091 | 61.576 | +4.485 |
| Episodes | 10/9/9 | 9/9/9 | perfect |

## Weight recent history more aggressively in growth-rate fitting | 2026-03-25

### Problem

Latest-24h replay on `exports/export_narababy_silas_20260323.csv` showed the
current `RECENCY_HALF_LIFE_HOURS=72` setting was reacting too slowly to recent
feeding pace changes. Baseline replay scored 70.024, while the best candidate
in the tested sweep reached 73.121.

### Solution

Reduce `RECENCY_HALF_LIFE_HOURS` from `72` to `48` so the growth-rate estimate
leans harder on the most recent events. On the latest 24h replay, that kept the
same predicted feed count but improved timing accuracy enough to raise the
headline score by 3.097 points.
