# Unspoken — Phase 2d report (development-only exploration)

**Scope.** Development data only. This phase involved no holdout record access, no final evaluation, no final model training, no API calls and no tag. Phase 2d is governed by `docs/protocol-amendment-3.md` (commit `89a9519`, written before any fitting).

**Unchanged:** the original online error-detection study, and its endpoint, population, holdout, calibration (A2.a) and selection rule.

**Outputs:** `data/phase2d/`.

## Part A — Information levels on tasks 1–8 (time / ambient sensing / step annotations)

**This is an additional-information experiment using human step annotations.** It is not deployable, not a mathematical ceiling, and not the expected benefit of installing any physical sensor.

### A1. Oracle validity (`scripts/phase2d_oracle_audit.py`, `data/phase2d/oracle_audit.json`)

**Where the labels are.** Step labels are tokens `<task>.<step>` written onto individual **ambient sensor events**.
- No label sits on a non-ambient (experimenter) event.
- 96.8% of 1,773 development activities have at least one own-task step label.
- Labels of another task inside an activity's bounds are almost absent: 3 events in total.

**Coverage depends on sensing.** A step can only be labelled if a sensor fired during it. For example:
- Card steps 2–8 are labelled in at most 3% of activities.
- DVD steps 2, 4, 5 and 7 are labelled in at most 8%.
- Cook step 2 (fill measuring cup) is labelled in 6–14%.

The "oracle" is therefore a **human interpretation of sensed events**, not an independent observation of behaviour.

**Timestamps.** Label times are the sensor events' machine timestamps, which are reliable as event times. The human action may begin before its first labelled event.

**How labels were assigned is undocumented.** The documentation does not say whether labelling was contemporaneous or retrospective. Labels were produced in the same files as the error annotations, so **annotators knew which runs contained errors**.

**Leakage screen.**
- No step ID occurs only in error runs. The only undocumented ID, 7.10, occurs once.
- *Absence* of labels is much more frequent in error runs. For example, Sweep steps 5–7 are present in 96–97% of error-free runs and 59–63% of error-positive runs; Plants steps 5–6 in 96–98% and 25–38%.
- This is consistent with omission errors, but annotator awareness may also contribute. It is a validity threat that would inflate O1.

**Decision (fixed in A3.A before fitting).**
- There is no direct outcome leak, so Part A proceeds.
- Hindsight assignment cannot be excluded, so the labels **cannot support a causal online oracle**.
- **Part A is restricted to retrospective evaluation** (final tick). No online or thresholded O1 result was computed.

### A2–A4. O1 vs M1 and M5, same algorithm (`scripts/oracle_features.py`, `scripts/phase2d_partA.py`)

**Setup.**
- O1 = task + t + 6 step features. O1-no-time drops t. The features are steps done, expected steps overdue, order violations, repeated steps, time in current step, and other-task steps.
- References come from training error-free activities inside each fitted model.
- Everything else matches Phase 2c: the same GBT and configurations, the same nested folds, and A2.a cross-fitted ranks.
- The configuration was selected by out-of-fold AUROC, as fixed in A3.A: O1 C2, O1-no-time C1.
- No task was sparse. Expected steps per task: Sweep 10, Meds 3, Card 1, DVD 3, Plants 5, Phone 2, Cook 2, Outfit 3.

**Retrospective (1,093 activities, 323 positive, 183 persons):**

| Information level | Score | AUROC [95% CI] | AUPRC | Top-10% precision | Top-20% precision |
|---|---|---|---|---|---|
| Baseline | Task prior | 0.690 [0.661, 0.720] | 0.455 | 0.59 | 0.52 |
| Baseline | Task + full duration | 0.719 [0.686, 0.750] | 0.511 | 0.70 | 0.58 |
| **Time only** | M1 final | 0.657 [0.626, 0.690] | 0.440 | 0.59 | 0.48 |
| **Ambient sensing** | M5 final | 0.710 [0.678, 0.744] | 0.518 | 0.63 | 0.57 |
| Ambient sensing | M2 final (reference) | 0.757 [0.725, 0.790] | 0.542 | 0.62 | 0.55 |
| **Step annotations** | O1 final | 0.719 [0.688, 0.750] | 0.500 | 0.61 | 0.56 |
| Step annotations | O1-no-time final | 0.702 [0.675, 0.729] | 0.486 | 0.59 | 0.53 |

