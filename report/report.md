# Silas Feeding Forecast

**Monday, April 20, 2026** · 52 days old · Cutoff: 6:05 PM

## Next Feeds

![Featured Forecast](schedule.png)

## Model Trajectories

![Forecast Trajectories](spaghetti.png)

## Trend Insights

**The newest four days (Apr 17-20, 30 episodes since the last run) introduce one real new pattern:** Silas is now holding a longer stretch between his evening feed and his first overnight feed. The last three nights all ran 4.3-4.8 hours end-of-evening to first night feed (Apr 17→18: 4.8 h, Apr 18→19: 4.3 h, Apr 19→20: 4.8 h), compared with 3.0-3.8 hours in the prior baseline. That is the first clear sign of a bedtime window beginning to consolidate. The deep-night rhythm after midnight has not changed — feeds are still about every 3.3-3.7 hours from midnight to dawn — so the gain is at the bookend, not in the middle of the night. Multi-feed clusters also became rare in the new window: only one across four days (a 3.5 + 1.0 oz top-up on Apr 18), down from roughly one a day earlier in the week.

**Seven-day context:** Intake is sitting still while the pattern cleans up. Per-episode volumes hover around 4 oz every day (3.72-4.25 oz), daily intake stays in a 27-34 oz band, and episode count floats between 7 and 9 as Silas trades feed size for frequency. Daytime spacing is a comfortable 2-3 hours. Today (Apr 20) is the tidiest day of the window so far: every one of the six feeds to date has been at least 4 oz, all spaced 2.1-3.8 hours apart, with no clusters.

| Day | Episodes | Total | Avg/Ep | ≥4 oz | Multi | Longest night gap |
|-----|:--------:|:-----:|:------:|:-----:|:-----:|:-----------------:|
| Apr 14 | 9 | 33.9 oz | 3.77 oz | 5/9 | 0 | 3.8 h |
| Apr 15 | 8 | 31.5 oz | 3.94 oz | 4/8 | 1 | 6.3 h\* |
| Apr 16 | 8 | 33.0 oz | 4.12 oz | 6/8 | 1 | 3.4 h |
| **Apr 17** | **7** | **27.1 oz** | **3.87 oz** | **5/7** | **0** | **4.8 h** |
| **Apr 18** | **8** | **34.0 oz** | **4.25 oz** | **7/8** | **1** | **4.3 h** |
| **Apr 19** | **9** | **33.5 oz** | **3.72 oz** | **6/9** | **0** | **4.8 h** |
| **Apr 20†** | **6** | **24.5 oz** | **4.08 oz** | **6/6** | **0** | **3.7 h** |

\*Follows the 5-7 PM three-feed cluster called out in the prior report.
†Through the 6:05 PM cutoff only.

## Retrospective Accuracy

The "Last Run" column scores prior run `20260416-223550` against actuals observed in the current export (horizon 24.0h, coverage 100%).
The "Historical" column is the weighted mean across 9 stored retrospectives (4 full 24h, avg coverage 71%), reflecting the model versions that made those earlier predictions.
Higher is better (0-100 scale).

| Model | Last Run | Historical |
| ----- | -------: | ---------: |
| Consensus Blend | 79.4 | 59.4 |
| Survival Hazard | 73.0 | 61.4 |
| Analog Trajectory | 70.8 | 60.9 |
| Slot Drift | 69.8 | 61.4 |
| Agent Inference | 65.6 | 66.9 |
| Latent Hunger State | 60.1 | 62.7 |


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
run: evening 4.76h (n=6), deep night 3.27h (n=11), early morning 3.38h
(n=9), daytime 2.28h (n=30).

Starting from the cutoff, the forecast steps forward by applying the
sub-period gap that matches the clock hour of each predicted feed's
start. Feed count (8 episodes over 24 hours) aligns with the typical
recent daily episode count of 8-9. Volume is a flat 4.0 oz per
predicted episode, the recency-weighted median across recent episode
volumes.

---

*Export: `export_narababy_silas_20260420.csv` · Dataset: `sha256:32f132d7...`
· Commit: `8c541c3`
· Generated: 2026-04-20 19:41:29*
