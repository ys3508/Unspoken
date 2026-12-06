> **Public derivative** of `docs/open-questions.md` (main:docs/open-questions.md@9b9c741; original SHA-256 `be5d3c064a0e1473…`). Redactions: casas_participant_id x12; ce_participant_id x4; example_rows x5. Wording and numbers are otherwise unchanged. The original is retained in the private research archive; see `RELEASE_MANIFEST.json`.

# Unspoken — Phase 1, Step 1: Open Questions

*Status: answers for joint review. Record-level contents come from **dev** participants only; aggregate counts may cover all data.*
*Reproduce: `python3 -I scripts/phase1_open_questions.py .` → `data/phase1/open_questions_results.json`, `data/phase1/dev_error_examples.txt`, `data/splits/quarantine_v0.csv`.*

**Definitions used throughout**
- **Person**: a canonical CA ID. The two duplicated CE sessions (P###/P### → CA###, P###/P### → CA###) are each reduced to the lower CE ID. Their error codes differ between the copies, so the choice matters; see Q3.
- **Activity instance**: one person × one task 1–8.
- **Bounded instance**: one that has an annotated `N-start` and a later `N-end`.
- **Error instance**: one (code, session) pair, with onset at the first event marked with that code (Q3).
- **Error-positive instance**: a bounded activity instance with at least one error instance.
- **Eligible error-free instance**: a bounded instance with no error code **and** whose CE file sits in that activity's `Data_IndividualActivities/<act>/normal/` folder (Q2).
- **Groups**: dev, holdout (after quarantine), and quarantine (Step 2).

---

## Q1. Counts

**CE (Zenodo 15716889), by group:**

| | dev | holdout | quarantine | total |
|---|---:|---:|---:|---:|
| Persons (= sessions) | 227 | 97 | 2 | 326 |
| Activity instances (tasks 1–8) | 1,816 | 776 | 16 | 2,608 |
| Bounded instances | 1,773 | 751 | 14 | 2,538 |
| Error-positive instances | 390 | 171 | 3 | 564 |
| Error instances (code × session) | 570 | 247 | 3 | 820 |
| Eligible error-free instances | 770 | 328 | 9 | 1,107 |

Only 2 of the 4 quarantined persons appear in CE. CA### and CA### are CA-only.

**By diagnosis code** (persons / eligible error-positive / eligible error-free):

| Diagnosis | dev | holdout | quarantine |
|---|---|---|---|
| 1 dementia | 12 / 53 / 11 | 4 / 4 / 0 | – |
| 2 MCI | 37 / 78 / 121 | 17 / 36 / 60 | – |
| 7 watch/at risk | 18 / 29 / 80 | 9 / 20 / 40 | – |
| 6 other medical | 12 / 19 / 56 | 4 / 0 / 15 | 1 / 1 / 3 |
| 5 old-old 75+ | 28 / 63 / 102 | 11 / 24 / 49 | – |
| 4 young-old 60–74 | 56 / 84 / 278 | 23 / 42 / 112 | 1 / 2 / 6 |
| 3 middle age 45–59 | 20 / 22 / 117 | 10 / 13 / 52 | – |
| 8 younger adult | 35 / 40 / **0** | 17 / 26 / **0** | – |
| 9 younger adult, ESL | 8 / 2 / **0** | 2 / 6 / **0** | – |
| 10 not available | 1 / 0 / 5 | – | – |

Two features of this table matter for the protocol:
- Younger adults (codes 8–9) **never appear in any `normal/` folder**, so they contribute no eligible error-free instances. See Q2.
- Holdout dementia has 4 positives and 0 negatives.

**By task** (all groups; eligible positives dev/holdout; eligible error-free instances):

| Task | Bounded | Error-positive (dev / holdout) | Error-free eligible | No code but not in `normal/` | Code but in `normal/` |
|---|---:|---|---:|---:|---:|
| 1 Sweep & dust | 322 | 78 (57 / 21) | 142 | 102 | 1 |
| 2 Medication dispenser | 319 | 55 (44 / 11) | 155 | 109 | 4 |
| 3 Birthday card | 321 | 58 (40 / 18) | 154 | 109 | 2 |
| 4 DVD + news clip | 316 | 84 (55 / 28) | 121 | 111 | 1 |
| 5 Water plants | 325 | 13 (9 / 4) | 235 | 77 | 1 |
| 6 Answer phone | 293 | 48 (30 / 18) | 142 | 103 | 0 |
| 7 Soup (microwave) | 317 | 121 (80 / 41) | **47** | 149 | 1 |
| 8 Interview outfit | 325 | 107 (75 / 30) | 111 | 107 | 1 |

**CA persons and the Zenodo figure of "179 participants".**
- CA has 400 IDs in `diagnosis.txt` and 400 data files. 350 files contain events and 50 are empty (Phase 0).
- 388 rows in `activityscores.txt`; 335 have all task 1–8 scores and 210 have Day-Out-Task scores.
- **No subset of the data equals 179.** The figure most likely comes from Dawadi, Cook & Schmitter-Edgecombe (2013), a Day-Out-Task paper on 179 participants. That attribution rests on a search snippet and is **unverified**. Whatever its source, the release contains 350 sessions with data. I treat the Zenodo text as describing a historical analysis subset, not this release.

---

## Q2. Annotation coverage: which instances may supply error-free negatives

What the sources say:
- **Das et al. 2016** (§III):
  - Experimenters noted errors live, and an external annotator located them on the sensor stream.
  - The authors "experiment with errors that could be identified by a human annotator from the sensor data".
  - Experiments used only 4 of the Study 1 activities: sweep, medication, plants and cooking.
  - Training data came from participants "for whom the experimenters reported no errors".
  - The paper **does not state** that every session or task was fully annotated. Its false-positive review found unannotated errors: 15 continuations plus 8 missed errors among 45 reviewed.
- **CE README:** the `normal/` folder holds "participants who did not commit any error" and `abnormal/` holds those who "committed one or more errors".

What the data show:
- **Per task, about half of all instances sit in neither folder** (Q1 table, 84–208 per task). That includes every younger adult (codes 8–9).
- **Raw error codes exist far beyond the `abnormal/` folders.** Examples: sweep has 78 raw positives vs 32 abnormal files; phone has 48 raw positives vs 0 abnormal; outfit has 107 vs 6.
- **Conflicts are rare.** 11 instances carry a raw code while listed as `normal/`.

**Rule adopted for the draft protocol:**
- Error-positive = a bounded instance with at least one raw code, from any folder.
- Error-free = a bounded instance in `normal/` **and** with no raw code.
- Instances in neither folder, and the 11 conflicting ones, are **excluded** as negatives; they remain valid positives if they carry a code.
- Records outside CE (CA-only sessions, ADL, free-living) are never negatives.

**Residual risk:** `normal/` membership reflects the experimenter's report at the time. Errors the annotator could not see in sensor data were dropped, so a "normal" instance may still contain an error that was observed but not annotated. This is why the protocol says *unmatched alert* rather than *false positive*.

---

## Q3. The `error-N` codes

- **Codes recur across sessions.** 200 distinct (task, code) pairs exist after task assignment by step label. Phase 0 counted 194 by assigning to the enclosing task; the difference comes from that change, not new data.
  - 93 pairs occur in more than one session, up to 65 sessions for a single code.
  - So a code identifies a **kind** of error. Codes are numbered roughly in task order: task 1 uses 1–48, task 8 uses 259–283. Ranges overlap a little between tasks 2–3 and 5–7, and codes 90, 92, 124, 159, 238 and 239 occur under two tasks.
  - The ordering suggests a codebook enumerated per task. No codebook is released.
- **One code can mark several events.** In 39 (code, session) pairs the same code marks more than one event. Only 7 of those pairs have the marks on adjacent events, and the median gap is 16 events.
  - A repeated mark could be a recurrence or a continuation; the data can't tell them apart.
  - Per the stated definition, each (code, session) pair is **one error instance, with onset at the first marked event**. Later marks of the same code are ignored for matching.
- **Meaning of the suffixes**, from README and paper wording (an interpretation, not a definition):
  - `(time)`: the error is evident from *when* something happened (elapsed or abnormal timing).
  - `(sensor)`: the error is evident from *which* sensor fired.
  - Under the instance definition, the 820 error instances split into 567 `(time)` and 253 `(sensor)`.
- **Reconciling the three "194/212" figures:**
  - **194 files**: CE participants with at least one error mark (Phase 0 count over 328 files).
  - **194 codes**: distinct (task, code) pairs under Phase 0's enclosing-task rule. Its equality with the file count is a **coincidence**: 200 pairs under the step-label rule used here.
  - **212 type rows**: the error-type file, matching Das et al. Table II Study 1 (omission 71, substitution 7, irrelevant 9, inefficient 125). See Q4.
  - None of the three is the instance count. Under the definition above there are **820 error instances in 564 error-positive activity instances**.
- **The duplicated sessions** (CA###, CA###) carry **different** error codes in their two CE copies. This shows annotation was not deterministic per recording. Both persons are in dev, and I keep the lower CE ID.
- **72 error onsets are marked on `E002` experimenter events.** Example: `E002 START_INSTRUCT | error-124(sensor)` (dev, CA###). Because experimenter events are excluded inputs, matching uses the onset time, never the marked event as a feature.

---

## Q4. `ErrorTypes_AllActivities.csv` vs raw per-activity counts

| Activity | ErrorTypes rows | Raw error instances | Raw error-positive instances | `abnormal/` files | TestData rows labelled `?` |
|---|---:|---:|---:|---:|---:|
| sweep | 44 | 139 | 78 | 32 | 34 |
| meds | 13 | 65 | 55 | 12 | 13 |
| card | 2 | 92 | 58 | 2 | 2 |
| dvd | 7 | 146 | 84 | 43 | 88 |
| plants | 9 | 19 | 13 | 6 | 9 |
| phone | 0 | 50 | 48 | 0 | 0 |
| cook | 129 | 184 | 121 | 88 | 129 |
| outfit | 8 | 125 | 107 | 6 | 8 |
| **total** | **212** | 820 | 564 | 189 | 283 |

- **ErrorTypes does not match the raw counts for any activity.**
- It equals the `?`-labelled TestData rows for 5 of 7 activities (meds, card, plants, cook, outfit). It differs for sweep (44 vs 34) and dvd (7 vs 88).
- So ErrorTypes was derived from the curated `Data_IndividualActivities` subset, not from the full raw annotation.
- No row-level join was forced. Its type distribution must not be applied to the 820 raw instances.

---

## Q5. What is recoverable about each error without a codebook

For each instance:
- task (1–8, with the step list in `activitylist.txt`)
- code number and its `(time)`/`(sensor)` suffix
- the onset event's sensor ID and message
- onset time relative to task start
- usually a step label on the onset event: 271 of 570 dev instances (48%) have a same-task step label on the onset event itself
- the sensor *type* (motion, door, item, power, water)

531 of 570 dev onsets (93%) are on ambient sensors; the rest are on `E002`. Specific objects or locations behind sensor IDs (e.g. which cabinet is D007) are documented only on the floor-plan images, not in machine-readable form. The **behavior** ("what went wrong") is not recoverable.

Five dev examples (seed 20261202; full context in `data/phase1/dev_error_examples.txt`):

| Person | Task | Code | Onset | Onset event | Step label | What can be said |
|---|---|---|---|---|---|---|
| Example 1 | 1 Sweep & dust | error-1(time) and error-2(time) | 0.0 s | `M051 ON`, the task-start event | 1.2 (retrieve duster) | Two timing errors anchored to task start; no behavior known |
| Example 2 | 2 Medication dispenser | error-55(time) | 162 s | `I010 PRESENT` | 2.3 (fill dispenser) | Timing anomaly while filling the dispenser |
| Example 3 | 4 DVD + news clip | error-110(time); also 115 and 107 within 25 s | 162 s | `M002 ON` | 4.3 (read instructions by TV) | Several timing codes at the same location |
| Example 4 | 4 DVD + news clip | error-129(time) | 230 s | `M002 ON`; error-124(sensor) on `E002 START_INSTRUCT` 13 s later | none | An error code on an experimenter event |
| Example 5 | 4 DVD + news clip | error-115(time) | 33 s | `P001 1700` (power) | 4.4 (TV on) | TV power reading; younger adult |

---

## Q6. Sensor observability near onset (dev, exploratory)

- **97.7%** of dev error instances (557/570) have at least one discrete ambient event within ±10 s of the annotated onset. Participant-clustered bootstrap 95% CI: 96.3–99.0%. "Discrete ambient" excludes numeric power, water and temperature readings and the experimenter/prompt channels.
- This is **not evidence that errors are detectable.** The annotator placed onsets *on* sensor events, so nearby activity is nearly guaranteed by construction. It shows only that the label time is anchored to observable activity.
- **Omissions vs annotation time.** Omissions cannot be identified per instance, because types aren't linked (Q4). As a proxy I use the `(time)` instances (n = 371 in dev). For those, the gap from the previous discrete ambient event to the annotated onset has a median of 2.5 s and a 90th percentile of 24.1 s.
  - The annotator therefore placed time-based errors on a fresh event, not on the elapsed-time point at which the absence first became knowable.
  - The *earliest observable evidence* of an omission can come earlier, when a step's expected window passes, or later, when only task completion proves the step was skipped. It **cannot be measured with these labels**.
- **Treat this as an exploratory estimate with the CI above, not a performance ceiling.**

---

## Q7. Prompt events

**What the data show** (all CA sessions, aggregate):
- **1,678 events in 222 sessions.** Per session: mean 7.56, median 4.5, 90th percentile 16, maximum 33.
- **Kinds:**
  - 1,276 `AudioCues/*.wav`
  - 328 `MPEGII/*` video events (`.mpg` cues and short `L1/L2/L3.avi` videos)
  - 74 `<do>idle</do>`
- **Location.** 576 events fall inside a task's start/end bounds: task 9 has 210, 11 has 120, 12 has 87, 14 has 77, 16 has 31, 15 has 23, 13 has 17, 10 has 10, and task 6 has 1. The other 1,102 fall **between** annotated task bounds.
- **No prompt event falls inside any bounded instance of CE tasks 1–8** (0 of 1,773 dev instances). Prompts given during tasks 1–8, as PUCK reports, are **not in the released stream**.
- **Filename structure** (inferred from the data, not documented): `[K|L][cued activity 1–8][step][level][variant]`.
  - K = kitchen speaker, L = living-room speaker.
  - Task 9 uses `L1x`, 10 `K2x`, 11 `K3x`, 12 `L4x`, 13 `L5x`, 14 `K6x`, 15 `L7x`, 16 `K8x`/`L8x`.
  - Levels, from a raw text scan of all CA lines (counts include log lines outside the two prompt channels): digit 1 = 433 `.wav`, digit 2 = 960 `.wav`, digit 3 = 229 `.mpg` (video).
  - Short `L1/L2/L3.avi` files (205 matches in the same scan) look like whole-task instruction videos.
- **Episodes.** Grouping prompts within 60 s inside the same task gives 504 episodes, 350 of them inside tasks 9–16. Of all episodes, 257 are single events; the rest contain 2–28 events.
  - In a crude scan, the level sequences "1→2" (138), "1→2→3" (27) and "1→3" (19) occur.
- **Experimenter markers.** 110 prompt events fall within 30 s after an `E002 START_INSTRUCT` marker.

**What the literature says** (full texts read via NCBI BioC):
- **Seelye et al. 2013** (PMC4144192):
  - Their eight activities match CA tasks 9–16 exactly: light bulb, wash hands, countertops, phone call/recipe, laundry, oatmeal, file mail/bills, card game.
  - Prompts were pre-recorded. Of delivery: "an experimenter typed the appropriate prompt code into the computer".
  - Timing "was determined by the experimenter's clinical judgment", after an error, once the participant was not getting back on track.
  - Experimenters watched "live video of the participant".
  - There were three graded levels (indirect verbal, direct verbal, verbal plus video), each preceded by a beep. Up to 3 prompts per step.
  - Some participants "self-correct[ed]" before a prompt.
  - There is no statement about whether the logged time is initiation or completion.
- **PUCK** (Das et al., PMC4215554):
  - Tasks were the 8 uncued activities (CE tasks 1–8). Experimenters watched via webcams and delivered audio prompts "whenever necessary".
  - Triggers: steps from another activity, irrelevant steps, or elapsed time.
  - 128 participants; "prompts in 149 cases" over 38 recognizable steps, about 3.74% positive.
  - Labels were **step-level experimenter logs**, not timestamped stream events.

**Answers:**

| Question | Answer and evidence |
|---|---|
| Routine instructions or fixed "with cues" trials? | **Mixed.** Inside tasks 9–16, the level-coded `.wav`/`.mpg` cues are difficulty-contingent per Seelye. The short `L1–L3.avi` files and many between-task events look like routine instructions. "With cues" means cues were *available*, not scheduled. |
| Manual, automatic or scheduled? | **Manual**, by an experimenter typing a code (Seelye). The system logs the playback. |
| Graded levels? | **Yes**, 3 levels, visible in the filename level digit. |
| Several events per difficulty? | **Yes**: escalation sequences, and episodes of up to 28 events. |
| Timestamp = initiation or completion? | **Undocumented.** Most likely when playback was issued (a system log line); not verifiable. |
| Did the experimenter have information the sensors lack? | **Yes**: live video, plus clinical judgment. |
| Independent prompt episodes? | **About 350 within tasks 9–16** (60 s grouping), and 0 within tasks 1–8. |
| Can prompt information be isolated from model inputs? | **Yes.** The prompt channels (`Kitchen`, `LivingRoom`) and `E*` markers are separate sensor IDs and can be dropped. Physiological after-effects (the person moving after a cue) cannot be removed, which is why the analysis must censor at the first prompt. |

**Verdict on first-prompt anticipation:**
- **Not defensible as an endpoint for tasks 1–8.** No prompt events exist there in the release.
- **For tasks 9–16, it is only a weakly valid label:**
  - It encodes the judgment of an experimenter who could see the video, and whose timing deliberately waited for the participant to fail to self-correct.
  - Those tasks carry **no error annotations**, so the endpoint cannot be tied to the primary error labels.
  - About 350 episodes is feasible for a descriptive secondary analysis.
- **Recommendation:** exploratory secondary endpoint at most, restricted to tasks 9–16 with the trajectory censored at the first prompt, and never primary. The final decision belongs to the team before training.

---

## Q8. Error–prompt timing (dev, tasks 1–8)

- Dev error-positive instances: 390.
- Followed by a prompt within the same instance: **0**. Seconds from onset to next prompt: n/a.
- Occurring after a prompt within the same instance: **0**.
- Instances containing any prompt: **0 of 1,773**.

**Consequence:** the pre-prompt / post-prompt split is **empty for the primary endpoint**. The proposed pre-prompt sensitivity analysis is moot for tasks 1–8, and the draft protocol records this.

---

## Q9. Size, tokens, schedule and LLM cost

**Size.**
- Ambient events per bounded instance: median 65, 95th percentile 215, maximum 760.
- Duration: median 202 s, 95th percentile 593 s.
- A text rendering of one event per line (`+12.3s M017 ON`) gives a median of 1,061 characters per full instance and a 95th percentile of 3,618.
- At roughly 3 characters per token for this numeric-heavy text, that is a **median of ~354 tokens and a 95th percentile of ~1,206**. This is a character heuristic; it should be confirmed with `count_tokens` once API access exists.

**Schedule.** One prediction every 10 s from task start, including t = 0, over all bounded instances: **64,133 calls**, of which 44,651 are dev, 19,143 holdout and 339 quarantine. The summed causal prefix input is about 20.6 M tokens. A fixed instruction block of about 1,000 tokens per call adds about 64 M, for **about 85 M input tokens** in total.

**`GET /v1/models`: blocked.** There is no `ANTHROPIC_API_KEY`, no `ant` CLI credential and no `anthropic` SDK in this environment. Model IDs and parameters below come from the Claude API reference cached on 2026-11-03, **not from a live call**, and must be re-confirmed. The call needs only non-data access and can be made as soon as a key is provided.

| Model | $/MTok in / out | Cache read | Notes from reference |
|---|---|---|---|
| `claude-opus-5-5` | 4 / 20 | 0.20 | Thinking cannot be disabled; effort defaults to `medium`; `temperature` removed (400); no prefill; 1M context |
| `claude-sonnet-5-5` | 2 / 10 | 0.10 | Thinking off only via `between_tools`; non-default sampling → 400 |
| `claude-haiku-5-5` | 0.10 / 0.50 | n/a | Prices for prompts ≤ 100K |

**Estimates** (all 64,133 calls; output = thinking plus a short JSON score, assumed 100–400 tokens per call; latency not measured):

| Model | Standard | Batch API (−50%; valid because replay is offline) | Holdout share (30%) |
|---|---|---|---|
| Opus 5.5 | ≈ $470–$850 | ≈ $235–$425 | ≈ $140–$255 standard |
| Sonnet 5.5 | ≈ $235–$425 | ≈ $120–$215 | — |
| Haiku 5.5 | ≈ $12–$21 | ≈ $6–$11 | — |

**Caching caveat.** Prompt caching applies only above a model-dependent minimum prefix of 512–4,096 tokens. Instance prefixes (median ~354) are usually below it, so only the fixed instruction block could be cached, saving up to ≈ $240 on Opus.

**Latency** is unmeasured. Sequential 10-second replay is not a latency constraint, because evaluation is offline. Per-call latency for an online deployment must be measured on dev once a key exists.

**Model choice is not fixed**, pending a live `/v1/models` call and a dev pilot measuring tokens and latency.

---

## Q10. How prior work evaluated

| | Unit | Split / CV | Grouped by participant? |
|---|---|---|---|
| Das et al. 2016 (error detection) | Single sensor event; only the error-onset event is positive | Train on error-free participants, test on participants with errors; threshold tuned on "a randomly selected validation set" containing both classes | Train and test are disjoint participants. The validation draw is unspecified, possibly event-level. |
| Das et al. 2016 (error type) | Error sample (212) | 5-fold CV | Not stated; probably not |
| PUCK | Activity step (prompt vs no prompt) | 10-fold CV; SMOTE variant plus undersampling to 55% minority, apparently applied before CV | Not stated; folds appear random over steps, so the same participant can be in train and test |

None of these evaluated per activity instance, under an alert budget, or with participant-grouped CV throughout. Their numbers are not comparable to this protocol.

---

## Q11. Licence for derived text renderings

All five records are **CC-BY-4.0** (manifest). CC-BY-4.0 permits sharing and adaptation, including derived text renderings and model input/output caches, **provided** there is attribution (record DOIs and the Das et al. citation), a licence link, and an indication of changes.

Non-licence considerations remain for the team to decide:
- the data come from human participants;
- the cache would hold per-person event sequences;
- diagnosis codes would be linkable through IDs.

**Recommendation:** publishing the cache is licence-compatible, but strip person IDs to opaque hashes and publish no diagnosis column alongside it.