**Paired differences** (participant-clustered, 2,000 resamples):

| Comparison | Δ AUROC | Δ AUPRC | Δ top-10% precision |
|---|---|---|---|
| O1 − M1 | **+0.062 [0.032, 0.090]** | +0.061 [0.019, 0.100] | +0.018 [−0.062, 0.123] |
| O1 − M5 | +0.009 [−0.030, 0.047] | −0.018 [−0.072, 0.038] | −0.018 [−0.127, 0.067] |
| **O1 − task + full duration** | **+0.000 [−0.032, 0.035]** | −0.011 [−0.060, 0.039] | −0.091 [−0.196, 0.009] |
| O1 − task prior | +0.029 [−0.003, 0.060] | +0.045 [−0.004, 0.093] | |
| O1 − O1-no-time | +0.017 [−0.005, 0.038] | | |
| O1-no-time − M5 | −0.008 [−0.042, 0.028] | | |
| O1 − M2 | −0.038 [−0.076, −0.002] | | |

**Within-task AUROC [clustered CI]:**

| Task | Positives | O1 | O1-no-time | M5 | M1 | Duration |
|---|---|---|---|---|---|---|
| 1 Sweep | 49 | **0.66 [0.56, 0.76]** | 0.67 [0.57, 0.77] | 0.56 [0.46, 0.67] | 0.42 | 0.40 |
| 2 Meds | 35 | 0.56 [0.44, 0.68] | 0.50 | 0.60 | 0.53 | 0.57 |
| 3 Card | 33 | 0.41 [0.28, 0.53] | 0.34 | 0.50 | 0.33 | 0.45 |
| 4 DVD | 50 | 0.74 [0.65, 0.82] | 0.57 | 0.73 | 0.63 | 0.70 |
| 5 Plants | 8 | 0.76 [0.56, 0.96] | 0.69 | 0.64 | 0.75 | 0.79 |
| 6 Phone | 26 | 0.69 [0.58, 0.80] | 0.64 | 0.64 | 0.65 | 0.67 |
| 7 Cook | 64 | 0.49 [0.38, 0.61] | 0.58 | **0.70 [0.58, 0.82]** | 0.44 | 0.47 |
| 8 Outfit | 58 | 0.56 [0.46, 0.65] | 0.56 | 0.61 | 0.46 | 0.46 |

**Plain answer (retrospective, development data).**
- **Step annotations add information over elapsed time**: O1 − M1 = +0.062.
- **They add nothing measurable over ambient sensing (M5) or over task + full duration.**
- The only task where they visibly help is **Sweep**, a 10-step task whose omissions leave annotated steps missing: O1 0.66 vs M5 0.56.
- In Cook, M5 does better than O1 (0.70 vs 0.49), because Cook steps are sparsely labelled.

These results do not show a ceiling. They show that *these* annotations are tied to sensed events and are sparse for low-sensor steps, so they carry little beyond what ambient features already carry.

**A5. Partial oracle: not run.** Its trigger, fixed in A3.A, requires O1 to beat both M1 and M5. O1 − M5's CI lower bound is −0.030.

## Part B — Feasibility audit of CA tasks 9–16 (no training)

The full audit is in `docs/alternative-endpoints-feasibility.md`. Summary:

**How prompts are recorded.** They are logged as `Kitchen`/`LivingRoom` media-playback events. The filename codes encode room, task, step and level (1–2 audio, 3 video); this decoding is inferred from the data and is not documented.

**Counts** (development; holdout counts only):

| | Development | Holdout |
|---|---|---|
| Eligible activities | 1,819 | 770 |
| Activities with a prompt | 221 | 74 |
| Prompting episodes | 265 | 90 |
| Episodes starting at level 1 | 229 | 81 |
| Of those, escalated | 60 | 20 |

**Unprompted does not cleanly mean unassisted.** 87 of 242 development sessions contain no prompt-system events at all, so negatives must come from the 155 sessions that do (981 unprompted activities). Verbal cues cannot be excluded even there.

**Escalation delays are not near-constant.** Level 1 → level 2 has a median of 30 s and an IQR of 21–46 s.

