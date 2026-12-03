# Protocol amendment 4 — Phase 2e: Study B (anticipating experimenter-issued assistance) and freeze preparation

Adds to protocol-v1 and amendments 1–3. Nothing is overwritten.

**Status and timing.**
- Written 2026-12-03, after the Phase 2d development results and before any Study B model was fitted.
- Committed before any Phase 2e fitting.
- No holdout evaluation has taken place.

**From this amendment on, no holdout record is accessed in any form, including aggregate counts.** The only exception is `scripts/evaluate_final.py`, run once at tag `evaluation-v1`.

**Study A is unchanged:**
- the tasks 1–8 online error-detection study;
- its endpoint, population, holdout definitions;
- calibration A2.a;
- the selection rule.

**Reverses protocol-v1 §7 and §10 decision 2 (prompt anticipation as future work only).** The project owner asked for it in the Phase 2e brief. Study B is a separate study with its own endpoint. It is not a secondary analysis of Study A.

---

## A4.a Disclosure: Phase 2d access to holdout records of CA tasks 9–16

**What happened.** Phase 2d Part B (`scripts/phase2d_partB.py`, function `holdout_counts()`, commit `38c0651`) opened and parsed the CA session files of holdout participants.
- **Which participants:** the 116 holdout CA participants listed in `data/splits/split_v0.csv`, minus Q1 quarantine persons. Files under 1,000 bytes were counted as "no data" and not parsed. 106 had sensor data.
- **Which files:** `data/extracted/zenodo_15717153/.../data/<id>.txt`, the cognitive-assessment session recordings.
- **Which fields were read:** every line was parsed into time, sensor name, message and annotation tokens. In memory this included:
  - ambient sensor events;
  - experimenter markers;
  - the prompt-system media events;
  - task boundary tokens for every task in the file, tasks 1–8 included.
- **What the function used:**
  - the boundary tokens of tasks 9–16;
  - the prompt-system events, whose filenames were decoded into task, step and level.
- **Prompt labels and their distribution were computed**, as aggregates only:
  - activities with and without a prompt;
  - prompts by level (86 / 30 / 7);
  - prompting episodes;
  - episodes starting at level 1 and escalating;
  - missing boundary tokens;
  - sessions with prompt-system events;
  - unprompted activities in those sessions.
- **What was returned:** only the integers listed in `data/phase2d/partB_audit.json` → `holdout_counts_only`. No participant-level value, time, feature or score was produced, stored or printed.
- **No Study A data was touched:**
  - no file of the Study A error corpus (CE RawData) was opened for a holdout person;
  - the development CA files contain no error annotations (0 of 242 files contain an error token);
  - the holdout files were not re-opened to check this.

**Did any of it enter a design decision? Yes, at the level of feasibility, and only there.**
- **Escalation prediction:** the holdout counts (81 level-1 episodes, 20 escalating) supported the Phase 2d verdict that escalation prediction is "not confirmable on this holdout". That is one reason Study B uses the first prompt and not escalation.
- **Expected precision:** the holdout counts (74 prompted, 405 unprompted in prompt-system sessions) were used to state the expected holdout CI width for experiment (a).
- **What did not use holdout data:** every Study B definition, threshold, horizon, feature, method and selection rule in this amendment. The 30-second horizon and the 10-second tick come from the Phase 2e brief. The session and task coverage rules below were checked on development files only.

**Effect on the tasks 1–8 evaluation: none identifiable.**
- The holdout CA files hold the same sessions' recordings, including tasks 1–8 ambient events and boundary tokens.
- They were held in memory during parsing but not used, summarised or inspected.
- No Study A label exists in them, as far as the development files show.
- No Study A model, threshold or rule was changed after that access.

**Why it happened.** The Phase 2d brief asked for "holdout counts only" while its rules said "no holdout record access". The instruction itself conflicted with the access rule. `holdout_counts()` followed the counts-only instruction, by analogy with the protocol-v1 `eligibility_counts()` helper. The Phase 2d log row in `docs/protocol-changes.md` records "Holdout touched? No". That is wrong for Part B. A correcting row is appended; the original row is left as it was.

