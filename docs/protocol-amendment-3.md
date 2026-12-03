# Protocol amendment 3 — Phase 2d development-only exploration (adds; nothing is overwritten)

**Status.** Written 2026-12-03, after the Phase 2c results and **before any model of this amendment was fitted**. Logged in `docs/protocol-changes.md`.

**Context.**
- Amendment 2 called Phase 2c "the last modelling round". The project owner chose to continue with this exploration.
- **The holdout is still untouched.**

**Unchanged:**
- the primary endpoint;
- the population;
- the holdout definitions;
- the calibration (A2.a);
- the selection rule.

The original online error-detection study stays as frozen in protocol-v1 and amendments 1–2.

**Status of each part:**
- **Part A** is an *additional-information experiment* using human step annotations. It is not a deployable method, not a mathematical ceiling, and not the expected benefit of installing any physical sensor.
- **Part B** trains nothing.
- **Part C** (M6) is deployable in principle but is reported only. It is not eligible for selection.
- **Part D** reverses the earlier decision "no experiment on the 2008 dataset", **for Part D only**.

**Pre-fitting inspection.** The following were done before this amendment was written. All are inspections, not fits:
- the step-annotation audit (`scripts/phase2d_oracle_audit.py`, `data/phase2d/oracle_audit.json`);
- the session-order check;
- appliance-sensor value distributions in **normal (error-free) 2008 runs only**.

No error-run 2008 file was opened before this amendment.

## A3.A Part A — information levels on tasks 1–8

**Oracle validity (from the audit).**
- **Where labels exist.** Step labels are tokens `<task>.<step>` attached to individual **ambient sensor events**. 0 labels sit on non-ambient events; 96.8% of development activities carry at least one own-task step label.
- **Steps without sensor events cannot be labelled.** For example, Card steps 2–8 are labelled in at most 3% of activities.
- **Timing.** Label timestamps are the sensor events' machine timestamps. The start of the human action may precede its first labelled event.
- **How labels were assigned is undocumented.** It is not stated whether labelling was contemporaneous or retrospective. The labels were produced in the same files and pass as the error annotations, so **annotators were not blind to error status**.
- **Leakage screen.** No step ID occurs only in error runs. There is one undocumented ID, 7.10, with one occurrence.
  - Absence of step labels is far more common in error runs; for example, Sweep steps 5–7 are present in 96–97% of error-free runs and 59–63% of error-positive runs. That is consistent with omission errors, which the oracle is meant to expose.
  - It is also a validity threat, because labelling may differ in runs the annotator knew contained an error.
- **Decision.**
  - Labels do not leak the outcome directly (no outcome-specific token), so Part A proceeds.
  - Labels **cannot support a causal online oracle**: they may have been assigned with hindsight, by annotators aware of the errors.
  - **Part A is restricted to retrospective evaluation.** No online, thresholded result is computed or reported for O1.
- **Exclusions.** Only step tokens are used. Error codes, experimenter markers (non-ambient events) and prompt events are excluded.

**References.** These are computed per task, from the fitted model's **training error-free activities** only, using **own-task** step tokens inside the activity bounds.
- f_s is the time of the first event labelled with step s.
- **Expected step:** labelled in ≥ 80% and in ≥ 10 activities. Its q90 of f_s is floored at 1 s.
- **Usual order a → b:** both expected, co-occurring in ≥ 10 activities, and π_ab ≥ 0.90, where π_ab is the share in which f_a < f_b. All other pairs are flexible and unused.
- **Runs.** A *run* of step s is a maximal sequence of consecutive own-task labelled events carrying s. An event with two labels belongs to both.
- **Repetition range:** for steps labelled in ≥ 10 activities, the 95th percentile of runs per activity.
- **Sparse rule:** n_k < 10 error-free activities makes the task's features NaN.

**Features at time t** (events ≤ t only; the retrospective evaluation uses the final tick):

| Feature | Definition |
|---|---|
| `o_done` | distinct own-task step IDs labelled so far |
| `o_overdue` | expected steps not yet labelled with t > q90 |
| `o_order_viol` | usual-order pairs a → b with f_b ≤ t and not (f_a < f_b) |
| `o_repeat` | steps whose run count so far exceeds their repetition range |
| `o_time_in_step` | t − start of the current run; the current step is the label of the latest labelled own-task event, and with two labels the earlier run start is used; −1 if none |
| `o_other_task` | events so far labelled with a step of another task |

**Methods.**
- **O1** = task + t + the 6 features.
- **O1-no-time** = task + the 6 features.

Both use the same GBT, configurations C1–C3, outer and inner folds, and A2.a cross-fitted scoring as Phase 2c.

**Evaluation.**
- The score is the final-tick A2.a rank r_final.
- Because there is no online endpoint, **the configuration is chosen by development out-of-fold pooled AUROC** of r_final.
- M1 and M5 keep their Phase 2c selected configurations and scores.

**Reported:** the Phase 2c retrospective table, with these paired participant-clustered differences (2,000 resamples):
- O1 and O1-no-time against task + full duration and against task prior;
- O1 − M1, O1 − M5, O1 − O1-no-time;
- per-task within-task AUROC.

**Partial oracle (conditional).**
- **Trigger:** it runs only if both O1 − M1 and O1 − M5 retrospective AUROC have a paired CI lower bound > 0.
- **Ranking, per outer fold f.** The ranking uses that fold's training part only. For each task, the step categories labelled in ≥ 10 training activities are ranked by |share present among error-positive − share present among error-free| (descending; ties by step ID).
- **Levels.** Open the top ⌈p·K_task⌉ categories, for p ∈ {0.25, 0.50, 0.75, 1.00}. Labels of masked categories are deleted before references and features are computed.
- **Use of the ranking.** Fold f's ranking is used for all of fold f's inner models.
- **Reported:** AUROC per level, paired differences between consecutive levels and against M1, M5 and task + duration, and per task the categories ranked in the top quarter across the 5 folds.

