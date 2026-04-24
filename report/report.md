# Silas Feeding Forecast

**Thursday, April 23, 2026** · 55 days old · Cutoff: 7:11 AM

## Next Feeds

![Featured Forecast](schedule.png)

## Model Trajectories

![Forecast Trajectories](spaghetti.png)

## Trend Insights

**The newest 60 hours (21 feeds since the Apr 20 evening run) push the consolidation story further than the prior report saw.** The bedtime stretch, from Silas's last evening feed to his first overnight feed, jumped from the 4.3-4.8 hour band of Apr 17-19 to 5.8 hours on Apr 21 (19:13 to 01:00) and 6.6 hours on Apr 22 (19:36 to 02:09). The Apr 22 to 23 overnight is the standout: the 02:09 feed was the only wake-up between 19:36 and the 07:11 morning feed, an 11.5-hour overnight window covered by a single feed. Two consecutive nights now show a much longer first stretch than anything in the baseline, so this reads as a real shift rather than noise. Volume in the new window has narrowed sharply too: 16 of 21 new feeds were exactly 4.00 oz, with only one 3.25 oz feed and a 2 oz top-up as outliers. Multi-feed clusters stayed at zero across the entire new window, continuing the pattern the prior report flagged for Apr 19-20.

**Seven-day context.** Daily intake has settled into a tight 30-34 oz band across 8 episodes per day (Apr 17-22), with the per-episode average sitting at 3.7-4.3 oz every day. Daytime cadence is unchanged at roughly 1.5-3 hours between feeds, often with a small 2 oz top-up around 17:00-19:00 before the long bedtime gap. The overall picture is that Silas is converging on a simple shape: roughly 6-7 daytime feeds of 4 oz spaced 2-3 hours apart, an evening top-up, then one wake-up overnight before a 6-7 AM morning feed. Two weeks ago the same baseline showed shorter overnight gaps and more frequent top-ups; that pattern is fading.

| Day | Episodes | Total | Avg/Ep | >=4 oz | Multi | Bedtime gap |
|-----|:--------:|:-----:|:------:|:------:|:-----:|:-----------:|
| Apr 17 | 7 | 27.1 oz | 3.87 oz | 5/7 | 0 | 4.8 h |
| Apr 18 | 8 | 34.0 oz | 4.25 oz | 7/8 | 1 | 4.3 h |
| Apr 19 | 9 | 33.5 oz | 3.72 oz | 6/9 | 0 | 4.8 h |
| Apr 20 | 8 | 30.5 oz | 3.81 oz | 7/8 | 0 | 3.5 h\* |
| **Apr 21** | **8** | **30.4 oz** | **3.79 oz** | **7/8** | **0** | **5.8 h** |
| **Apr 22** | **8** | **31.2 oz** | **3.91 oz** | **7/8** | **0** | **6.6 h** |

\* Apr 20's bedtime gap was broken by a 2 oz top-up at 19:50 that did not cluster with the prior 18:05 feed; the next stretch ran 19:50 to 23:22.

## Retrospective Accuracy

The "Last Run" column scores prior run `20260420-190913` against actuals observed in the current export (horizon 24.0h, coverage 100%).
The "Historical" column is the weighted mean across 10 stored retrospectives (5 full 24h, avg coverage 74%), reflecting the model versions that made those earlier predictions.
Higher is better (0-100 scale).

| Model | Last Run | Historical |
| ----- | -------: | ---------: |
| Slot Drift | 73.5 | 63.0 |
| Survival Hazard | 65.6 | 61.9 |
| Consensus Blend | 62.1 | 59.8 |
| Latent Hunger State | 60.5 | 62.4 |
| Analog Trajectory | 60.4 | 60.8 |
| Agent Inference | 60.2 | 66.0 |


## Methodologies


### Slot Drift

Daily template model that identifies recurring feeding episode slots
and tracks their drift over time. Instead of predicting individual
gaps, it asks: "what does a typical day look like, and how is it
shifting?"

The model first collapses raw feed history into feeding episodes
(close-together feeds that form a single hunger event). It then
groups episodes into calendar days, determines a canonical slot count
(median daily episode count over the lookback window), and builds a
template of slot positions by taking the median hour-of-day for each
ordinal position across days that match the canonical count. Each
day's episodes are aligned to the template using the Hungarian
algorithm with circular time-of-day distance. Episodes that exceed a
cost threshold are left unmatched.

After alignment, each slot has a position history across days. A
recency-weighted linear regression estimates the current position and
drift rate for each slot. The forecast projects
today's unfilled slots and tomorrow's full schedule, with one
additional day of drift applied to tomorrow's positions. Volume is a
recency-weighted per-slot average.

Uses bottle-only events (no breastfeed merge). Breastfeeding volume
is estimated, not measured, and Slot Drift is primarily a timing model.

### Analog Trajectory

Instance-based forecasting that asks "when have we seen a feeding
episode like this before, and what happened next?" Instead of fitting a
global function, the model stores historical episode states with their
subsequent observed trajectories and retrieves the closest analogs at
forecast time.

The model first builds bottle-only events, then collapses close-together
feeds into feeding episodes. Each episode state is summarized by six
features: last gap, rolling mean gap, last volume, rolling mean volume,
and circular hour-of-day (`sin_hour`, `cos_hour`). The rolling means use
a configurable lookback window.

Similarity is weighted Euclidean distance with per-feature weights that
currently give hour-of-day the strongest influence, while gap and
volume remain available as supporting context. The model retrieves the K
nearest historical states and weights them by both proximity and
recency.