**How it is described from now on.** The holdout of CA tasks 9–16 is described as **"aggregate feasibility check performed, not used for model fitting"**. It is never described as uninspected.

**Guard added.**
- `phase2d_partB.holdout_counts()` now calls the holdout lock and refuses to run outside `evaluate_final.py` at `evaluation-v1`. Its Phase 2d output is preserved.
- The new CA loader for Study B (`unspoken_data.load_ca_activities`) uses the same lock as `load_instances`.

## A4.b Status of Phase 2d

- **Phase 2d outcomes stand as reported** in `docs/phase2d-report.md`, including the failed rules:
  - the Part D left-on rule detected 0 of 20;
  - M6 was worse than M1;
  - O1 added nothing beyond M5 or task + duration.
- **Escalation prediction is future work.** It is not part of Study B and is not evaluated on the holdout.
- **O1 and M6 are development-only analyses.**
  - They are not part of the frozen evaluation, and are not evaluated on the holdout.
  - O1 cannot be computed online anyway: step annotations are not available causally.

---

## A4.c Study B — frozen before fitting

### B1. Reference outcome and cohort

**Data.** CA (Zenodo 15717153) session files, tasks 9–16 (the cued tasks).
- **Development:** development participants only, through `unspoken_data.load_ca_activities("dev")`.
- **Holdout:** only through `evaluate_final.py` at `evaluation-v1`.

**Prompt events (decoding inferred, not documented).** A prompt-system media event is a line whose sensor is `Kitchen` or `LivingRoom` and whose message plays a file under `AudioCues/` or `MPEGII/`. The code layout below was inferred from co-occurrence with annotated task windows (Phase 2d Part B). **The release does not document it.**

| Position | Meaning |
|---|---|
| 1 | room letter (K or L) |
| 2 | cued-task index (task − 8) |
| 3 | step |
| 4 | level |
| 5 | variant |

**Valid prompt.** A prompt-system media event that meets all of these:
- inside the activity window [start, end];
- its code matches `[KL]\d\d\d\d`;
- its task digit equals task − 8;
- its level is 1, 2 or 3.

**Excluded from the label:**

| Event | Treatment |
|---|---|
| Prompt-system media events outside every valid task window (playback checks and sequences between tasks) | Never assigned to any activity |
| Scheduled demonstrations and ambiguous filenames inside a window (`L1`/`L2`/`L3` videos, `K101`/`L101`, codes of another task, undecodable codes) | See ambiguous activity, below |
| `<do>idle</do>` lines | Not prompts; ignored |
| `E0xx` instruction and assistance markers | Experimenter markers; never labels, never features |

**Reference outcome.** The time p of the first valid prompt, in seconds after the annotated task start.
- **Prompted activity:** has at least one valid prompt.
- **Unprompted activity:** has no prompt-system media event inside its window. An unprompted activity means **"no recorded assistance"**, not "no need".
- **Ambiguous activity (excluded, counted):** an ambiguous in-window media event occurs at or before p, or occurs in an activity with no valid prompt.

**Session rule.** A session is used only if its file is at least 1,000 bytes and contains at least one prompt-system event (sensor `Kitchen` or `LivingRoom`, any message) anywhere. Sessions without one are excluded and counted, because "no system" cannot be told from "no prompt needed".

**Task-level coverage check, applied before modelling.** The system logs nothing while idle, so coverage cannot be confirmed per activity.
- **Rule:** a task is kept only if at least 5 distinct development sessions that pass the session rule contain a valid first prompt for that task, after all activity exclusions.
- **If a task fails,** it is dropped from Study B on development and holdout alike.
- **Reported descriptively:** the per-task prompted share among included sessions, and the position in the session's task order of prompted activities. A system switched off part-way through sessions would show prompts concentrated in early tasks.

**Activity inclusion.**
- **Boundary tokens:** exactly one `k-start` and one `k-end` token for the task, with end > start. Missing or repeated tokens → excluded.
- **Population:** primary population as Study A, diagnosis codes 1–7 and 10; codes 8–9 excluded.
  - Holdout Q1 quarantine persons are excluded, as in Study A.
  - Q0 and Q2 holdout persons are included: their exposure concerned tasks 1–8 listings and score rows only.