**Completion and abandonment cannot be distinguished** for tasks 9–16.

**Verdicts:**
- **(a) First-prompt anticipation (time-matched):** feasible as a small development experiment, pooled across tasks or for task 9. The expected AUROC CI width is about 0.09 on development and 0.15 on holdout.
- **(b) Escalation at H = 20 s:** a development pilot at best (46 positives). The holdout cannot confirm it (at most 20 positives; CI width about 0.3).

## Part C — M6, within-session pace personalisation (`scripts/phase2d_partC.py`, `data/phase2d/partC_results.json`)

### C1. Audit

**Session order.** 189 of 227 development sessions run tasks 1→8 in order. 18 skip task 6. Most other sessions miss one task, and one session swaps tasks 5 and 6.

**Prior activities available** (activities by number of earlier activities in the session):

| Prior activities | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Activities | 156 | 137 | 150 | 145 | 168 | 141 | 114 | 120 |

Task 1 never has a prior activity.

**Ordering and fatigue effects.** The median relative duration by session position stays within 0.98–1.03, so there is no visible drift. Task and position are almost perfectly confounded, so fatigue cannot be separated from task.

### C2–C4. Results

**Setup.**
- M6 = task + t + three features: number of prior activities, the median pace ratio of prior activities (duration over the training error-free median for that task), and t over the pace-adjusted expectation.
- Durations only: no labels, scores or error status of earlier activities are used.
- The selected configuration is C2.
- A2.a calibration is used, so achieved burden is close to target.

**Online, M1 vs M6:**

| Budget | M1 sensitivity / burden / early | M6 sensitivity / burden / early |
|---|---|---|
| 5 | 0.130 / 4.0 / 0.028 | 0.043 / 5.8 / 0.062 |
| 10 | **0.189** [0.143, 0.232] / 8.8 / 0.059 | **0.080** [0.050, 0.112] / 10.9 / 0.099 |
| 20 | 0.257 / 19.4 / 0.149 | 0.136 / 20.9 / 0.189 |

Cumulative detection F(30/60/120/300) at 10/100:

| Method | F(30) | F(60) | F(120) | F(300) |
|---|---|---|---|---|
| M1 | 0.025 | 0.031 | 0.043 | 0.102 |
| M6 | 0.015 | 0.025 | 0.037 | 0.071 |

**Paired M6 − M1 at 10/100:**
- sensitivity **−0.108 [−0.155, −0.060]**;
- burden +2.1 [−0.8, 5.0];
- early alerts +0.040 [0.003, 0.078].

Per task, M6 loses sensitivity in DVD (0.64 → 0.22), Meds (0.14 → 0.06) and Phone. It moves unmatched alerts into Meds (4.0 → 13.0) and Outfit (2.6 → 16.9).

**Slowest quarter of people** (46 persons, outcome-free pace grouping; 22% of error-free activities, 87 positives), at 10/100:

| | M1 | M6 | M6 − M1 [CI] |
|---|---|---|---|
| Share of all unmatched alerts falling on this group | 35% | 30% | — |
| Unmatched alerts per 100 in group | 14.2 [9.6, 18.8] | 14.8 [8.2, 22.1] | +0.6 [−6.4, 8.3] |
| Sensitivity in group | 0.37 [0.29, 0.45] | 0.13 [0.06, 0.21] | **−0.24 [−0.34, −0.15]** |
| Missed errors in group | 0.53 | 0.66 | +0.13 [−0.01, 0.26] |

**Retrospective (AUROC):**
- M6 scores 0.631 [0.599, 0.666].
- Against M1: −0.027 [−0.065, 0.012].
- Against task + full duration: −0.088 [−0.128, −0.045].
- Against M5: −0.079.

**Plain answer.** Adapting to a person's earlier pace **did not improve detection, and it lost sensitivity**, overall and especially for slow people.
- Under M1, slow people already receive a disproportionate share of unmatched alerts: 35% of the alerts, for 22% of the error-free activities.
- M6 lowers that share somewhat. However, the alert *rate* in the group is unchanged and its sensitivity falls by 0.24.
- **No fairness improvement is claimed.**
- Pace on earlier tasks shows no relation to errors (descriptive in-sample AUROC 0.49).
- This is within-session adaptation only. It is not a long-term personal baseline.