The forecast is produced by blending neighbor gap sequences step by
step. Gaps are rolled forward from the cutoff to generate predicted feed
times, and per-step volumes are weighted averages from the same neighbor
trajectories. The number of predicted steps is the median neighbor
trajectory length.

The model requires at least 10 complete historical states. A state is
complete only if it has at least 3 future events and at least one future
event at least 20 hours after the anchor episode. This is a practical
completeness rule, not a literal requirement that the full future be
observed for all 24 hours.

### Latent Hunger State

Mechanistic model that treats hunger as a hidden variable rising over
time and partially reset by each feed. A larger feed drives hunger
lower, so the next feed takes longer. The model simulates this process
forward to produce a 24-hour schedule.

The satiety reset is multiplicative: after a feeding episode of V
ounces, hunger drops to threshold × exp(−rate × V). This guarantees
partial resets — no feed fully zeroes hunger — so volume always
influences the predicted gap. The growth rate (how fast hunger
rebuilds) is estimated from recent episodes using a recency-weighted
average, allowing the model to track the baby's changing metabolic
pace.

The model operates on episode-level history: close-together feeds are
collapsed into single feeding episodes before growth rate estimation,
volume computation, and hunger state tracking. This removes
cluster-internal noise (e.g., top-up feeds) that would otherwise
contaminate the growth rate signal.

At forecast time the model computes the current hunger level from the
last observed episode and elapsed time, then simulates forward: hunger
grows until it crosses the threshold, a feed fires at the simulation
median volume, hunger resets, and the cycle repeats.

Future feed volumes are not modeled as a separate trajectory. The
forward simulation uses the recency-median episode volume for each
predicted feed.

Uses breastfeed-merged events so that nearby breastfeed volume is
attributed to the next bottle event.
Infrastructure is in place for smooth circadian modulation of the
growth rate, but research found no benefit over the multiplicative
model's inherent volume-driven day/night sensitivity — larger
overnight feeds already produce longer predicted gaps.

### Survival Hazard

Hazard-based point-forecast model that frames each feeding episode as a
survival event whose likelihood increases with elapsed time. Uses a
Weibull hazard function with a configured overnight/daytime split to
capture the structurally different feeding regimes.

Raw bottle feeds are collapsed into feeding episodes, removing
cluster-internal gaps that would otherwise contaminate the gap
distribution. All model computation — scale estimation, conditional
survival, simulation — operates on episode-level data.

Overnight episodes follow a higher-shape Weibull: more regular timing
with tighter clustering around the median. Daytime episodes follow a
lower-shape Weibull: more variable timing with a broader spread. The
scale parameter for each period is estimated at runtime from recent
same-period episode gaps, allowing the model to track the baby's
changing pace.

The forecast uses the median of the Weibull survival function as the
point prediction — the time at which there is a 50% probability the
next feed has occurred. The first predicted feed accounts for the time
already elapsed since the last observed episode using the conditional
survival function. Later predicted feeds chain deterministic Weibull
medians rather than sampling from the full distribution.

This methodology intentionally stays at the level of mechanism. Current
fitted values, empirical comparisons, and replay evidence live in
`artifacts/research_results.txt`. Current production constants live in `model.py`.

### Consensus Blend (featured)

Combines the scripted models into one forecast by finding where
a majority of models agree that a feed will happen.

Before comparing models, the blend collapses each model's predictions
into feeding episodes. If a model predicts a feed and a nearby top-up
within the cluster window, those predictions become one episode-level
point. This prevents attachment feeds from distorting the vote.

For each episode-level prediction from any model, the blend looks at
what the other models predict nearby (within a configurable search
window) and asks: do a strict majority of models place a feed in this
region? If so, that region becomes a candidate consensus feed. Its
predicted time is the median of the contributing models' timestamps,
and its volume is the median of their volumes.

Many overlapping candidates can describe the same real feed, so the
blend picks the best non-overlapping set. Two rules prevent double-
counting: each individual model prediction can only support one
consensus feed, and two consensus feeds cannot be closer than the
configured conflict window. The final schedule is the highest-quality set of
feeds that satisfies both rules.

This approach means the consensus naturally favors feeds where
multiple models agree on timing, while isolated predictions that
only one or two models support are filtered out.

### Agent Inference

Four-bucket cadence projection. The model collapses raw bottle feeds
into feeding episodes using the shared clustering rule (73-minute base
gap, 80-minute extension for small top-ups), then examines the most
recent 7 days of episode-level history with exponential recency
weighting (48-hour half-life).

Each inter-episode gap is tagged by the clock hour of the feed that
starts the gap and assigned to one of four sub-periods: evening
(19:00-22:00), deep night (22:00-03:00), early morning (03:00-07:00),
and daytime (07:00-19:00). Within each sub-period, the recency-weighted
median of observed gaps yields a characteristic gap duration. For this
run: evening 5.78h (n=7), deep night 3.74h (n=9), early morning 3.04h
(n=8), daytime 2.07h (n=31).

Starting from the cutoff, the forecast steps forward by applying the
sub-period gap that matches the clock hour of each predicted feed's
start. Feed count (8 episodes over 24 hours) matches the stable recent
daily episode count of 8. Volume is a flat 4.0 oz per predicted
episode, the recency-weighted median across recent episode volumes.

---

*Export: `export_narababy_silas_20260423.csv` · Dataset: `sha256:086c63c9...`
· Commit: `081b653`
· Generated: 2026-04-23 17:21:21*