- **Duration:** at least 10 s (the first tick). Shorter → excluded.
- **Every exclusion is counted by reason.**

### B2. Prediction task

**Ticks.** t = 10, 20, 30, … s after task start, while t ≤ end. For prompted activities, also t < p. Prediction stops at the first prompt or at task end.

**Tick label.** y(t) = 1 if p ∈ (t, t + 30], else 0.

**Incomplete windows at task end.**
- In an unprompted activity, a tick whose 30-s window runs past task end is labelled 0, because no prompt can follow in this activity. It is kept, and the number of such ticks is reported.
- A prompted activity cannot have such a tick, since p ≤ end.

**Prompted activities with p ≤ 10 s.** They have no tick, stay in the denominator, and count as missed. Reported.

**Features: ambient sensor events only, with timestamp in [start, t].** Ambient means the sensor-type prefixes of Study A (`unspoken_data.AMBIENT_PREFIX`).

**Never features:**
- prompt-system events;
- `E0xx` experimenter markers;
- any non-ambient sensor;
- step and activity annotation tokens other than the task start used as time zero;
- diagnosis;
- participant or session identifiers;
- task end or duration;
- anything after t.

### B3. Methods

One model family: scikit-learn `HistGradientBoostingClassifier`, one fixed configuration, **C3**.
- C3 settings: learning rate 0.05, 300 iterations, 7 leaves, L2 = 1.0, minimum leaf 20, random_state 20261202.
- C3 is chosen a priori as the most regularised Study A configuration, because positive ticks are rare.
- There is no configuration selection.

| ID | Inputs |
|---|---|
| **P0** | Task-specific prompt hazard: the share of training ticks of that task with y = 1. Constant within a task. No model. |
| **P1** | GBT: task (categorical), elapsed time t |
| **P2** | P1 + causal event statistics, identical to Study A's M2 block (`phase2_cv.STAT_NAMES`): events so far, distinct sensors, time since last event (−1 before the first event), events in the last 30 s and 60 s, distinct transitions, counts per sensor-type prefix |
| **P3** | P2 + three groups of reference-based features, described below |

**P3's added features:**
- **The 8 expected-event and repetition features of A2.b** (`m5_features`): overdue expected sensors, maximum overdue ratio, rare sensors fired, flexible-order violations, repetition count and excess, time since the last expected-sensor event, number of expected sensors.
  - Their per-task references come from the **unprompted training activities**, with the A2.b constants.
  - A task with fewer than 10 unprompted training activities gets missing values.
- **Last three sensor IDs**, categorical. The vocabulary is sensors present in at least 20 training activities, capped at 250, with codes for "other" and "none".
- **Novelty:** events, and distinct sensors, unseen in that task's unprompted training activities.

**Training ticks.** All ticks of the training activities, with labels y(t).

**Cross-validation and calibration: Study A's A2.a, unchanged in form.**
- **Outer folds:** 5 folds grouped by participant, stratified by diagnosis code, seed 20261202.
- **Inner folds:** 4, seed 20261202 + 1 + f.
- **Inner model k:**
  - its reference is the per-activity maxima of its own tick scores on the **unprompted** activities of inner fold k;
  - its thresholds come from the existing rule: the lowest threshold whose rate on the reference is ≤ b/100.
- **Scoring:** each outer-validation participant is scored by one inner model, k = SHA-256("20261202|" + person) mod 4.
- **Ranking scale:** r = the rank of the score among that model's reference, with the monotone linear extension above the maximum.
- **P0 goes through the same procedure.** Its activity maximum is constant within a task, so ties make its achieved burden coarse. That is reported, not corrected.

**Final holdout scoring.** As A2.a: the five outer-fold models of each method, each with the out-of-fold reference of its own outer-validation unprompted activities. A holdout participant is scored by fold model SHA-256("20261202|" + person) mod 5. No refit.

### B4. Primary endpoint and selection

**Activity-level outcomes.** There is one alert per activity, at the first tick with score ≥ threshold.

