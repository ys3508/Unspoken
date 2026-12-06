# Phase 2e report — Study B: anticipating experimenter-issued assistance (development only)

**Status.**
- Development data only. Every definition was fixed in `docs/protocol-amendment-4.md` (commit `3e75be2`) before any fit.
- No holdout record of any kind was opened in this phase.
- One analysis was added after results (§5, same-scorer pairs). It is labelled post hoc.

**Code.**
- `scripts/unspoken_data.py` → `load_ca_activities` (guarded loader)
- `scripts/studyb.py` (cohort, ticks, P0–P3, A2.a CV)
- `scripts/studyb_eval.py` (metrics)
- `scripts/phase2e_studyB.py` (driver)

**Outputs:** `data/phase2e/studyb_cohort.json`, `studyb_results.json`, `studyb_oof_*.npz`, `studyb_cv_thresholds.json`.

**What the label is.** A prompt is a **recorded experimenter action**: an audio or video cue played by the prompting system, chosen by an experimenter who watched the participant on video.
- It is not clinical need.
- An unprompted activity means "no recorded assistance", not "no need".
- The filename decoding (room, task, step, level) is **inferred** from co-occurrence with task windows. The release does not document it.
- **The experimenter had video. The sensors do not.**

## 1. Cohort (development)

**Sessions.**
- 280 development CA participants listed.
- 242 with sensor data.
- **155 sessions with prompt-system events (used).** The 87 sessions with none were excluded, because "system not running" cannot be told apart from "no prompt needed".

**Task coverage rule (≥ 5 sessions with a first prompt).**
- **Kept:** tasks 9, 11, 12, 13, 14, 16.
- **Dropped:** task 10 (wash hands) and task 15 (bills), with 3 sessions each.
- **Does the system look active all session?** Prompted activities occur at every position in the session order, up to positions 7–8 for task 16. Nothing suggests the system was switched off part-way.

**Exclusions** (activities):

| Reason | Count |
|---|---:|
| Session without prompt-system events | 617 |
| Diagnosis codes 8–9 (population rule, as Study A) | 300 |
| Task failed the coverage rule (10, 15) | 228 |
| Cued task not recorded in the session | 106 |
| Missing or repeated boundary token | 15 |
| Ambiguous prompt event at or before the first valid prompt | 2 |
| Shorter than the first tick (10 s) | 2 |

**Eligible.**
- **666 activities from 117 persons:**
  - **149 prompted**, from 91 persons;
  - **517 unprompted**.
- **First prompt level:** 135 at level 1, 13 at level 2, 1 at level 3.
- **Time of first prompt (s from start):**

  | Percentile | 10th | 25th | 50th | 75th | 90th |
  |---|---:|---:|---:|---:|---:|
  | Time (s) | 20 | 29 | 50 | 110 | 212 |

- **Two prompted activities** had their first prompt at or before 10 s. They have no tick and count as missed.

**Ticks.**
- 13,045 ticks, 389 of them positive (3.0%).
- 1,548 unprompted ticks have a 30-s window that runs past task end. They are labelled 0, by the rule.

**By task (prompted / unprompted):**

| Task | Prompted / unprompted | Note |
|---|---|---|
| 9 (lamp) | 63 / 46 | |
| 11 (countertops) | 24 / 88 | |
| 12 (phone recipe) | 20 / 91 | |
| 13 (laundry) | 5 / 110 | |
| 14 (oatmeal) | 25 / 87 | |
| 16 (card game) | 12 / 95 | |

**Task 9 holds 42% of all prompted activities.**

## 2. Primary endpoint: anticipation sensitivity at 10 unmatched alerts per 100 unprompted activities

**Setup.**
- Ticks every 10 s.
- A hit is an alert in the 30 s before the first prompt.
- One alert per activity.
- A2.a cross-fitted calibration, so every score is compared with an out-of-fold unprompted reference of the same fitted model.
- One fixed GBT configuration (C3).
- CIs are participant-clustered (2,000 resamples).

| Method | Sensitivity [95% CI] | Achieved alerts / 100 [CI] | Early | Missed | Lead, median (IQR) s | Lead ≥ 5 s | Lead ≥ 10 s |
|---|---|---|---|---|---|---|---|
| P0 task hazard | 0.188 [0.130, 0.250] | 6.6 [4.9, 8.4] | 0.11 | 0.70 | 16 (10–22) | 0.168 | 0.128 |
| **P1 task + time** | **0.201 [0.142, 0.264]** | **7.7 [5.8, 9.7]** | 0.11 | 0.69 | 16 (9–21) | 0.174 | 0.134 |
| P2 + event statistics | 0.248 [0.183, 0.316] | 10.4 [8.3, 12.7] | 0.13 | 0.62 | 17 (10–24) | 0.221 | 0.174 |
| P3 + expected-event / sequence | 0.174 [0.113, 0.245] | 10.6 [8.0, 13.7] | 0.09 | 0.74 | 13 (9–18) | 0.161 | 0.114 |

