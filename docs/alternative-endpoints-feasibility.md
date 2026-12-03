# Alternative endpoints — feasibility audit of CA tasks 9–16 (Phase 2d Part B)

**Scope.** No model was trained and no feature was computed against an outcome.

**Data access.**
- Development participants: contents.
- Holdout participants: **aggregate integer counts only**, excluding Q1 quarantine persons, as `eligibility_counts()` does.

**Sources.** Code `scripts/phase2d_partB.py`. Data `data/phase2d/partB_audit.json` and `partB_negatives.json`.

**Question.** Can passive sensor streams anticipate experimenter-issued assistance prompts, and whether a prompt escalates?

**What a prompt means here.** A prompt is a recorded experimenter action. It is **not** clinical need. The absence of a later prompt is **not** recovery. No pattern here is a causal effect of prompting.

## 1. Inventory

### How prompts are recorded (found in the data; not documented in the release)

Prompts are events from the sensors `Kitchen` / `LivingRoom` whose message plays a media file:
- audio: `<do>/usr/local/CASAS/mapping/AudioCues/<code>.wav</do>`;
- video: `<do>…/MPEGII/<code>.avi|mpg</do>`.

**Code layout** (inferred from co-occurrence with the annotated task windows):

| Position | Meaning |
|---|---|
| 1 | room letter (K or L) |
| 2 | cued-task index (task − 8) |
| 3 | step |
| 4 | level: 1–2 audio, 3 video |
| 5 | variant |

Example: `L1121` = task 9, step 1, level 2.

**Supporting evidence:**
- All `MPEGII` task codes have level digit 3.
- The task digit matches the window for 383 of 401 in-window prompts.
- The remaining 18 are `K101`/`L101`, `L1`–`L3`, and a few codes that belong to another task.

**Not prompts:**
- `E002 START_INSTRUCT/STOP_INSTRUCT` are instruction or experimenter markers. They mostly occur *before* task start (median −214 s).
- `<do>idle</do>` lines.

**Outside task windows: 726 prompt files.** They are mostly fixed rapid sequences at session start, e.g. K2121, K2221, K2321… about 10 s apart, plus L1/L2/L3 videos. This looks like a playback check or demonstration. That is inferred; they are excluded from all counts below.

### Counts (eligible = cued task with start and end tokens, end after start)

| | Development (contents) | Holdout (counts only) |
|---|---|---|
| CA participants listed / with sensor data | 280 / 242 | 116 / 106 |
| Sessions with any prompt-system event | 155 | 66 |
| Eligible activities (tasks 9–16) | 1,819 | 770 |
| … in sessions with prompt-system events | 1,202 | 479 |
| Activities with ≥ 1 prompt | 221 | 74 |
| Unprompted activities in prompt-system sessions | 981 | 405 |
| Prompts by level (1 / 2 / 3) | 259 / 102 / 22 | 86 / 30 / 7 |
| Prompting episodes (prompted steps) | 265 | 90 |
| Episodes starting at level 1 | 229 | 81 |
| Missing start / end tokens | 113 / 110 | 73 / 73 |
| Repeated boundary tokens | 6 | — |

Development by task, as prompted / eligible (in prompt-system sessions):

| Task | Activity | Prompted / eligible | Median first prompt (s from start) |
|---|---|---|---|
| 9 | Lamp wattage / bulb | 88 / 147 | 31 |
| 10 | Wash hands | 6 / 154 | 27 |
| 11 | Wash countertops | 34 / 152 | 72 |
| 12 | Phone recipe | 29 / 149 | 143 |
| 13 | Laundry | 8 / 153 | 63 |
| 14 | Oatmeal | 33 / 149 | 98 |
| 15 | Bills | 8 / 152 | 19 |
| 16 | Card game + phone | 15 / 146 | 39 |

The median number of prompted steps per prompted activity is 1; the 90th percentile is 2.

## 2. Can unprompted activities be treated as "no recorded experimenter assistance"?

**Only partly.**
- The CA record states that tasks 9–16 were "performed with cues when needed". It does not say that every session ran the prompting system, or that every cue was delivered through it rather than verbally.
- **87 of 242 development sessions with sensor data contain no prompt-system event at all**, not even the start-of-session playback sequence. These sessions are spread across the participant-ID range, so there is no evident chronological block.
- For those sessions we cannot tell "no prompt needed" from "system not running or not logged".

**Defensible negative set:** unprompted activities in the 155 sessions that contain prompt-system events, labelled "no prompt recorded by the system". Even there, verbal cues outside the system cannot be excluded.

## 3. Escalation

| Development episodes | Count |
|---|---|
| Start at level 1 | 229 |
| … reach level 2 or 3 | 60 (26%) |
| … reach level 3 | 16 (7%) |
| Start at level 2 | 32 |
| Start at level 3 | 4 |

Holdout counts: 81 episodes start at level 1, 20 reach level 2 or 3, and 4 reach level 3.

- **Same step.** Episodes are grouped by the step digit in the code, so escalations within an episode refer to the same documented step by construction.
- **Completion versus abandonment cannot be told apart.** No task 9–16 activity carries an `incomplete` flag. `activityscores.txt` scores only tasks 1–8 and the day-out task. There is no recorded completion outcome for tasks 9–16.

## 4. Timing