| Activity | Outcome | Condition |
|---|---|---|
| Prompted | **Hit** | p − 30 ≤ a < p |
| Prompted | **Early alert** | a < p − 30 |
| Prompted | **Missed** | no alert before p |
| Unprompted | **Unmatched alert** | any alert |

**Primary endpoint:** anticipation sensitivity (hits / prompted activities) at the threshold calibrated to **10 unmatched alerts per 100 unprompted activities**. It is always shown with the achieved unmatched alerts per 100.

**Selection rule (as Study A).**
1. Take the method with the best development out-of-fold sensitivity at 10/100.
2. Compare it with each simpler method (simplicity order P0 < P1 < P2 < P3) by paired participant-clustered bootstrap: 2,000 resamples, seed 20261202, percentile 95% CI of the sensitivity difference.
3. If the CI includes 0 for any simpler method, "the intervals overlap", and the **simplest** such method is selected.

### B5. Also reported (development now; holdout later by `evaluate_final.py`)

**At budgets 5 and 20:** the same endpoint and burden.

**Lead time** (p − a for hits):
- median and IQR;
- sensitivity requiring lead ≥ 5 s and ≥ 10 s.

**Descriptive only:**
- hits within 60 s and within 120 s (p − 60 ≤ a < p; p − 120 ≤ a < p);
- the early-alert share, early alerts outside the 30-s horizon and their lead;
- the missed share.

**Tick-level AUROC and AUPRC.**
- The unit is one tick; the label is y(t); pooled over all out-of-fold ticks, on the r scale.
- Participant-clustered CIs.

**Paired participant-clustered CIs** for P2 − P1 and P3 − P1, on sensitivity at 10/100 and on tick AUROC.

**By task and by diagnosis group** (codes 1–2 vs others, as A1.d): descriptive. Protocol-v1's subgroup minimum applies: at least 20 prompted, 20 unprompted and 10 persons; below that, counts only.

**Every eligible unprompted activity is in the evaluation.**

### B6. Control analyses (same scores, no new model; r scale)

**(a) Time-matched.**
- **Case score:** for each prompted activity with at least one tick, t* is the last tick before p, and the case score is r(t*).
- **Controls:** unprompted activities of the same task, from other participants, that have a tick at t* (end ≥ t*), scored at their own tick t*.
- **AUROC** is taken over all case–control pairs, with ties counted as 0.5.
- **CI:** participant-clustered bootstrap, resampling persons and recomputing pairs.
- Reported for P2 and P3. P0 and P1 give exactly 0.5 by construction (same task, same t), and this is stated.

**(b) Within activity.**
- Compare r(t*) with r(t* − 60) in the same activity. Requires t* − 60 ≥ 10 s; shorter activities are excluded and counted.
- **Measure:** the share of activities where the later score is higher, with ties counted as 0.5. Chance is 0.5.
- **CI:** participant-clustered bootstrap.

### B7. Interpretation and wording

**Ambient-sensor value beyond task and time:**
- the B4 paired comparison P2/P3 − P1;
- the time-matched AUROC, B6(a).

**Feature importance.** Permutation importance of the P2 and P3 outer-fold models on their own outer-validation ticks (5 repeats, seed 20261202; measure: drop in tick AUROC). Summarised in plain sentences.

**Typical failures:** described from out-of-fold outcomes by task and timing.

**Never claimed:**
- clinical need;
- replacement of a human observer;
- any causal effect of prompting.

**Always stated:** the experimenter observed by video; the sensors do not.

### B8. Fixed before fitting, recorded here

- The tick (10 s) and horizon (30 s) come from the brief.
- C3 is the only configuration.
- No feature is added after the first fit.
- If a step fails mechanically, it is fixed and the fix is logged. No definition changes.

---

## A4.d Part 2 (freeze preparation): handled in the freeze log

The Study A freeze decisions, final artefacts, `evaluate_final.py` and the authorisation checklist are recorded in `docs/freeze-log.md` and `docs/final-evaluation-checklist.md`. They are written in Phase 2e Part 2, after Study B's development results. None of them changes a Study B definition above.
