# Unspoken — Evaluation Protocol

> **DRAFT. Not frozen, not tagged.** For joint review. Every number marked *(dev check)* must be confirmed on dev before freeze. Evidence references: `docs/data-audit.md` (Phase 0) and `docs/open-questions.md` (Phase 1, Q1–Q11).

## 1. Research question

Can passive household sensors detect cognitive-related activity errors early, under a constrained caregiver alert budget?

| Aim | Question | Primary quantity |
|---|---|---|
| Effectiveness | How many annotated errors are found? | Sensitivity (post-onset detection) at the alert budget |
| Timeliness | How fast? | Delay from annotated onset, alongside the time-to-detection curve |
| Attention efficiency | How many extra alerts? | Unmatched alerts per 100 evaluable error-free instances (fixed by design), plus the rate achieved on holdout |

Four concepts are kept separate and never interchanged:
1. **Annotated error**: a CE `error-N` code placed by an external annotator on a sensor event.
2. **Experimenter-issued prompt**: a logged audio/video cue triggered by an experimenter.
3. **Actual need for assistance**: not observed in these data.
4. **Clinical urgency**: not observed, and not inferred.

## 2. Task and labels

**Name:** task-conditioned online error detection.

**Data:** CE (Zenodo 15716889) RawData, tasks 1–8. Each person is the canonical CA ID; for each duplicated session the lower CE ID is kept (Q3).

**Instance:** one person × one task 1–8 with an annotated `N-start` and a later `N-end` (a *bounded* instance).

**Error-positive instance:** a bounded instance with ≥ 1 raw error code.
- An **error instance** is one (code, session) pair.
- Its onset is the time of the first event marked with that code.
- The instance's **first onset** is the earliest error-instance onset.
- Onsets marked on experimenter (`E002`) events count by their time only.

**Eligible error-free instance:** a bounded instance with no raw code **and** listed in `Data_IndividualActivities/<act>/normal/` (Q2).
- Instances in neither folder, or with a code while listed as normal, are never negatives.
- Records outside CE are never negatives.

**Endpoint:** detection of annotated activity errors.

**Information available at prediction time t** (seconds since the annotated task start):

| Allowed | Never allowed |
|---|---|
| Task identity (1–8) | Task end time, total duration, final event count, fractions of duration |
| Task start time | Step labels (`a.s`), start/end/incomplete tokens, error codes |
| Ambient sensor events with timestamp ≤ t: motion, area motion, door, item, shake, analog water/burner, power, temperature, light | Experimenter markers (`E*`), prompt channels (`Kitchen`, `LivingRoom`), battery, `system`, `unknown` |
| Elapsed time t itself, even when no new event has occurred | Any event after t; folder membership; CA scores; diagnosis |

Cross-participant statistics (support, event-number and elapsed-time distributions, Poisson rates, normalisers) are estimated on dev training folds only.

**Shared causal prediction schedule:**
- Predict at t = 0, 10, 20, … seconds from task start. The 10 s interval is provisional *(dev check)*.
- The last prediction is the last tick ≤ task end. The evaluator uses task end to stop predicting; models never see it.
- Every method receives identical inputs and identical prediction ticks.

**Ordering note:** timestamps are not always monotonic within a second (Phase 0 §1.5). "Events at or before t" means events whose timestamp ≤ t, regardless of file order.

## 3. Unit and matching

- **One activity instance yields at most one alert.** The alert is placed at the first tick whose score is at or above the threshold, and the instance stops there.
  - Duplicate alerts therefore cannot occur, by construction.
  - Within-instance re-alerting is out of scope.
- **Each error-positive instance has exactly one outcome:**

| Outcome | Condition |
|---|---|
| **Early alert** | Alert tick < first onset |
| **Post-onset detection** | First onset ≤ alert tick ≤ last tick before task end |
| **Missed** | No alert by the last tick |

- **Only post-onset detection counts as success** in the primary analysis. All three outcome rates are reported.
- An early alert is **not** called a false positive. It may reflect real pre-onset difficulty, or an annotation placed late (Q6).
- **Onset at task start** affects 37/390 dev and 17/174 holdout positives with a first onset < 10 s; 28 dev onsets fall on the start event itself. When the onset is at t = 0, an alert at tick 0 counts as post-onset. These instances are reported in a footnote count.
- **Error-free instances:** any alert is an **unmatched alert**.
- **Prompts.** Q7–Q8 found no prompt event inside any bounded instance of tasks 1–8, so every error and every alert in the primary analysis falls "before the first prompt".
  - The pre-prompt sensitivity analysis is therefore identical to the primary analysis. It is reported as such, not run separately.
  - No inference is made about what would have happened without assistance.

## 4. Metrics

**Primary endpoint.** Sensitivity, i.e. the share of eligible error-positive instances with post-onset detection, at an operating point of **10 unmatched alerts per 100 evaluable error-free instances**.
- Secondary operating points are 5 and 20 per 100.
- These budgets are experimental settings, **not** clinically validated caregiver preferences.