**Selection (frozen rule).**
- **Best on sensitivity:** P2.
- **P2 − P0:** +0.060 [0.007, 0.124]. This excludes 0.
- **P2 − P1:** +0.047 [−0.007, 0.104]. This includes 0, so the intervals overlap and the simpler method wins.
- **→ Selected: P1, task and elapsed time.**

**Read this table with the burden column.**
- **P0 and P1 under-spend.** They reach 6.6 and 7.7 per 100, not 10, because their scores are constant or near-constant within a task and the threshold rule steps above ties.
- **P2 and P3 spend the full budget.** So part of P2's advantage is extra alerts, not only better ranking.

### Other budgets

| Method | Sensitivity @5 (alerts/100) | Sensitivity @20 (alerts/100) |
|---|---|---|
| P0 | 0.000 (0.0) | 0.248 (8.9) |
| P1 | 0.000 (0.0) | 0.289 (17.6) |
| P2 | 0.228 (5.8) | 0.268 (20.9) |
| P3 | 0.101 (6.2) | 0.295 (22.4) |

**At budget 5, P0 and P1 raise no alerts at all.** Their task-level ties cannot be split, so P2's +0.228 at budget 5 is a calibration artefact more than a ranking result.

**At budget 20:**
- P2 − P1: −0.020 [−0.065, 0.022];
- P3 − P1: +0.007 [−0.057, 0.072].

### Paired against P1, budget 10

| Comparison | Sensitivity difference | Tick-level AUROC difference |
|---|---|---|
| P2 − P1 | +0.047 [−0.007, 0.104] | **+0.045 [0.006, 0.081]** |
| P3 − P1 | −0.027 [−0.101, 0.042] | +0.034 [−0.003, 0.069] |

### Descriptive outcomes, budget 10

| Method | Hits within 60 s | Hits within 120 s | Early alerts: median lead (s) |
|---|---|---|---|
| P0 | 0.27 | 0.30 | 44 |
| P1 | 0.28 | 0.31 | 44 |
| P2 | 0.36 | 0.38 | 42 |
| P3 | 0.25 | 0.26 | 42 |

Most early alerts come 35–65 s before the prompt.

## 3. Tick-level discrimination

The unit is one 10-s tick. The label is "first prompt in the next 30 s". Ticks are pooled out of fold; prevalence is 3.0%.

| Method | AUROC [CI] | AUPRC [CI] |
|---|---|---|
| P0 | 0.761 [0.719, 0.806] | 0.156 [0.120, 0.201] |
| P1 | 0.731 [0.685, 0.777] | 0.164 [0.122, 0.216] |
| P2 | 0.775 [0.731, 0.816] | 0.212 [0.158, 0.287] |
| P3 | 0.765 [0.724, 0.804] | 0.128 [0.098, 0.175] |

**Most of this discrimination is task identity.** P0, a constant per task, already reaches 0.76. P1's AUROC is lower than P0's: the elapsed-time model adds noise at tick level.

## 4. Where the hits come from

**Nearly every hit is in task 9 (lamp wattage / bulb).** In task 9 the first prompt is early (median about 30 s) and common (63 of 109 activities).
- **P1, budget 10:** all 30 hits and 38 of 40 unmatched alerts are in task 9, and every alert fires at the first tick, 10 s. In practice P1 is the rule **"alert at 10 s in task 9"**.
- **Outside task 9** (86 prompted activities), every method is close to 0:

  | Method | Hits outside task 9 (of 86) |
  |---|---|
  | P0 | 0 |
  | P1 | 0 |
  | P2 | 1 |
  | P3 | 3 |

- **By task, budget 10** (descriptive; tasks 13 and 16 are below the subgroup minimum):
  - **task 9:** P2 hits 0.57 against P1's 0.48. Task 9's unmatched alerts are 74–83 per 100 of its own unprompted activities for P0–P2 (41 for P3). The budget is spent almost entirely there.
  - **tasks 11, 12 and 14:** sensitivity 0–0.04 for every method.
- **By diagnosis group, budget 10** (descriptive; both groups reportable):

  | Group | P1 | P2 |
  |---|---|---|
  | Codes 1–2 | 0.23 | 0.25 |
  | Others | 0.19 | 0.25 |

## 5. Control analyses (same scores, no new model)

**(a) Time-matched (prespecified).** The case is the score at the last tick before each first prompt. Controls are unprompted activities of the same task, from other persons, scored at the same elapsed time. 147 cases.

| Method | AUROC [CI] |
|---|---|
| P0 | 0.519 [0.473, 0.567] |
| P1 | 0.431 [0.382, 0.481] |
| P2 | **0.612 [0.559, 0.665]** |
| P3 | **0.618 [0.570, 0.665]** |