- **Task start → first prompt:** medians range from 19 s (task 15) to 143 s (task 12). The spread is wide; for task 14 the IQR is 50–277 s.
- **Level 1 → level 2** (n = 57): median 30 s, IQR 21–46 s, 10th–90th percentile 15–58 s. IQR / median = 0.84.
- **Level 2 → level 3** (n = 13): median 44 s, IQR 25–80 s.

**The escalation delay is not near-constant.** It does not look like a fixed waiting rule. It is consistent with experimenter judgement, which we cannot verify.

## 5. Information before the first prompt, and leakage sources

**Available causally before the first prompt:** ambient events from task start, elapsed time, task identity.

**Leakage sources, all to be excluded from features:**
- **Prompt filenames** encode task, step and level, so they *are* the label.
- **Step and activity annotations** are human and possibly retrospective. They also reveal the step being prompted. The task start token itself is acceptable as the activity boundary, as in the main study.
- **`E002` instruction / assistance markers** are experimenter actions; one session also contains `start_assistance`/`end_assistance`.
- **The pre-session playback sequences.**
- **Everything after the first prompt,** for experiment (a). The prompt changes behaviour.
- **Session-level information** that reveals prompt-system use. For example, presence of the playback check would mark sessions where prompts *can* be recorded; it should define the sample, never be a feature.

## 6. Prior work, separated from anything new here

- **Seelye, Schmitter-Edgecombe, Cook & Crandall (2013),** J Int Neuropsychol Soc 19(4):442–452.
  - Participants with MCI and healthy older adults performed eight scripted IADLs in the same smart-apartment testbed. An experimenter delivered a graded hierarchy of technology-based prompts when needed.
  - The study compared groups on errors and on the number and type of prompts, related prompt needs to neuropsychological measures, and collected perceived helpfulness.
  - It evaluated *people and prompts*, not automated prediction.
- **PUCK (Das, Cook, Schmitter-Edgecombe & Seelye; Pers Ubiquit Comput 16:859–873).**
  - It learns *when* a prompt should be issued from simple ambient-sensor features in the same testbed.
  - It treats rare prompt situations as an imbalanced classification problem: a SMOTE variant compared with cost-sensitive learning.
  - It was evaluated with cross-validated classification metrics. I verified the abstract only, not the full evaluation protocol, so details such as participant-grouped splitting are unconfirmed.

**New here:**
- the code decoding;
- the negative-set problem (sessions without prompt-system events);
- the escalation timing analysis;
- the time-matched and fixed-horizon designs below, evaluated against task / time / step baselines on a participant split.

## 7. Smallest defensible development experiments

### (a) First-prompt anticipation, time-matched

**Labels and sample.**
- Positive: the sensor state in the window just before an activity's first prompt (time p from start).
- Controls: unprompted activities of the same task, from prompt-system sessions and other persons, still running at elapsed time p, evaluated at the same elapsed time p.
- Every development first prompt has time-matched controls.
- Label validity: moderate. Prompts are logged events with the issues above, and verbal cues are possible.

**Counts.**
- Development: 221 first prompts against 981 unprompted activities. By task: 9 = 88 / 59, 11 = 34 / 118, 12 = 29 / 120, 14 = 33 / 116. Tasks 10, 13, 15 and 16 have 6–15 positives each.
- Holdout: 74 prompted against 405 unprompted, in prompt-system sessions.

**Baseline:** task + elapsed time. Matching already removes most of its information.

**Metrics:** pooled and within-task AUROC; precision at a fixed false-alert rate; participant-clustered CIs.

**Expected 95% CI width for AUROC near 0.65** (Hanley–McNeil, before clustering inflation):

| Sample | CI width |
|---|---|
| Development pooled | ≈ 0.09 |
| Holdout | ≈ 0.15 |
| Task 9 alone | ≈ 0.18 |

**Leakage risks:**
- step annotations;
- instruction markers;
- the sample-defining playback check;
- prompts that coincide with an experimenter entering the apartment (motion), which is unverifiable;
- task-9 prompts that are very early (median 31 s) and frequent (88 / 147), which may be routine rather than need-driven.

**Verdict: feasible as a small development experiment, pooled across tasks or for task 9.** It is underpowered per task elsewhere. The negative-set restriction must be prespecified.

### (b) Escalation at a fixed horizon after a level-1 prompt

**Horizon.** By the rule fixed in A3.B (median level-1 → level-2 delay rounded down to 10 s), the horizon is **H = 20 s**. It was set from timing data only.

**Sample.**
- Eligible: level-1 episodes with no higher-level prompt within H, and with the activity still running at level-1 + H. That gives 202 development episodes.
- Positive: a later level-2/3 prompt for the same step. **46 positives against 156.**
- With H = 10 s (10th percentile): 58 positives against 165.
- Holdout: about 81 level-1 episodes, at most 20 escalations, before the H filter.

**Baseline:** task and step identity only. The fixed horizon removes elapsed-time information.

**Metrics:** AUROC, AUPRC and Brier, with participant-clustered CIs.

**Expected CI width at AUROC 0.65:**

| Sample | CI width |
|---|---|
| Development | ≈ 0.19 |
| Holdout | ≈ 0.29–0.32 |

**Leakage risks:**
- the level-1 prompt itself changes behaviour (intended, but no causal reading);
- step identity is known only from the prompt code;
- experimenter decisions may use information not in the sensors.

**Verdict: development-only pilot at best. Not confirmable on this holdout.** The holdout positives (about 20 or fewer) give CIs too wide to separate a useful model from the task + step baseline.