**Threshold calibration (dev only).**
- An error-free instance alerts iff its maximum tick score ≥ threshold.
- On dev out-of-fold scores (participant-grouped CV, §5), choose the **lowest** threshold whose unmatched-alert rate is ≤ the budget.
- That threshold is applied unchanged to holdout. **Holdout is never recalibrated.**
- The rate actually achieved on holdout is reported next to every sensitivity.

**Reported for each method and operating point:**
1. Sensitivity (primary), early-alert rate, and missed-error rate. The three sum to 1 over error-positive instances.
2. Unmatched alerts per 100 evaluable error-free instances: target vs achieved.
3. **Delay:** median and IQR, in seconds from first onset to the alert tick, among post-onset detections. Always shown next to overall sensitivity.
4. **Cumulative time-to-detection curve.** F(s) = (post-onset detections with delay ≤ s) / (all eligible error-positive instances).
   - Missed and early-alert instances stay in the denominator and never count as detected.
   - Observation lengths differ (task end minus onset). Detection after task end is impossible, so those instances remain undetected for all s. This is treated as **failure, not censoring**; no Kaplan–Meier correction is applied.
   - The curve is drawn for s ∈ [0, s_max], where s_max is the dev 95th percentile of (task end − first onset) *(dev check)*. The share of instances whose remaining observation is shorter than s is shown beneath the curve.
5. **Tick-level precision, recall and F1**, for comparison with Das et al. 2016.
   - A tick is positive if an error-instance onset falls in (t − 10 s, t].
   - The tick is predicted positive if its score ≥ threshold, ignoring the one-alert rule.
   - This is *not* Das's event-level protocol (different unit, threshold rule and data subset). It is labelled "comparability-limited".
6. **Unmatched alerts per monitored hour** = unmatched alerts / total duration of evaluable error-free instances. Caveat: hours of scripted lab tasks are not hours of home life.

**Wording.** Use "missed error", not "false reassurance". Use "unmatched alert", not "false positive", wherever annotation completeness is uncertain, which is everywhere in this dataset.

**Uncertainty.** Participant-clustered bootstrap: 2,000 resamples of persons with replacement, percentile 95% CIs, seed 20261202. The threshold stays fixed inside the bootstrap.

**Subgroups.** Cognitively impaired (codes 1–2) vs others, descriptive only.
- **Minimum group size:** a subgroup is reported only if it has ≥ 20 eligible error-positive instances **and** ≥ 20 eligible error-free instances from ≥ 10 persons. Otherwise only counts are shown.
- Holdout after quarantine: impaired 40 positive / 60 error-free (21 persons), which meets the minimum. Dementia alone (4 / 0) does not.
- Younger adults (codes 8–9) contribute positives but no negatives (Q1). A sensitivity analysis excluding them is pre-specified.

**Expected precision.** 171 holdout positives at sensitivity 0.3 give a binomial SE of about 0.035 before clustering.

## 5. Methods

All are trained and tuned on dev only, with participant-grouped 5-fold CV (folds stratified by diagnosis code, seed 20261202). Each method outputs one score per tick, and the alert rule of §3 applies to all.

| # | Method | Inputs | Notes |
|---|---|---|---|
| M1 | **Elapsed-time rule** | task identity, t | Score = elapsed time relative to that task's dev error-free distribution (an empirical CDF of tick times reached). Floor baseline. |
| M2 | **One-class SVM after Das et al. 2016** | per-event features in the Das style (sensor ID, event pause, sensor pause, cumulative sensor counts; support, event-number/elapsed-time probabilities and Poisson count probabilities fitted on dev error-free training-fold instances only) | **Differences from Das:** (a) scores aggregated to ticks as the running max of per-event decision values ≤ t; (b) threshold from the alert budget, not max-F1 on a mixed validation set; (c) all 8 tasks, not 4; (d) participant-grouped CV; (e) leakage channels removed; (f) instance-level outcome. |
| M3 | **Gradient-boosted trees** | strictly causal tick features: t; counts per ambient sensor ≤ t; distinct sensors; time since last event; event rate over the last 30/60 s; time since each sensor last fired; task one-hot | Training labels per tick: error-free instances → 0; positive instances → 1 for ticks ≥ first onset. **Pre-onset ticks of positive instances are excluded from training** (ambiguous). |
| M4 | **Plain LLM** | task name, task step list from `activitylist.txt` (protocol text, not labels), and the rendered ambient-event prefix ≤ t | Same ticks; outputs a probability; prompt written and frozen on dev. See §5.1. |
| (M5) | Sequence model (optional) | same as M3, raw sequence | Only if a dev feasibility check shows enough positives per task. Not committed. |

**No designated final model.**
- **Selection rule:** the best dev participant-grouped CV sensitivity at 10/100.
- If 95% CIs overlap, prefer the simpler method, in the order M1 < M2 < M3 < M4 < M5.
- Holdout reports **all** methods.

All preprocessing, normalisation, thresholds and hyperparameters come from dev only.

### 5.1 LLM procedure

