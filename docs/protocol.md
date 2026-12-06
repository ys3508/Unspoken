> **Public derivative** of `docs/protocol.md` (main:docs/protocol.md@9b9c741; original SHA-256 `0ce28db56efb87ef…`). Redactions: casas_participant_id x10; ce_participant_id x5. Wording and numbers are otherwise unchanged. The original is retained in the private research archive; see `RELEASE_MANIFEST.json`.

# Unspoken — Evaluation Protocol (protocol-v1)

Frozen at git tag `protocol-v1` (stage 1 of 2, §9). Changes after this tag are logged in `docs/protocol-changes.md` with date and reason. Evidence: `docs/data-audit.md` (Phase 0), `docs/open-questions.md` (Phase 1), `data/phase1/eligibility_counts_v1.json` (counts only), `data/phase1/protocol_v1_dev_stats.json` (dev only).

## 1. Research question

Can passive household sensors detect cognitive-related activity errors early, under a constrained caregiver alert budget?

| Aim | Question | Primary quantity |
|---|---|---|
| Effectiveness | How many annotated errors are found? | Sensitivity (post-onset detection) at the alert budget |
| Timeliness | How fast? | Delay from annotated onset, with the cumulative detection curve |
| Attention efficiency | How many extra alerts? | Unmatched alerts per 100 eligible error-free instances: fixed on dev, achieved on holdout |

Four concepts are kept separate and never interchanged:
1. **Annotated error**: a CE `error-N` code placed on a sensor event.
2. **Experimenter-issued prompt**: a logged audio/video cue triggered by an experimenter.
3. **Actual need for assistance**: not observed.
4. **Clinical urgency**: not observed and not inferred.

## 2. Data, population, labels