## A3.B Part B — feasibility audit of CA tasks 9–16 (no training)

**Scope.** This is a descriptive inventory: contents for development participants, aggregate counts only for holdout participants (as with `eligibility_counts()`). Holdout quarantine persons are excluded from the counts. No per-person holdout output is produced, and no feature is computed on holdout.

**Prompt events, as found.**
- Sensor names `Kitchen` / `LivingRoom` with messages `<do>…/AudioCues/<code>.wav</do>` or `<do>…/MPEGII/<code>.(avi|mpg)</do>`.
- `<do>idle</do>` lines are not prompts.
- `E002 START_INSTRUCT/STOP_INSTRUCT` (and variants) are instruction or experimenter markers, not prompts.

The meaning of the code digits is derived only from their co-occurrence with the annotated task window, and is labelled as inferred.

**Horizon for experiment (b).** It is fixed from the timing data alone (level-1 → next-prompt delays), before any feature-by-outcome look, as the median observed level-1 → level-2 delay rounded down to 10 s.

The document `docs/alternative-endpoints-feasibility.md` gives feasibility verdicts only.

## A3.C Part C — M6 within-session personalisation

- **Session:** a participant's CE recording.
- **Prior activities:** that participant's tasks 1–8 with valid bounds whose annotated start precedes the current activity's start, whatever their eligibility or label. **Durations only.** No labels, scores or error status of prior activities are used.
- **Typical duration:** typ_k is the median duration of the fitted model's training error-free activities of task k.
- **Pace:** pace_j = duration_j / typ_task(j) for each prior activity j.

**Features:**
- `m6_n_prior`: the number of prior activities;
- `m6_pace`: the median of pace_j (NaN if there is no prior activity);
- `m6_t_ratio`: t / (m6_pace × typ_current) (NaN if there is no prior activity).

**Methods.**
- **M6** = M1 inputs (task, t) + the three features, with the same GBT C1–C3 and A2.a CV.
- Its configuration is chosen by online sensitivity at 10/100, as for M1–M5.
- Not eligible for selection.

**Slowest quarter.** This is an outcome-free person-level grouping:
- each development person's median of duration / (development median duration of that task over all activities, ignoring labels);
- the top 25% of persons form "slowest quarter".

**Reported for M1 and M6:**
- the share of all unmatched alerts falling on slowest-quarter error-free activities, against that group's share of error-free activities;
- post-onset sensitivity and missed share among slowest-quarter positives;
- paired participant-clustered differences (M6 − M1).

"Improved fairness" will not be claimed from fewer alerts alone, and M6 is not a long-term personal baseline.

**Audit (before fitting).** 189 of 227 development sessions run tasks 1→8 in order. Most others lack a task; one swapped tasks 5 and 6. The 23 missing Phone bounds are reported.

## A3.D Part D — 2008 direct-observability case study (Zenodo 15712834)

**Data.**
- `adl_error`: 20 participants × 5 tasks, one scripted error per run.
- `adl_noerror`: 24 participants × 5 tasks.
- **The participants are disjoint**, so person and condition are confounded.
- One file is one activity. Bounds are the file's first and last events, which are protocol-derived; **detection that uses them is retrospective**.
- Not part of the canonical split.

**Excluded:** `E01` events (experimenter) and file names, except as labels.

**Sensor verification (normal runs only, done before this amendment).**
- AD1-A readings occur almost only in Cook (573 of 577), at about 2.8–3.3.
- AD1-B and AD1-C readings occur in Wash hands, Eat and Clean.
- This matches the CE floor plan (AD1-A burner, AD1-B hot water, AD1-C cold water). It contradicts the 15712834 record text (AD1-A/B water, AD1-C burner).
- **Primary mapping:** burner = AD1-A; water = AD1-B ∪ AD1-C.
- **Sensitivity mapping:** the record text, burner = AD1-C and water = AD1-A ∪ AD1-B.

**Coverage by direct appliance sensor:**

| Task | Scripted error | Covered by |
|---|---|---|
| t2 Wash hands | water not turned off | water sensor |
| t3 Cook | burner not turned off | burner sensor |
| t5 Clean | dishes cleaned without water | water sensor |
| t1 Phone | redial after a wrong number | not covered by an appliance sensor (phone-use sensor "asterisk" only) |
| t4 Eat | medicine container not brought | not covered by an appliance sensor (item sensor I06 measures removal from its spot, not destination) |

**Rule (retrospective; covered types only; thresholds leave-one-participant-out from normal runs only).**
- **t2 and t3 ("left on"):** g = activity end − time of the relevant sensor's last reading (g = duration if it never reads). Flag if g < the minimum g among the *other* participants' normal runs of that task.
- **t5 ("no water"):** c = number of water readings. Flag if c < the minimum c among other participants' normal t5 runs.

**Model.**
- Per task, an L2 logistic regression (standardised features, C = 1.0), leave-one-participant-out. Flag if p ≥ 0.5.
- **Features:** duration; event count; for each of AD1-A, AD1-B and AD1-C: count, gap from last reading to end (duration if none), and maximum value; I06 count; asterisk count.
- Run for all 5 tasks, with a duration-only logistic baseline.

**Reported per error type:**
- detection (error runs flagged) and false alerts (normal runs flagged), with Wilson 95% CIs;
- model AUROC with a participant bootstrap CI.

**Interpretation.** These are scripted errors, with different participants, tasks and hardware. Differences from the main experiment are not attributed to sensor coverage alone. No clinical claim is made.