- **Model:** not fixed. Candidate `claude-opus-5-5`; Sonnet 5.5 and Haiku 5.5 are alternatives on cost (Q9). The decision follows a live `GET /v1/models` call and a dev token/latency pilot.
- **Identical setup:** same prefixes, context and schedule as the other methods.
- **Budget:** the full schedule is about 64k calls and about 85 M input tokens, at roughly $470–850 standard / $235–425 batch on Opus 5.5 (Q9).
  - If this exceeds the budget approved by the team, a **random subsample of instances, fixed in advance** (seed 20261202, stratified by task and positive/negative), is drawn.
  - **All** methods are then also reported on that same subsample.
- **Reported with results:** calls, input/output tokens, cost and latency.
- **API key** from `ANTHROPIC_API_KEY` only, never written to disk or logs.
- **Local cache:** every request/response is cached with model ID, timestamp, configuration, prompt SHA-256 and response SHA-256. Offline replay may use the Batch API.
- **Publication:** the cache may be published (CC-BY-4.0, Q11) with person IDs replaced by opaque hashes and no diagnosis column. If the team decides otherwise, only the hashes are published.
- **No API call on holdout data** before the protocol is frozen.

## 6. Conditional and excluded analyses

- **First-prompt anticipation** (Q7):
  - **Excluded for tasks 1–8**, which have no prompt events in the release.
  - For tasks 9–16 it is possible only as an exploratory secondary analysis: ~350 episodes, trajectories censored at the first prompt, and a label that reflects camera-informed experimenter judgment.
  - Whether to include it at all is a **team decision before any model training and before freeze**, made on label validity and feasibility, never on model performance.
  - Otherwise prompt channels remain excluded features and a documented limitation.
- **Robustness check** (final evaluation only, frozen model, frozen thresholds, no new models). Pre-specified perturbations:
  1. drop all item sensors (`I`, `SS`);
  2. drop door sensors (`D`);
  3. drop power and analog sensors (`P`, `A`);
  4. drop area motion (`MA`);
  5. randomly delete 10% and 30% of ambient events (seed 20261202).
- **2008 dataset (ADL, 15712834):** demo scene only. No experiment.
- **Not evaluated, and not claimed:**
  - personal-history learning;
  - consequence severity;
  - self-correction detection;
  - independent external validation.

  No labels will be invented for these.
- **No claims of:** clinical effectiveness, validated urgency, fall detection, or improved independence.

## 7. Provenance statement (to appear in any report)

| Source | Wording |
|---|---|
| Zenodo 15716889 title | "scripted complex activities with injected cognitive-related errors" |
| Zenodo 15716889 description | "In other cases, participants injected an error into the activity" |
| Das et al. 2016 (the README's citation) | older adults, "some of whom faced difficulties performing routine activities and thus committed errors"; errors noted by experimenters, then annotated |
| Linkage evidence (Phase 0) | 328/328 CE files are event-identical subsets of CA protocol sessions (24 tasks, diagnosis codes) |

The two descriptions differ. The title is not called erroneous without confirmation from the authors.

## 8. Exposure and holdout

- `data/splits/split_v0.csv` is unchanged.
- **Quarantine** (`data/splits/quarantine_v0.csv`, tier Q1) covers holdout persons whose **non-blank** label values or feature rows were displayed before the split. They are excluded from formal evaluation.

  | Person | Exposure |
  |---|---|
  | CA055 | task scores shown |
  | CA057 | sum score `0` shown |
  | CA116 | sum score `0` shown |
  | CA216 | 2 normal-class `cook` feature rows (CE P050) |

- **Holdout eligible counts:**
  - With Q1 excluded: **171 error-positive / 328 error-free** instances from 97 persons.
  - With Q1 and the blank-row persons excluded: 171 (blank-row persons add no positives).
- **Open exposure decision (blocker).** Before the split, Phase 0 also displayed directory listings: every `P###-Test*` filename and the first 3 files of each `normal/`/`abnormal/` folder. These reveal task-level folder membership for **74 holdout persons** (149 holdout person × task instances).

  | Treatment | Error-positive holdout instances left |
  |---|---:|
  | Q1 only | 171 |
  | Exclude exposed person × task instances | 71 |
  | Exclude whole persons | **15**, below the stop threshold of 40 |

  - Draft position: tier Q1 is the formal quarantine.
  - A pre-specified sensitivity analysis excludes the exposed instances, which leaves 71.
  - The team must confirm before freeze.

## 9. Freeze requirements (not executed)

The eventual tag must contain:
- this protocol;
- `split_v0.csv` and `quarantine_v0.csv`;
- all feature, training and evaluation code;
- every hyperparameter grid;
- the LLM prompt and configuration;
- the dev-calibrated thresholds;
- SHA-256 hashes of the input data.

Any post-freeze change is documented with date, reason and diff.

## 10. Decisions needed before freeze

1. Exposure treatment for the directory-listing exposure (§8).
2. First-prompt anticipation: include as exploratory on tasks 9–16, or exclude (§6).
3. Confirm the 10 s tick interval and s_max on dev.
4. LLM model and spend ceiling, after a live `/v1/models` call and a dev pilot.
5. Whether to publish the LLM cache.
6. Whether to request the error codebook from the dataset authors. It does not affect the primary endpoint.