**P0 and P1 do not come out at exactly 0.5, contrary to what the amendment said.**
- Under A2.a cross-fitting, cases and controls are often scored by **different fitted models**, so equal task and time do not give equal scores.
- P1's 0.43 shows this heterogeneity runs *against* cases. A plausible cause is the usual leave-fold-out effect: a model fitted without a case's fold has seen fewer prompts of that kind. This is not verified.

**Post-hoc check (not in amendment 4): same-scorer pairs only.** 139 cases, 418 pairs.

| Method | AUROC [CI] |
|---|---|
| P0 | 0.500 |
| P1 | 0.500 |
| P2 | **0.650 [0.565, 0.738]** |
| P3 | **0.651 [0.569, 0.729]** |

This confirms the design intent for P0 and P1, and leaves a sensor signal of about 0.61–0.65.

**(b) Within activity (prespecified).** Compare the score at the last tick before the prompt with the score 60 s earlier.
- 54 activities qualify. 95 were excluded as too short: most first prompts come within 70 s.
- Share where the later score is higher (chance 0.5):

| Method | Share [CI] |
|---|---|
| P0 | 0.50 (all ties) |
| P1 | 0.41 [0.30, 0.53] |
| P2 | 0.56 [0.41, 0.69] |
| P3 | 0.60 [0.48, 0.72] |

**No method shows a clear rise in score before the prompt.**

## 6. Do ambient sensors add measurable value beyond task and elapsed time?

**Yes at the tick level. No at the primary endpoint.**
- **Tick level, yes and small:**
  - P2 − P1 tick AUROC is +0.045 [0.006, 0.081].
  - The time-matched AUROC is about 0.61, or 0.65 on same-scorer pairs, with lower bounds above 0.5.
  - So at a fixed task and elapsed time, the sensor stream ranks pre-prompt moments above comparable unprompted moments more often than chance.
- **Primary endpoint, not shown:**
  - P2 − P1 is +0.047 [−0.007, 0.104] at budget 10, with P1 spending less of the budget.
  - Outside task 9, no method anticipates prompts at a useful rate.
  - The frozen rule selects P1.

**Most informative features** (permutation importance, drop in tick AUROC on outer-validation ticks, mean over 5 folds):
- **Task identity dominates:** 0.16 for P2, 0.09 for P3. **Elapsed time comes next:** 0.03–0.04.
- **In P2, after those:**
  - counts of P-prefixed sensors (undocumented, numeric readings), about 0.016;
  - counts of A-prefixed sensors (the floor plan's burner and water channels, matched by inference), about 0.015;
  - motion-sensor counts, about 0.014;
  - the total number of events, about 0.010.

  In plain terms: how much activity has been recorded so far, and on which kinds of sensor, helps a little at a fixed task and time.
- **In P3:** events from sensors never seen in that task's unprompted training activities (about 0.014) and the identities of the last few sensors (about 0.007–0.012) carry the extra signal. The A2.b expected-event features contribute almost nothing (≤ 0.002).

**Typical failures:**
1. **Prompts in tasks 11–16 are missed by all methods**, including those that come minutes into the task.
2. **The budget is spent in task 9.** The model fires at 10 s in task 9 and catches its early, routine-looking prompts. Task 9 also produces most unmatched alerts.
3. **Early alerts:** about 40 s before the prompt, outside the 30-s horizon.
4. **Prompts at or before 10 s** cannot be anticipated (2 activities).

## 7. Limits

- **Small.** 149 prompted activities, 63 of them in one task. CIs are wide, and per-task results outside task 9 rest on 5–25 prompts.
- **The label is an experimenter decision with video access.** Sensors cannot see what the experimenter saw. Verbal or in-person help outside the prompting system is not recorded.
- **The task 9 prompts** are early and frequent, and may be routine rather than need-driven. That is unverifiable.
- **Population.** Sessions without prompt-system events (87 of 242) are excluded. Results apply only to sessions where the system was logging.
- **Calibration under ties.** P0 and P1 cannot reach the target burden, so comparisons at a fixed nominal budget are at unequal achieved burdens. Both columns are shown.
- **Never claimed:** clinical need; that a model could replace a human observer; any causal effect of prompting.

## 8. Plain answer

**Using task and elapsed time alone (P1)**, about 1 in 5 first prompts can be anticipated within 30 s at fewer than 10 false alerts per 100 unprompted activities. Almost all of those are early prompts in one task.

**Ambient sensors add a small, real ranking signal** (time-matched AUROC about 0.61–0.65), but **no measurable gain on the primary endpoint**. The frozen rule therefore selects **P1** for Study B's holdout headline. P0, P2 and P3 are reported alongside it.