### 2.1 Data and units
- **Source:** CE (Zenodo 15716889) RawData, tasks 1–8.
- **Unit of analysis.** The **326 CE units are sessions**, each keyed by a canonical CA person ID.
  - The 328 CE files map to 326 CA sessions. For the two sessions present twice (P###/P### → CA###; P###/P### → CA###), the lower CE ID is kept.
  - Each CA ID has exactly one session. Distinct CA IDs are *assumed* to be distinct people; the release cannot verify this.
- **Splits and grouping.** "Participant" and "person" mean the CA ID. Splits, CV folds and bootstrap clusters are all by CA ID.

### 2.2 Population
- **Primary analysis:** diagnosis codes 1–7 and 10. **Codes 8–9 (younger adults) are excluded.**
- **Secondary analysis:** all participants.
- **Why younger adults never appear in `normal/`:**
  - The CE README defines `normal/` only as participants "who did not commit any error".
  - PUCK (Das et al.) describes its participants as volunteers aged 50 or older (healthy older adults, MCI or dementia), and Das et al. 2016 as community-dwelling older adults.
  - So the published error-free curation appears to cover older adults only. **This is our inference: neither document states it.** Including codes 8–9 would add positives with no matching negatives, which is why they are secondary.
- **Never model features:** diagnosis codes, participant identifiers and folder membership.

### 2.3 Prediction schedule
- **Ticks:** the first prediction is at **t = 10 s** after the annotated `N-start` event. Further predictions follow every 10 s.
- **Last tick:** the last tick ≤ annotated `N-end`. That end event is the **activity termination**.
- **Short activities:** an activity shorter than 10 s has no tick and is excluded.
- **What models see:** the evaluator uses task end only to stop predicting. Models never see it.
- **Same inputs everywhere:** every method uses the same ticks and the same inputs (§2.6).

### 2.4 Evaluable errors
- An **error instance** is one (code, session) pair. Its **onset** is the time of the first event marked with that code.
- **Experimenter onsets:** an onset marked on an experimenter event (e.g. `E002`) is kept as a **reference timestamp only**. Experimenter events are excluded from all model inputs.
- **Temporally evaluable:** an error instance is temporally evaluable if at least one tick lies at or after its onset and no later than termination, i.e. onset ≤ last tick.
  - Onsets in [0, 10) s are evaluable, because the tick at 10 s lies after them.
- **Ties:** a tick at exactly the onset time counts as post-onset.
- **Error-positive instance:** a bounded instance (both `N-start` and `N-end` present) with ≥ 1 temporally evaluable error instance.
  - Its **first onset** is the earliest evaluable onset. Non-evaluable errors are ignored for timing.
- **Non-evaluable errors only:** an instance whose errors are all non-evaluable is **excluded. It is never relabelled as error-free.**
- **Variants:**
  - **Primary:** all temporally evaluable errors.
  - **Sensitivity (a):** also drop error instances whose onset falls on an experimenter event.
  - **Sensitivity (b):** also drop error instances with onset before the first tick (onset < 10 s).
  - In both variants, instances left with no qualifying error are excluded. The first onset is recomputed.

### 2.5 Error-free instances
- An **error-free instance** is a bounded instance with **no error code** that is also **listed in `Data_IndividualActivities/<act>/normal/`**.
- An instance in neither folder with no code is never a negative. Neither is any record outside CE.
- Any alert on an error-free instance is an **"unmatched alert"**. We never call it a false positive, because annotation completeness is unknown.

### 2.6 Information at prediction time t

| Allowed | Never allowed |
|---|---|
| Task identity (1–8) | Task end, total duration, final event count, fractions of duration |
| Elapsed time t (except in ablation M4) | Step labels, start/end/incomplete tokens, error codes |
| Ambient events with timestamp in [0, t]: M, MA, D, I, SS, A, P, T, LS, L, LL, F, R | Experimenter `E*`, prompt channels `Kitchen`/`LivingRoom`, BAT, `system`, `unknown` |
| | Events after t; folder membership; CA scores; diagnosis; participant ID |

- **Training-fold statistics only:** cross-participant references (sensor vocabulary, per-task duration distributions, normalisers, novelty references) are fit on training-fold participants only.
- **Timestamp order:** "at or before t" means timestamp ≤ t, regardless of file order.

### 2.7 Matching: one alert per activity
- **One alert at most.** An activity yields at most one alert, at the first tick whose score is ≥ threshold. Monitoring of that activity then stops.
- **Outcomes for an error-positive instance:**
  - **Early alert:** alert tick < first onset. We never call it a false positive.
  - **Post-onset detection:** first onset ≤ alert tick ≤ last tick.
  - **Missed:** no alert.
- **Primary success:** only post-onset detection counts as success.
- **Error-free instances:** any alert is an unmatched alert.

## 3. Eligible counts (after all population and eligibility rules)

Counts are aggregates only. No holdout record was displayed to produce them.

### 3.1 Holdout exposure and the two analyses
- **Option A, primary.** Holdout without tier-Q1 quarantine: the persons whose label values or feature rows were displayed before the split (`data/splits/quarantine_v0.csv`).
- **Option B, prespecified sensitivity analysis.** Option A minus every holdout instance whose own folder label was revealed by a pre-split directory listing.
  - The audit covers **both** the error listings (every `P###-Test*` file name, the first three files of each `abnormal/`) **and** the `normal/` listings (the first three files of each `normal/`).
  - 145 Option-A holdout instances were label-exposed. **No exposed instance is an eligible holdout negative**: the `normal/` head-3 files all belong to dev or quarantined persons. B therefore removes positives (and instances in neither folder) only.
  - **B is not a random subset.** It is selected by file-name order and by which activities had TestData listings, and it has no positives in tasks 3, 5 and 8.
- **Disclosure.** Before the split, directory listings exposed task-level folder labels for many holdout persons, along with a few scores and feature rows. **The primary holdout is therefore not completely blind.** Option A removes the persons whose scores or rows were shown. It does not remove label exposure through listings; B quantifies that.
- **Quarantine reconciliation.** Tier Q1 holds 4 CA IDs. CA### (task scores shown) and CA### (two `cook` feature rows via CE P###) have CE sessions. CA### and CA### (sum score 0 shown) are CA-only and have no CE session. This is why CE shows 2 quarantined persons while CA shows 4.

### 3.2 Counts, primary population (codes 8–9 excluded), primary variant

| Set | Positives | Negatives | Persons |
|---|---:|---:|---:|
| Dev | 323 | 770 | 183 |
| Holdout A (primary) | **133** | **327** | 74 |
| Holdout B (sensitivity) | 43 | 327 | 74 |
| Quarantine (not evaluated) | 3 | 9 | 2 |

**Stop rule:** at least 40 primary holdout positives are required. **There are 133, so the rule is passed.**

**By task, tasks 1–8, as positives / negatives:**

| Set | 1 sweep | 2 meds | 3 card | 4 dvd | 5 plants | 6 phone | 7 cook | 8 outfit |
|---|---|---|---|---|---|---|---|---|
| Dev | 49/99 | 35/100 | 33/105 | 50/90 | 8/164 | 26/99 | 64/36 | 58/77 |
| Holdout A | 16/42 | 9/53 | 13/48 | 26/31 | 3/69 | 13/40 | 31/10 | 22/34 |
| Holdout B | 12/42 | 7/53 | 0/48 | 4/31 | 0/69 | 13/40 | 7/10 | 0/34 |

**By diagnosis code, as positives / negatives:**

| Set | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 10 |
|---|---|---|---|---|---|---|---|---|
| Dev | 52/11 | 67/121 | 21/117 | 79/278 | 58/102 | 19/56 | 27/80 | 0/5 |
| Holdout A | 4/0 | 36/60 | 12/52 | 40/111 | 23/49 | 0/15 | 18/40 | 0/0 |
| Holdout B | 1/0 | 11/60 | 2/52 | 12/111 | 9/49 | 0/15 | 8/40 | 0/0 |

### 3.3 Variants and secondary population (positives / negatives / persons)

| Set | Primary | (a) no experimenter onsets | (b) no onsets < 10 s | All participants (primary variant) |
|---|---|---|---|---|
| Dev | 323/770/183 | 311/770/183 | 308/770/183 | 361/770/204 |
| Holdout A | 133/327/74 | 118/327/74 | 120/327/74 | 163/327/85 |
| Holdout B | 43/327/74 | 40/327/74 | 32/327/74 | 67/327/85 |

### 3.4 Exclusion accounting, primary population, primary variant (bounded instances)

| Reason | Dev | Holdout A |
|---|---:|---:|
| Diagnosis code 8–9 (population) | 340 | 150 |
| No code and not in `normal/` | 314 | 134 |
| Only non-evaluable errors (onset after last tick) | 25 | 5 |
| Shorter than first tick (< 10 s) | 1 | 2 |

**How the variants change the positive denominators:**
- Variant (a) removes 12 dev and 15 holdout-A positives.
- Variant (b) removes 15 dev and 13 holdout-A positives.
- Population codes 8–9 remove 38 dev and 30 holdout-A positives (primary vs all participants).

**Dev error instances in the primary population** (518 in total):
- 39 have onsets on experimenter events;
- 39 have onsets < 10 s;
- 49 have onsets after the last tick (non-evaluable);
- none has an onset before the task start.

## 4. Metrics

**Primary endpoint.** Sensitivity is the share of eligible error-positive instances with a post-onset detection. It is measured at **10 unmatched alerts per 100 eligible error-free instances**.
- **Secondary budgets:** 5 and 20 per 100.
- **Status of the budgets:** these are experimental settings, not validated caregiver preferences.

**Threshold calibration.** An error-free instance alerts if and only if its maximum tick score ≥ threshold. The threshold is the lowest one whose unmatched-alert rate is ≤ the budget, computed on **out-of-fold scores of error-free training instances**:
- **In dev CV:** inner participant-grouped CV inside each outer training part (§5.3).
- **For the final model:** dev 5-fold out-of-fold scores.

The holdout is never recalibrated. The rate achieved on the holdout is reported next to every sensitivity.

**Reported for each method and budget:**
1. Sensitivity, early-alert share and missed share. The three sum to 1.
2. Unmatched alerts per 100, as target vs achieved, and per monitored hour.
3. Delay from first onset to the alert, among post-onset detections: median and IQR.
4. **Cumulative detection curve** F(s) for s in [0, s_max]. **s_max = 558 s**, the dev 95th percentile of (end − first onset).
   - Missed and early-alert instances stay in the denominator. Running out of observation counts as failure, not censoring.
5. Results by task, shown only where the subgroup minimum is met.
6. Tick-level precision, recall and F1. These are labelled comparability-limited.

**Uncertainty.**
- **Confidence intervals:** participant-clustered bootstrap, 2,000 resamples of persons, percentile 95% CI, seed 20261202. The threshold is held fixed.
- **Paired comparisons:** the same resampled persons are used for both methods, and the CI is on the difference.

**Subgroups.** A subgroup is reported only if it has ≥ 20 positives, ≥ 20 negatives and ≥ 10 persons. Otherwise only counts are shown.

## 5. Methods and model selection

### 5.1 Methods
All methods use the same 10 s ticks (§2.3) and the strictly causal inputs of §2.6. No deep learning.

| ID | Method | Inputs |
|---|---|---|
| **M0** | Per-task elapsed-time threshold | Score = training-fold empirical CDF of error-free durations for that task, evaluated at t |
| **M1** | Gradient-boosted trees (GBT), time only | Task one-hot, t |
| **M2** | GBT + causal event statistics | M1 + event count ≤ t, distinct sensors, time since last event, events in the last 30 s and 60 s, counts per sensor-type prefix |
| **M3** | GBT + sensor-sequence features | M2 + per-sensor-ID counts (training-fold vocabulary), last three sensor IDs, distinct transitions, novelty (events and sensors unseen in that task's training error-free instances) |
| **M4** | Ablation of M3 without explicit elapsed time | M3 minus t. Counts and rates still grow with time, so duration remains partly encoded. |
| **OC** | One-class SVM after Das et al. 2016 | Per-task RBF one-class SVM on the standardised M3 feature vector of training error-free ticks. Score = rank of −decision value against the training error-free score distribution. |

**GBT tick labels:**
- error-free instances → 0;
- positive instances → 1 for ticks ≥ first onset;
- pre-onset ticks of positive instances are excluded from training.

**Training population:** the primary population, codes 1–7 and 10.

**OC differs from Das et al. 2016 in these ways:**
1. tick-level aggregate features instead of per-event features;
2. one model per task, all 8 tasks (Das used 4);
3. participant-grouped CV;
4. budget-calibrated threshold instead of best F1 on a mixed validation set;
5. leakage channels (experimenter and prompt) removed;
6. instance-level outcomes with one alert per activity;
7. no Poisson or support probability features.

### 5.2 Hyperparameter configurations (prespecified, complete)
- **GBT** (scikit-learn `HistGradientBoostingClassifier`):
  - C1: learning rate 0.05, 200 iterations, 15 leaves;
  - C2: 0.1, 100, 31;
  - C3: 0.05, 300, 7, with L2 = 1.0.
  - All three use minimum leaf 20 and random_state 20261202.
- **OC:** nu ∈ {0.05, 0.10, 0.20}, gamma = "scale".
- **M0:** no hyperparameters.

### 5.3 Cross-validation (dev only)
- **Outer folds:** 5 folds grouped by participant over all dev persons, stratified by diagnosis code, seed 20261202.
- **Fold isolation:** within each fold, the vocabulary, normalisers, duration references, novelty references, model fitting and thresholds all come from the training part. No validation participant contributes to any reference.
- **Inner thresholds:** 4-fold grouped CV inside each training part produces inner out-of-fold scores for training error-free instances. The budget threshold is set on these scores and applied unchanged to the outer validation part.
- **Saved predictions:** out-of-fold tick scores and alert times are saved for every dev instance (all participants), so the secondary population and variants (a) and (b) are evaluated from the same predictions.

### 5.4 Selection rules
- **Configuration:** for each method, the configuration with the best dev out-of-fold sensitivity at 10/100. All configurations are reported, and the selection optimism is disclosed.
- **Main comparison:** M2 vs M1 and M3 vs M1, using paired participant-clustered CIs.
- **Final model at `evaluation-v1`:** chosen from {M0, M1, M2, M3} by dev out-of-fold sensitivity at 10/100.
  - The simpler model is preferred unless the paired 95% CI of the difference excludes 0. Simplicity order: M0 < M1 < M2 < M3.
  - M4 and OC are comparators only. The holdout reports all methods.

## 6. LLM baseline (design only; status: **incomplete**)

No API call has been made. **No budget has been authorised, so the LLM baseline is recorded as incomplete.**

### 6.1 Two separate experiments
1. **Online (comparable to the other methods).**
   - **Subset:** a paired subset of the primary holdout-A instances, drawn by `evaluate_final.py` at `evaluation-v1` **before any call**. Seed 20261202, stratified by task × label, sized to the authorised budget (§6.3).
   - **Same setup:** the same prefixes (ambient events ≤ t, §2.6) and the same tick schedule as every other method.
   - **Reporting:** **all** methods are also reported on this subset.
2. **Offline full-sequence judgement.**
   - **Calls:** one call per instance with the whole ambient sequence, answering whether an error occurred.
   - **Separation:** this is a separate experiment and is **never compared directly with online results**, because it sees the future.

### 6.2 Models and pricing
Source: the public Anthropic documentation (claude-api reference, cached 2026-11-03), **not verified live**: no key, so `GET /v1/models` was not called.

| Model | Input $/MTok | Output $/MTok | Note |
|---|---:|---:|---|
| `claude-haiku-5-5` | 0.10 | 0.50 | |
| `claude-opus-5-5` | 4.00 | 20.00 | Thinking cannot be disabled; effort is set to `low` |

The Batch API halves both prices.

### 6.3 Budget table
**Assumptions (dev measurements):**
- 23.8 ticks per eligible instance;
- 262 prefix tokens per call (characters / 3), plus about 350 fixed prompt tokens;
- output of about 10 tokens (Haiku) and about 200 tokens (Opus, thinking included).

| Total budget | Haiku 5.5, standard | Opus 5.5, standard | Opus 5.5, batch |
|---|---|---|---|
| USD 10 | full holdout A, 460 instances, ≈ 11k calls, ≈ 6.7 M input tokens, ≈ $0.73 | 65 instances, ≈ 1.6k calls, 0.95 M input / 0.31 M output tokens | 130 instances |
| USD 25 | full holdout A plus full dev development runs | 162 instances, ≈ 3.9k calls, 2.4 M / 0.77 M tokens | 325 instances |
| USD 50 | as above | 325 instances, ≈ 7.7k calls, 4.8 M / 1.6 M tokens | 460 instances (full A) |
| USD 150 | as above | 460 instances (full A, ≈ $71) + dev pilot | full A + offline + dev |

**Offline full-sequence cost:** about $0.0001 per instance (Haiku) or $0.009 per instance (Opus). The offline experiment is negligible at every budget.

### 6.4 Key handling and data rules
- **Key source:** scripts read `UNSPOKEN_ANTHROPIC_KEY` from a git-ignored `.env` (`scripts/llm_baseline.py`). The key is never printed or logged.
- **Budget guard:** `scripts/llm_baseline.py` refuses to call unless an authorised budget is set.
- **Holdout records** are never sent during development. Prompt development uses dev instances only, and only after a budget is authorised.
- **Cache:** each request is cached with model ID, configuration, prompt SHA-256 and response SHA-256.
  - **If published:** person IDs are replaced by salted hashes, there is no diagnosis column, and the release carries CC BY 4.0 attribution to the CASAS datasets.

## 7. Excluded and future work
- **Prompt anticipation (future work, not implemented).**
  - Prompt channels stay excluded inputs.
  - Tasks 1–8 contain no prompt events. Tasks 9–16 contain about 350 experimenter-triggered prompt episodes, graded by camera-informed experimenter judgment (Seelye et al. 2013).
  - Anticipating the first prompt from preceding ambient sensors is a distinct question: its label reflects an experimenter's decision to help, not an annotated error. It would need its own protocol, with censoring at the first prompt and its own negatives. We do not pursue it here.
- **Robustness at final evaluation** (frozen model, frozen thresholds):
  - drop I/SS;
  - drop D;
  - drop P/A;
  - drop MA;
  - delete 10% or 30% of ambient events at random (seed 20261202).
- **Not claimed:**
  - clinical effectiveness;
  - urgency;
  - need for assistance;
  - personal-history learning;
  - self-correction;
  - external validation.

## 8. Holdout lock
- **Single access point.** `scripts/unspoken_data.py` is the only modelling data loader.
- **Guard.** `load_instances("holdout")` raises `HoldoutAccessError` before any holdout file is read, unless all three conditions hold:
  1. `authorize_holdout=True` is passed;
  2. the caller is `scripts/evaluate_final.py`;
  3. git HEAD is exactly at tag `evaluation-v1`.
- **Tests:** `tests/test_holdout_lock.py`.
- **Counts-only helper.** `eligibility_counts()` returns integer aggregates only. It produced §3.

## 9. Two-stage freeze
- **`protocol-v1` (this tag) fixes:**
  - the research question;
  - data scope, population and eligibility;
  - exposure handling;
  - metrics and budgets;
  - the rules of §§2–8;
  - methods, hyperparameter configurations and model-selection criteria.
- **`evaluation-v1` (later) fixes:**
  - the final model and its configuration;
  - the feature pipeline code;
  - dev-calibrated thresholds;
  - `requirements.txt` dependencies;
  - `scripts/evaluate_final.py` and the evaluation code;
  - SHA-256 hashes of the input data;
  - the LLM configuration, if a budget is authorised.
- **Change log:** every protocol change after `protocol-v1` goes in `docs/protocol-changes.md`, with date and reason.

## 10. Pre-freeze decisions

| # | Decision | Status / default applied | Changes endpoint, population or holdout? |
|---|---|---|---|
| 1 | Exposure treatment | Option A primary, Option B sensitivity (§3.1) | Settled by the team |
| 2 | Prompt anticipation | Future work only (§7) | Settled by the team |
| 3 | Tick interval and s_max | **Default: 10 s; s_max = 558 s (dev p95)** | No |
| 4 | LLM model and spend | **Default: no budget authorised → baseline incomplete.** Design: Haiku 5.5 online on full holdout A when ≥ USD 10 is authorised; Opus 5.5 on the paired subset as budget allows | No (LLM is not selectable as the final model) |
| 5 | Publish the LLM cache | **Default: publish if the experiment runs**, with hashed IDs, no diagnosis, CC BY 4.0 | No |
| 6 | Request the error codebook | **Default: request it from the dataset authors.** It informs interpretation only | No |

None of the defaults changes the primary endpoint, the population or the holdout, so the protocol is tagged.

## 11. Provenance statement (to appear in any report)

| Source | Wording |
|---|---|
| Zenodo 15716889 title | "scripted complex activities with injected cognitive-related errors" |
| Zenodo 15716889 description | "In other cases, participants injected an error into the activity" |
| Das et al. 2016 | older adults "some of whom faced difficulties performing routine activities and thus committed errors" |
| Linkage evidence (Phase 0) | 328/328 CE files are event-identical subsets of CA sessions |

The two descriptions differ, and the title is not called erroneous without confirmation from the authors.

## Appendix: changes from the draft (before the tag)
- **Renumbering:** methods are now M0–M4/OC. The LLM is moved to §6 and is not selectable.
- **First tick:** t = 10 s instead of 0.
- **New rules:** evaluability rules and sensitivity variants (a) and (b).
- **Population:** codes 8–9 are excluded from the primary analysis.
- **Option B** now also audits the `normal/` listings.
- **Quarantine reconciliation corrected:** CA### and CA### are in CE; CA### and CA### are CA-only.
- **LLM key variable:** `UNSPOKEN_ANTHROPIC_KEY` from `.env`, replacing `ANTHROPIC_API_KEY`.
