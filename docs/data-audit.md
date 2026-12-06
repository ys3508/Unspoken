> **Public derivative** of `docs/data-audit.md` (main:docs/data-audit.md@9b9c741; original SHA-256 `20dbb6194863805c…`). Redactions: casas_participant_id x3; ce_participant_id x10; holdout_id_list x1; bare_holdout_ids x1. Wording and numbers are otherwise unchanged. The original is retained in the private research archive; see `RELEASE_MANIFEST.json`.

# Unspoken — Phase 0 Data Feasibility Audit

*Status: Phase 0 only. No frontend, no models, no synthetic data, no alert logic.*
*Audit date: 2026-12-02. Reproduce with `scripts/make_split.py` then `scripts/audit_datasets.py` (counts → `data/audit/audit_results.json`).*

Short names used below:

| Short | Zenodo record | Content |
|---|---|---|
| **ADL** | 15712834 | 5 scripted kitchen ADLs, separate no-error / scripted-error participants (2008) |
| **CE** | 15716889 | "cognitive_errors": 24-task sessions with event-level error annotations for tasks 1–8 (2009–2011) |
| **CA** | 15717153 (latest of 15713579) | "cognitive_assessment": 24-task sessions, task scores, diagnosis codes (2009–2011) |
| FL | 15708568 / 16343844 | free-living homes (inventory only) |

---

## 0. Headline findings and blockers

1. **CE and CA are the same people and the same recording sessions.** Each of the 328 CE raw files maps to one CA file, and 100% of a CE file's (time, sensor, message) events appear in that CA file. The two releases use different ID schemes: only 1 of 328 CE IDs equals its CA ID number. Two pairs of CE files (P###/P### and P###/P###) are near-duplicate copies of a single CA session, so CE holds **326 distinct sessions**. **Consequence:** CA cannot serve as an external test set for a model developed on CE, or the reverse. Splits must be made at the person level across both releases (§5). The mapping is saved in `data/splits/linkage_cognitive_errors_to_assessment.csv`.
2. **The CE errors were not injected.** The Zenodo title and description say participants "injected an error". The README's citation (Das et al. 2016) instead describes errors that occurred while older adults performed instructed activities. Experimenters noted them live over webcam, and an external annotator later placed them on sensor events. The linkage confirms this: CE sessions are ordinary CA protocol sessions (24 tasks, with diagnoses). I treat the CE errors as **naturally occurring errors during scripted tasks**, observed in a lab apartment.
3. **There is no public definition of what each error was.** Raw error labels are numeric codes (`error-37(sensor)`), grouped into 194 distinct codes across tasks 1–8. No codebook mapping a code to a concrete behavior ("what went wrong") is included. `ErrorTypes_AllActivities.csv` gives a type (omission, substitution, irrelevant, inefficient) for 212 error instances, but it has **no participant ID or code**, and its time columns are normalized, so it cannot be joined back to the codes (a join was attempted; only about 22 of 212 rows matched, ambiguously). **A consequence rubric cannot be written from the released data alone.** The full list of codes with counts is in §3.4; the meaning of each code must come from the CASAS authors.
4. **Self-correction is not annotated in any public record.** The count is 0 (§3.6). The paper's Study 2 has an "Error Detection" type (22 samples) that corresponds to self-correction, but Study 2 is not in these releases.
5. **CA has no error labels at all.** It has only task-level quality scores (tasks 1–8), Day-Out-Task accuracy and sequencing scores, activity start/end/`incomplete` markers, and step-level labels (§3.5).
6. **Leakage hazards are present in the raw streams.** These are not ambient sensors:
   - Experimenter instruction markers: `E002 START_INSTRUCT` (39,167) and `STOP_INSTRUCT` (8,202).
   - System-delivered prompts (`Kitchen` / `LivingRoom` events playing `AudioCues/*.wav` and `MPEGII/*.avi`): 1,678 events in 222 sessions, delivered "when needed".

   Both directly encode protocol state or caregiver judgment and must be excluded from features (§4.4).
7. **Pre-split exposure.** Before the split existed, I inadvertently printed about 33 rows of CA `activityscores.txt` (mostly `?`), which included 12 IDs now in holdout: [list withheld in public derivative]. Only three of these IDs had non-missing values. I also printed 2 normal-class feature rows of CE `cook/trainData.csv` for P### (→ CA###, holdout). No error annotation, raw sensor stream or diagnosis of a holdout person was printed. Everything printed after the split is dev-only.

---

## 1. Dataset inventory

Details on files, checksums, versions and licenses are in `docs/data-manifest.md`.

### 1.1 Counts

| | ADL (15712834) | CE (15716889) | CA (15717153) |
|---|---|---|---|
| Participant IDs | 44 (24 in `adl_noerror`, 20 in `adl_error`, **disjoint**) | 328 files → 326 distinct sessions | 400 IDs in `diagnosis.txt`; 350 non-empty data files, 50 empty |
| Zenodo says | "20 participants" | "328" | "**179** participants" (does not match 400/350; 179 may be the Dawadi et al. Day-Out-Task subset, not verified) |
| Sessions / files | 220 (44 × 5 tasks) | 328 raw sessions + per-activity cuts | 350 non-empty sessions |
| Activities | 5 (phone call, wash hands, cook oatmeal, eat + medicine, clean) | 24-task protocol; errors annotated for tasks 1–8 | 24 (8 uncued, 8 cued, 8 interwoven Day-Out-Task) |
| Sensor events | 11,586 | 1,490,443 | 1,583,494 |
| Distinct sensor IDs | 30 | 316 | 315 |
| Recording dates | 2008-02-26 → 2008-06-09 | 2009-03 → 2011-07 | no dates in files (time only) |
| Floor plan | `Chinook.png`, `Chinook_Cabinet.png` | `Chinook.jpg` | `Chinook.jpg` (new in v15717153), `sensorlayout.png` |

The release does **not** include participant age, sex or education. CA gives only the diagnosis code.

### 1.2 Sensor types (event counts)

- **ADL** (old Chinook layout, 2-digit IDs):
  - `M01–M26` motion: 7,650
  - `AD1-A`/`AD1-B` sink water and `AD1-C` burner (analog): 2,934
  - `I01–I09` item presence (oatmeal, raisins, sugar, bowl, spoon, medicine container, pot, phone book): 571
  - `D01` cabinet door: 337
  - `asterisk` phone use: 86
  - `E01` experimenter instruction marker: 8
- **CE / CA** (re-instrumented Chinook, 3-digit IDs; CA counts shown):
  - `M` motion: 1,182,935
  - `MA` area motion: 69,097
  - `LS` light level: 46,582
  - `P` power: 116,464
  - `A` analog water/burner: 53,788
  - `E` experimenter: 51,781
  - `D` door: 23,915
  - `T` temperature: 17,709
  - `SS` item-shake (MOVED/STILL): 8,209
  - `I` item: 6,057
  - `LL`, `L` lights: 2,348 and 1,083
  - Battery `BATP`/`BATV`
  - `Kitchen`/`LivingRoom` (system prompt playback)
  - `unknown`, plus a few malformed IDs
  - The Zenodo text lists only M/I/D/P/T/BAT. The `SS`, `LS`, `MA`, `E`, `A` and prompt channels are undocumented.
- **ADL vs CE/CA:** the sensor naming and layout differ (`M17` vs `M017`, `AD1-A` vs `A001`), and the recordings are a year apart. No ADL event appears in CE or CA.

### 1.3 Collection procedure, as stated by the sources

- **ADL:**
  - Each participant performed 5 scripted tasks in the CASAS Chinook apartment.
  - The `adl_error` group was told to make one specific scripted error per task:
    - dial a wrong number and redial
    - leave the water running
    - leave the burner on
    - forget the medicine container
    - clean without water
  - Each file is a single task, so task boundaries are the file boundaries.
- **CA/CE:**
  - Each participant completed 24 tasks in the apartment.
    - Tasks 1–8: uncued.
    - Tasks 9–16: cued "when needed". The cues are recorded in the stream as audio/video prompt events.
    - Tasks 17–24: an interwoven Day-Out-Task.
  - Per Das et al. 2016, clinically trained psychologists watched over a webcam and noted errors and their times.
  - An external annotator then marked activity start/end and error timing on the sensor stream.
  - Inter-annotator consistency for activity annotations was "roughly 80%".

### 1.4 Representative raw records (dev split only; more in `data/audit/dev_examples.txt`)

ADL `adl_noerror/p01.t3.csv` (dev):
```
date,time,sensor,message
2008-02-27,12:50:43.533263,M17,ON
2008-02-27,12:50:56.242,I07,ABSENT
2008-02-27,12:51:01.601718,D01,OPEN
2008-02-27,12:51:25.4324,AD1-C,0.0338677
```
CE `RawData/P###.txt` (dev, linked to CA###). The activity start and two error codes sit on the same event:
```
2009-03-30 09:50:20.002694	M043	ON
2009-03-30 09:50:20.470449	M051	ON	1-start,1.1	error-1(time),error-2(time)
2009-03-30 09:50:20.652199	P###	8181
2009-03-30 09:50:20.085172	M017	OFF            <- timestamps not monotonic
```
CA `data/136.txt` (dev, diagnosis 1 = dementia). This is the start of task 7, with step labels `7.1`; an experimenter event appears inside the task:
```
13:44:21.073373 D007 OPEN 7-start,7.1
13:44:24.026197 M017 ON 7.1
13:44:29.089433 D007 CLOSE 7.1
13:44:54.039362 P### 2496
13:46:42.030469 E002 CLOSE
```
CE `ErrorAnnotation.csv` (dev rows):
```
ParticipantID,ActivityID,Sensor,SensorStatus,Error(s)
1,1,M051,ON,error-1(time);error-2(time)
1,1,M015,ON,error-37(sensor)
1,3,M014,ON,error-92(time)
```
CE `Data_IndividualActivities/cook/P###-TestData.csv` (dev). **The header is misaligned with the values**: the column labelled `ValidSensorEvent#` holds about 28,961 (ms from start), `TimeSpentFromBegin` holds 0.0208 (support), and `EventTime` holds 0.26 (a probability):
```
ParticipantID,Activity,SensorID,SensorEvent,ValidSensorEvent#,TimeSpentFromBegin,Support,EventNumProb,EventTime,EventPause,SensorPause,...,Class
P###,cook,D015,[2009-03-30 10:11:19.070159 D015 OPEN],28961,0.0208,6,0.979,0.261,4238,0,...,?
```

### 1.5 Data-quality issues found

- Merged lines (a missing newline puts two events on one line), 53 unparseable CA lines, and non-monotonic timestamps within a second.
- A BOM, and an `aaQA` prefix on one CE first line.
- Misspelled experimenter messages (`STOP_INSRUCT`, `START_INST`).
- CA has 50 empty files, and its rows carry no date.
- CE: 12 error annotations fall outside any annotated task, and 1 token (`error-124`) has no detection mode.
- `card` folder: 158 normal files, 2 abnormal files, but 105 TestData files. `phone` has 0 abnormal files. `outfit` has 6 abnormal files but 151 TestData files.

---

## 2. Labels and ground truth

### 2.1 ADL (15712834)

- Labels are **file level only**. The file name gives the task (`tT`), and the folder gives no-error vs scripted-error.
- There are no event-level timestamps for the error, no start/end markers (each file *is* the task), no step labels, and no annotation of whether the error was completed, persisted or was corrected.
- Every `adl_error` file is supposed to contain exactly the one scripted error for its task. This is asserted by the protocol, **not** verified per file.
- Counts: no-error 24 participants × 5 = 120 files; error 20 × 5 = 100 files.
- The two groups are **different people**, so within-person error-vs-normal comparisons are impossible.

### 2.2 CE (15716889): the only event-level error labels

- **Format.** A raw-stream token `error-<code>(time|sensor)` sits on a single sensor event. `(time)` means the error is evident from abnormal timing; `(sensor)` means it is evident from an unexpected sensor.
- **What the label marks.**
  - The README says "sensor events at which errors were *detected*".
  - The paper says "An error label is assigned to a single sensor event and indicates the *beginning* of an error".
  - So the label is the annotator's best sensor-event proxy for onset. It is not a true behavioral onset, and it is not an interval.
- **Counts across all data.**
  - 885 error annotations in the raw files: 571 `(time)` and 314 `(sensor)`. 35 events carry more than one code.
  - 194 participants have at least 1 error annotation; 134 have none.
  - 194 distinct (task, code) pairs.
- **`ErrorAnnotation.csv`** has 723 rows for 191 participants and 170 distinct (task, code) pairs. Raw contains 24 pairs that the CSV lacks; the CSV has none that raw lacks. **The raw files are the more complete source.**
- **`ErrorTypes_AllActivities.csv`** has 212 rows:
  - by type: omission 71, substitution 7, irrelevant-action 9, inefficient-action 125
  - by activity: cook 129, sweep 44, meds 13, plants 9, outfit 8, dvd 7, card 2
  - These match Das et al. Table II (Study 1) exactly.
  - The file has no participant ID and no code, so these types cannot be attached to individual errors.
- **Error definitions** (paper Table II; Zenodo description):
  - *Omission*: a necessary step is not performed.
  - *Substitution*: an alternate object, or the correct object with an incorrect gesture, is used.
  - *Irrelevant action*: an action unrelated to the activity and unnecessary for completing it.
  - *Inefficient action*: an action that slows down or compromises efficiency.
  - These are **broad categories, not consequences.**

Error annotations by task:

| Task | Annotations | Distinct codes | Participants with ≥1 |
|---|---:|---:|---:|
| 1 Sweep & dust | 140 | 32 | 78 |
| 2 Fill medication dispenser | 64 | 20 | 53 |
| 3 Birthday card + check | 92 | 25 | 58 |
| 4 Find DVD, watch news clip | 183 | 32 | 84 |
| 5 Water plants | 20 | 15 | 12 |
| 6 Answer phone (questions on clip) | 48 | 10 | 48 |
| 7 Prepare soup (microwave) | 202 | 42 | 121 |
| 8 Pick interview outfit | 124 | 18 | 104 |

Participants by diagnosis (via the CE→CA link):

| Diagnosis code | All CE participants | With ≥1 error annotation |
|---|---:|---:|
| 1 dementia | 16 | 11 |
| 2 MCI | 54 | 29 |
| 7 watch/at risk | 27 | 18 |
| 6 other medical | 17 | 6 |
| 5 old-old 75+ | 39 | 27 |
| 4 young-old 60–74 | 81 | 49 |
| 3 middle age 45–59 | 31 | 20 |
| 8 younger adult | 52 | 32 |
| 9 younger adult, ESL | 10 | 2 |
| 10 not available | 1 | 0 |

Younger and healthy older adults also make annotated errors. An annotated error is **not** a marker of impairment.

### 2.3 CA (15717153)

- **Error labels: none.** There are 0 error tokens in 350 sessions. Errors are captured only as task-level scores.
- **Diagnosis codes** (all 400 IDs / 350 non-empty sessions):

  | Code | Group | All IDs | Non-empty sessions |
  |---:|---|---:|---:|
  | 1 | dementia | 36 | 20 |
  | 2 | MCI | 59 | 56 |
  | 3 | middle age 45–59 | 37 | 31 |
  | 4 | young-old 60–74 | 83 | 81 |
  | 5 | old-old 75+ | 44 | 39 |
  | 6 | other medical | 19 | 17 |
  | 7 | watch/at risk | 30 | 28 |
  | 8 | younger adult | 78 | 66 |
  | 9 | younger adult, ESL | 13 | 11 |
  | 10 | not available | 1 | 1 |

- **Scores** (`activityscores.txt`, 388 rows):
  - Task 1–8 scores are present for 336–340 participants each, with values 1–6.
  - **No document defines the scale or its direction.** Values seen across all cells: 1 ×1,527, 2 ×537, 4 ×487, 3 ×94, 5 ×58, 6 ×5, `?` ×396.
  - The sum for tasks 1–8 is present for 346 participants.
  - Day-Out-Task accuracy (range 3–29) and sequencing (0–14) are present for 210 participants.
  - Complete task 1–8 scores by diagnosis: dementia 16, MCI 56, young-old 83, younger adult 55, and so on (see JSON).
- **Activity boundaries.**
  - Every task has `N-start` / `N-end` markers. Sessions with both: 309–343 for tasks 1–16, and 172–221 for tasks 17–24.
- **Abandonment / incompleteness.**
  - A `N-incomplete` or `N-start,incomplete` marker appears **only for the Day-Out-Task (17–24)**: task 17 ×48, 18 ×29, 19 ×12, 20 ×28, 21 ×52, 22 ×33, 23 ×36, 24 ×6.
  - Totals by diagnosis: MCI 74, watch 28, dementia 27, young-old 47, old-old 20, middle-aged 18, younger adult 16, other medical 11, ESL 2, NA 1.
  - Whether "incomplete" means abandonment, a time-out, or an experimenter stop is **not documented**.
- **Step labels.** `task.step` tokens appear on sensor events for tasks 1–16, matching the numbered steps in `activitylist.txt`; for example task 1 has steps 1–10. The steps are labelled even when performed out of order.

### 2.4 Explicit annotation of outcomes

| Outcome | ADL | CE | CA |
|---|---|---|---|
| Successful completion | implied by folder (`adl_noerror`) | implied by absence of error codes; `N-end` | `N-end` and task score |
| Persistent (uncorrected) error | scripted by design, not annotated | **not annotated** (single onset event; no end or persistence) | not annotated |
| Self-correction | no | **no** (0 tokens) | no (0 tokens) |
| Abandonment | no | `incomplete` markers inherited from CA (DOT only) | `incomplete`, DOT tasks 17–24 only, meaning undocumented |
| Specific consequence | implicit in the scripted error text (e.g. burner left on) | **no**: numeric codes only, plus broad types without linkage | no |

---

## 3. Feasibility of real-time detection

### 3.1 Activity start / end

- CA/CE: yes, at the event level, from annotator markers (§2.3).
- ADL: yes, but only trivially, because each file is one task.
- These markers are **oracle segmentation**. A deployed system would need online activity recognition to find them.

### 3.2 Earliest observable evidence

- In CE, the annotated event is, by construction, the earliest sensor event the annotator judged to reveal the error.
- Offsets from task start to annotated error (seconds, median [min–max]):

  | Task | n | Median s | Range s |
  |---|---:|---:|---|
  | 1 | 140 | 104 | 0–762 |
  | 2 | 64 | 121 | 0–410 |
  | 3 | 92 | 172 | 0–845 |
  | 4 | 183 | 159 | 0–987 |
  | 5 | 20 | 27 | 0–178 |
  | 6 | 48 | 119 | 1–266 |
  | 7 | 202 | 249 | 0–778 |
  | 8 | 124 | 39 | 7–202 |

- Of annotated errors with both task bounds, 864 fall before the task's `end` marker and 9 at or after it.
- Relative to task duration: the median position is 0.61; 41.6% fall in the first half and **23.6% in the last 10%**.

### 3.3 Errors not detectable until completion

- Many `(time)` errors (571 of 885) are judged from elapsed time. They can be flagged only once enough time has passed, and some only at the end of the task.
- About 24% of annotations sit in the final 10% of the task.
- Omissions are, by nature, provable only once the step's window has closed or the task has ended. Examples include ADL "medicine container not brought" and "burner not turned off".
- Because CE codes are undefined, omission cannot be identified per code. Type information exists only in aggregate (71 omissions in the 212-row file).

### 3.4 Complete list of distinct concrete error instances (CE, all data)

- "What went wrong" is **not available** for any code; the codebook is not in the release.
- Each row is one (task, code). Counts are annotations and distinct participants, with the dev/holdout split and the participants' diagnosis codes.
- Abbreviations: Dem = dementia, MCI, Risk = watch/at-risk, OthMed = other medical, 75+, 60-74, 45-59, Young, YoungESL, NA.
- This list is the input for the consequence rubric. Each code must first be resolved to a behavior with the data owners.

| Task | Code | Annotations | Participants | Dev / Holdout | By diagnosis |
|---|---:|---:|---:|---|---|
| 1 Sweep & dust | error-1 | 20 | 20 | 13 / 7 | Dem 5, MCI 4, Risk 2, 75+ 4, 60-74 2, 45-59 1, Young 2 |
| 1 Sweep & dust | error-2 | 8 | 8 | 7 / 1 | Dem 2, MCI 2, 60-74 3, Young 1 |
| 1 Sweep & dust | error-3 | 2 | 2 | 2 / 0 | Dem 2 |
| 1 Sweep & dust | error-4 | 17 | 17 | 12 / 5 | Dem 2, MCI 2, Risk 2, OthMed 1, 75+ 2, 60-74 4, 45-59 1, Young 3 |
| 1 Sweep & dust | error-5 | 14 | 14 | 11 / 3 | Dem 1, MCI 3, Risk 1, OthMed 1, 75+ 2, 60-74 2, 45-59 1, Young 3 |
| 1 Sweep & dust | error-7 | 2 | 2 | 2 / 0 | Risk 1, 60-74 1 |
| 1 Sweep & dust | error-8 | 2 | 2 | 1 / 1 | MCI 1, Risk 1 |
| 1 Sweep & dust | error-9 | 10 | 10 | 7 / 3 | Dem 1, MCI 1, Risk 2, OthMed 1, 75+ 3, 60-74 1, Young 1 |
| 1 Sweep & dust | error-10 | 3 | 3 | 2 / 1 | MCI 1, Risk 1, Young 1 |
| 1 Sweep & dust | error-11 | 5 | 5 | 4 / 1 | Dem 1, MCI 1, Risk 1, 75+ 1, Young 1 |
| 1 Sweep & dust | error-12 | 1 | 1 | 1 / 0 | Dem 1 |
| 1 Sweep & dust | error-14 | 2 | 2 | 2 / 0 | Dem 1, MCI 1 |
| 1 Sweep & dust | error-15 | 1 | 1 | 1 / 0 | MCI 1 |
| 1 Sweep & dust | error-17 | 1 | 1 | 1 / 0 | 60-74 1 |
| 1 Sweep & dust | error-18 | 1 | 1 | 1 / 0 | Dem 1 |
| 1 Sweep & dust | error-19 | 9 | 9 | 7 / 2 | Dem 1, MCI 2, Risk 1, 75+ 1, 60-74 3, 45-59 1 |
| 1 Sweep & dust | error-20 | 1 | 1 | 1 / 0 | 60-74 1 |
| 1 Sweep & dust | error-21 | 22 | 22 | 17 / 5 | Dem 2, MCI 3, Risk 4, 60-74 9, Young 4 |
| 1 Sweep & dust | error-23 | 1 | 1 | 1 / 0 | 75+ 1 |
| 1 Sweep & dust | error-32 | 1 | 1 | 0 / 1 | YoungESL 1 |
| 1 Sweep & dust | error-35 | 1 | 1 | 1 / 0 | 75+ 1 |
| 1 Sweep & dust | error-36 | 2 | 2 | 2 / 0 | MCI 1, 60-74 1 |
| 1 Sweep & dust | error-37 | 1 | 1 | 1 / 0 | Dem 1 |
| 1 Sweep & dust | error-38 | 2 | 2 | 2 / 0 | Dem 1, Risk 1 |
| 1 Sweep & dust | error-39 | 1 | 1 | 1 / 0 | 60-74 1 |
| 1 Sweep & dust | error-40 | 2 | 2 | 2 / 0 | 60-74 2 |
| 1 Sweep & dust | error-41 | 2 | 1 | 0 / 1 | MCI 1 |
| 1 Sweep & dust | error-42 | 2 | 2 | 2 / 0 | OthMed 1, 75+ 1 |
| 1 Sweep & dust | error-44 | 1 | 1 | 1 / 0 | YoungESL 1 |
| 1 Sweep & dust | error-45 | 1 | 1 | 0 / 1 | Young 1 |
| 1 Sweep & dust | error-47 | 1 | 1 | 1 / 0 | 75+ 1 |
| 1 Sweep & dust | error-48 | 1 | 1 | 1 / 0 | 60-74 1 |
| 2 Fill medication dispenser | error-50 | 10 | 10 | 8 / 2 | Dem 4, MCI 3, Risk 1, 75+ 2 |
| 2 Fill medication dispenser | error-51 | 3 | 3 | 2 / 1 | MCI 1, 75+ 1, Young 1 |
| 2 Fill medication dispenser | error-52 | 3 | 3 | 2 / 1 | Dem 2, MCI 1 |
| 2 Fill medication dispenser | error-53 | 8 | 8 | 7 / 1 | Dem 1, MCI 2, OthMed 1, 75+ 2, 60-74 1, 45-59 1 |
| 2 Fill medication dispenser | error-54 | 1 | 1 | 0 / 1 | MCI 1 |
| 2 Fill medication dispenser | error-55 | 19 | 18 | 16 / 2 | Dem 2, MCI 4, Risk 2, OthMed 1, 75+ 3, 60-74 4, 45-59 2 |
| 2 Fill medication dispenser | error-56 | 3 | 3 | 3 / 0 | Dem 1, 60-74 1, Young 1 |
| 2 Fill medication dispenser | error-60 | 1 | 1 | 1 / 0 | MCI 1 |
| 2 Fill medication dispenser | error-61 | 1 | 1 | 1 / 0 | 60-74 1 |
| 2 Fill medication dispenser | error-63 | 2 | 2 | 0 / 2 | MCI 1, YoungESL 1 |
| 2 Fill medication dispenser | error-65 | 3 | 3 | 2 / 1 | MCI 1, 60-74 1, Young 1 |
| 2 Fill medication dispenser | error-66 | 1 | 1 | 1 / 0 | MCI 1 |
| 2 Fill medication dispenser | error-69 | 2 | 2 | 1 / 1 | MCI 1, 60-74 1 |
| 2 Fill medication dispenser | error-70 | 1 | 1 | 1 / 0 | Risk 1 |
| 2 Fill medication dispenser | error-73 | 1 | 1 | 0 / 1 | Dem 1 |
| 2 Fill medication dispenser | error-74 | 1 | 1 | 1 / 0 | Young 1 |
| 2 Fill medication dispenser | error-75 | 1 | 1 | 1 / 0 | 75+ 1 |
| 2 Fill medication dispenser | error-76 | 1 | 1 | 1 / 0 | Risk 1 |
| 2 Fill medication dispenser | error-78 | 1 | 1 | 1 / 0 | 75+ 1 |
| 2 Fill medication dispenser | error-124 | 1 | 1 | 1 / 0 | MCI 1 |
| 3 Birthday card + check | error-68 | 1 | 1 | 1 / 0 | MCI 1 |
| 3 Birthday card + check | error-79 | 4 | 4 | 2 / 2 | Dem 2, MCI 2 |
| 3 Birthday card + check | error-80 | 11 | 11 | 8 / 3 | Dem 3, MCI 2, OthMed 1, 75+ 2, 60-74 2, Young 1 |
| 3 Birthday card + check | error-81 | 1 | 1 | 1 / 0 | MCI 1 |
| 3 Birthday card + check | error-82 | 7 | 7 | 6 / 1 | Dem 2, 75+ 1, 60-74 2, Young 2 |
| 3 Birthday card + check | error-83 | 3 | 3 | 3 / 0 | Dem 1, MCI 1, Risk 1 |
| 3 Birthday card + check | error-84 | 5 | 5 | 4 / 1 | Dem 2, MCI 1, 60-74 2 |
| 3 Birthday card + check | error-85 | 6 | 6 | 4 / 2 | Dem 1, MCI 1, 75+ 1, Young 3 |
| 3 Birthday card + check | error-86 | 3 | 3 | 1 / 2 | Dem 1, Young 2 |
| 3 Birthday card + check | error-87 | 2 | 2 | 1 / 1 | Young 2 |
| 3 Birthday card + check | error-88 | 1 | 1 | 0 / 1 | YoungESL 1 |
| 3 Birthday card + check | error-89 | 1 | 1 | 0 / 1 | Dem 1 |
| 3 Birthday card + check | error-90 | 1 | 1 | 0 / 1 | Young 1 |
| 3 Birthday card + check | error-91 | 14 | 14 | 9 / 5 | Dem 2, MCI 2, 75+ 1, 60-74 5, 45-59 1, Young 3 |
| 3 Birthday card + check | error-92 | 3 | 3 | 2 / 1 | Dem 2, MCI 1 |
| 3 Birthday card + check | error-93 | 16 | 16 | 12 / 4 | Dem 2, MCI 6, Risk 1, OthMed 1, 75+ 2, 60-74 2, 45-59 2 |
| 3 Birthday card + check | error-95 | 4 | 4 | 4 / 0 | Dem 1, MCI 2, 60-74 1 |
| 3 Birthday card + check | error-96 | 1 | 1 | 1 / 0 | 60-74 1 |
| 3 Birthday card + check | error-97 | 2 | 2 | 1 / 1 | Dem 1, YoungESL 1 |
| 3 Birthday card + check | error-99 | 1 | 1 | 1 / 0 | 60-74 1 |
| 3 Birthday card + check | error-100 | 1 | 1 | 1 / 0 | Dem 1 |
| 3 Birthday card + check | error-101 | 1 | 1 | 1 / 0 | MCI 1 |
| 3 Birthday card + check | error-102 | 1 | 1 | 0 / 1 | YoungESL 1 |
| 3 Birthday card + check | error-105 | 1 | 1 | 0 / 1 | Dem 1 |
| 3 Birthday card + check | error-124 | 1 | 1 | 0 / 1 | YoungESL 1 |
| 4 Find DVD, watch news clip | error-106 | 5 | 5 | 4 / 1 | Dem 4, MCI 1 |
| 4 Find DVD, watch news clip | error-107 | 5 | 5 | 4 / 1 | Dem 2, MCI 2, Risk 1 |
| 4 Find DVD, watch news clip | error-108 | 1 | 1 | 1 / 0 | Dem 1 |
| 4 Find DVD, watch news clip | error-109 | 1 | 1 | 1 / 0 | Dem 1 |
| 4 Find DVD, watch news clip | error-110 | 5 | 5 | 4 / 1 | Dem 1, MCI 3, Risk 1 |
| 4 Find DVD, watch news clip | error-111 | 11 | 11 | 9 / 2 | Dem 4, MCI 5, 75+ 2 |
| 4 Find DVD, watch news clip | error-112 | 10 | 10 | 7 / 3 | Dem 1, MCI 5, OthMed 1, 75+ 1, 45-59 1, Young 1 |
| 4 Find DVD, watch news clip | error-113 | 1 | 1 | 1 / 0 | 45-59 1 |
| 4 Find DVD, watch news clip | error-114 | 1 | 1 | 1 / 0 | 60-74 1 |
| 4 Find DVD, watch news clip | error-115 | 31 | 31 | 22 / 9 | Dem 4, MCI 5, Risk 3, OthMed 2, 75+ 6, 60-74 7, 45-59 1, Young 3 |
| 4 Find DVD, watch news clip | error-117 | 1 | 1 | 1 / 0 | Dem 1 |
| 4 Find DVD, watch news clip | error-120 | 1 | 1 | 0 / 1 | 60-74 1 |
| 4 Find DVD, watch news clip | error-122 | 1 | 1 | 1 / 0 | MCI 1 |
| 4 Find DVD, watch news clip | error-123 | 4 | 4 | 2 / 2 | Dem 1, MCI 2, Risk 1 |
| 4 Find DVD, watch news clip | error-124 | 62 | 26 | 13 / 13 | Dem 5, MCI 6, Risk 4, OthMed 1, 75+ 5, 60-74 5 |
| 4 Find DVD, watch news clip | error-125 | 3 | 3 | 2 / 1 | MCI 1, OthMed 1, 75+ 1 |
| 4 Find DVD, watch news clip | error-126 | 1 | 1 | 1 / 0 | 75+ 1 |
| 4 Find DVD, watch news clip | error-127 | 1 | 1 | 1 / 0 | 75+ 1 |
| 4 Find DVD, watch news clip | error-129 | 3 | 3 | 2 / 1 | MCI 1, 75+ 2 |
| 4 Find DVD, watch news clip | error-132 | 2 | 2 | 1 / 1 | 60-74 2 |
| 4 Find DVD, watch news clip | error-133 | 2 | 2 | 2 / 0 | 75+ 1, 60-74 1 |
| 4 Find DVD, watch news clip | error-136 | 4 | 4 | 2 / 2 | MCI 1, Risk 1, 60-74 1, Young 1 |
| 4 Find DVD, watch news clip | error-137 | 2 | 2 | 1 / 1 | 60-74 2 |
| 4 Find DVD, watch news clip | error-138 | 1 | 1 | 1 / 0 | 60-74 1 |
| 4 Find DVD, watch news clip | error-139 | 1 | 1 | 1 / 0 | 75+ 1 |
| 4 Find DVD, watch news clip | error-140 | 1 | 1 | 0 / 1 | 75+ 1 |
| 4 Find DVD, watch news clip | error-141 | 1 | 1 | 0 / 1 | MCI 1 |
| 4 Find DVD, watch news clip | error-142 | 12 | 10 | 5 / 5 | Dem 1, MCI 3, Risk 1, OthMed 1, 75+ 2, 60-74 2 |
| 4 Find DVD, watch news clip | error-143 | 3 | 3 | 3 / 0 | Dem 1, MCI 1, OthMed 1 |
| 4 Find DVD, watch news clip | error-144 | 3 | 3 | 2 / 1 | Dem 1, MCI 1, Risk 1 |
| 4 Find DVD, watch news clip | error-145 | 1 | 1 | 1 / 0 | 60-74 1 |
| 4 Find DVD, watch news clip | error-146 | 2 | 2 | 2 / 0 | 60-74 1, 45-59 1 |
| 5 Water plants | error-147 | 2 | 2 | 2 / 0 | Dem 2 |
| 5 Water plants | error-148 | 1 | 1 | 1 / 0 | Dem 1 |
| 5 Water plants | error-149 | 1 | 1 | 0 / 1 | Dem 1 |
| 5 Water plants | error-150 | 3 | 3 | 3 / 0 | Dem 3 |
| 5 Water plants | error-151 | 1 | 1 | 1 / 0 | 45-59 1 |
| 5 Water plants | error-152 | 1 | 1 | 0 / 1 | MCI 1 |
| 5 Water plants | error-153 | 1 | 1 | 1 / 0 | Dem 1 |
| 5 Water plants | error-155 | 1 | 1 | 1 / 0 | Dem 1 |
| 5 Water plants | error-157 | 1 | 1 | 0 / 1 | Young 1 |
| 5 Water plants | error-159 | 2 | 1 | 1 / 0 | Dem 1 |
| 5 Water plants | error-160 | 1 | 1 | 1 / 0 | MCI 1 |
| 5 Water plants | error-161 | 1 | 1 | 1 / 0 | MCI 1 |
| 5 Water plants | error-162 | 1 | 1 | 0 / 1 | 60-74 1 |
| 5 Water plants | error-164 | 2 | 1 | 1 / 0 | Dem 1 |
| 5 Water plants | error-167 | 1 | 1 | 1 / 0 | 60-74 1 |
| 6 Answer phone (questions on clip) | error-168 | 4 | 4 | 1 / 3 | MCI 1, Risk 1, 75+ 1, 60-74 1 |
| 6 Answer phone (questions on clip) | error-169 | 1 | 1 | 1 / 0 | Dem 1 |
| 6 Answer phone (questions on clip) | error-170 | 21 | 21 | 16 / 5 | MCI 3, Risk 1, OthMed 1, 75+ 5, 60-74 6, 45-59 1, Young 4 |
| 6 Answer phone (questions on clip) | error-171 | 1 | 1 | 0 / 1 | 75+ 1 |
| 6 Answer phone (questions on clip) | error-172 | 15 | 15 | 8 / 7 | MCI 4, Risk 3, 75+ 4, 60-74 2, Young 1, YoungESL 1 |
| 6 Answer phone (questions on clip) | error-174 | 1 | 1 | 1 / 0 | Dem 1 |
| 6 Answer phone (questions on clip) | error-175 | 2 | 2 | 2 / 0 | MCI 1, 60-74 1 |
| 6 Answer phone (questions on clip) | error-176 | 1 | 1 | 0 / 1 | Young 1 |
| 6 Answer phone (questions on clip) | error-178 | 1 | 1 | 1 / 0 | OthMed 1 |
| 6 Answer phone (questions on clip) | error-179 | 1 | 1 | 0 / 1 | Risk 1 |
| 7 Prepare cup of soup (microwave) | error-118 | 1 | 1 | 1 / 0 | OthMed 1 |
| 7 Prepare cup of soup (microwave) | error-159 | 2 | 1 | 1 / 0 | Dem 1 |
| 7 Prepare cup of soup (microwave) | error-181 | 8 | 8 | 4 / 4 | MCI 3, 75+ 4, 60-74 1 |
| 7 Prepare cup of soup (microwave) | error-182 | 2 | 2 | 2 / 0 | MCI 1, Young 1 |
| 7 Prepare cup of soup (microwave) | error-183 | 4 | 4 | 3 / 1 | MCI 2, Risk 1, 60-74 1 |
| 7 Prepare cup of soup (microwave) | error-184 | 1 | 1 | 1 / 0 | Dem 1 |
| 7 Prepare cup of soup (microwave) | error-185 | 3 | 3 | 2 / 1 | 75+ 1, 60-74 1, 45-59 1 |
| 7 Prepare cup of soup (microwave) | error-186 | 1 | 1 | 1 / 0 | 75+ 1 |
| 7 Prepare cup of soup (microwave) | error-187 | 1 | 1 | 0 / 1 | 60-74 1 |
| 7 Prepare cup of soup (microwave) | error-188 | 34 | 34 | 18 / 16 | Dem 2, MCI 9, Risk 2, 75+ 3, 60-74 12, 45-59 1, Young 5 |
| 7 Prepare cup of soup (microwave) | error-189 | 2 | 2 | 1 / 1 | Dem 1, Young 1 |
| 7 Prepare cup of soup (microwave) | error-192 | 1 | 1 | 0 / 1 | MCI 1 |
| 7 Prepare cup of soup (microwave) | error-193 | 1 | 1 | 1 / 0 | 60-74 1 |
| 7 Prepare cup of soup (microwave) | error-194 | 3 | 3 | 1 / 2 | MCI 1, Young 2 |
| 7 Prepare cup of soup (microwave) | error-195 | 9 | 9 | 4 / 5 | MCI 1, Risk 3, OthMed 1, 60-74 2, 45-59 1, Young 1 |
| 7 Prepare cup of soup (microwave) | error-196 | 1 | 1 | 0 / 1 | Young 1 |
| 7 Prepare cup of soup (microwave) | error-197 | 2 | 2 | 1 / 1 | MCI 1, 60-74 1 |
| 7 Prepare cup of soup (microwave) | error-198 | 1 | 1 | 1 / 0 | MCI 1 |
| 7 Prepare cup of soup (microwave) | error-199 | 1 | 1 | 1 / 0 | Young 1 |
| 7 Prepare cup of soup (microwave) | error-201 | 2 | 2 | 1 / 1 | 60-74 1, 45-59 1 |
| 7 Prepare cup of soup (microwave) | error-202 | 1 | 1 | 0 / 1 | MCI 1 |
| 7 Prepare cup of soup (microwave) | error-203 | 2 | 2 | 2 / 0 | MCI 1, 75+ 1 |
| 7 Prepare cup of soup (microwave) | error-204 | 1 | 1 | 0 / 1 | 75+ 1 |
| 7 Prepare cup of soup (microwave) | error-206 | 1 | 1 | 0 / 1 | Risk 1 |
| 7 Prepare cup of soup (microwave) | error-213 | 1 | 1 | 1 / 0 | 45-59 1 |
| 7 Prepare cup of soup (microwave) | error-216 | 1 | 1 | 0 / 1 | MCI 1 |
| 7 Prepare cup of soup (microwave) | error-219 | 12 | 12 | 7 / 5 | MCI 3, Risk 1, 75+ 2, 60-74 2, 45-59 3, Young 1 |
| 7 Prepare cup of soup (microwave) | error-220 | 1 | 1 | 1 / 0 | MCI 1 |
| 7 Prepare cup of soup (microwave) | error-221 | 3 | 3 | 2 / 1 | MCI 1, 75+ 2 |
| 7 Prepare cup of soup (microwave) | error-222 | 5 | 4 | 2 / 2 | MCI 4 |
| 7 Prepare cup of soup (microwave) | error-224 | 69 | 59 | 42 / 17 | Dem 1, MCI 12, Risk 1, OthMed 1, 75+ 7, 60-74 19, 45-59 9, Young 8, YoungESL 1 |
| 7 Prepare cup of soup (microwave) | error-226 | 1 | 1 | 1 / 0 | OthMed 1 |
| 7 Prepare cup of soup (microwave) | error-227 | 12 | 6 | 5 / 1 | Dem 1, MCI 3, 75+ 1, 45-59 1 |
| 7 Prepare cup of soup (microwave) | error-230 | 2 | 1 | 1 / 0 | 60-74 1 |
| 7 Prepare cup of soup (microwave) | error-231 | 1 | 1 | 1 / 0 | 75+ 1 |
| 7 Prepare cup of soup (microwave) | error-232 | 1 | 1 | 1 / 0 | 45-59 1 |
| 7 Prepare cup of soup (microwave) | error-233 | 1 | 1 | 0 / 1 | MCI 1 |
| 7 Prepare cup of soup (microwave) | error-238 | 1 | 1 | 1 / 0 | Dem 1 |
| 7 Prepare cup of soup (microwave) | error-244 | 2 | 2 | 1 / 1 | 75+ 2 |
| 7 Prepare cup of soup (microwave) | error-245 | 1 | 1 | 1 / 0 | MCI 1 |
| 7 Prepare cup of soup (microwave) | error-250 | 1 | 1 | 1 / 0 | Young 1 |
| 7 Prepare cup of soup (microwave) | error-251 | 2 | 2 | 1 / 1 | 75+ 1, 60-74 1 |
| 8 Pick interview outfit | error-259 | 4 | 4 | 3 / 1 | Risk 1, 45-59 1, Young 2 |
| 8 Pick interview outfit | error-260 | 5 | 5 | 2 / 3 | Dem 1, 60-74 3, 45-59 1 |
| 8 Pick interview outfit | error-261 | 4 | 4 | 2 / 2 | Dem 1, Risk 1, OthMed 1, 60-74 1 |
| 8 Pick interview outfit | error-262 | 65 | 65 | 46 / 19 | Dem 4, MCI 12, Risk 9, OthMed 2, 75+ 10, 60-74 16, 45-59 3, Young 8, YoungESL 1 |
| 8 Pick interview outfit | error-263 | 2 | 2 | 2 / 0 | Dem 1, MCI 1 |
| 8 Pick interview outfit | error-264 | 2 | 2 | 1 / 1 | Young 1, YoungESL 1 |
| 8 Pick interview outfit | error-265 | 1 | 1 | 0 / 1 | Dem 1 |
| 8 Pick interview outfit | error-266 | 17 | 17 | 14 / 3 | Dem 1, MCI 2, Risk 2, OthMed 1, 75+ 1, 60-74 3, 45-59 1, Young 5, YoungESL 1 |
| 8 Pick interview outfit | error-267 | 1 | 1 | 1 / 0 | Risk 1 |
| 8 Pick interview outfit | error-268 | 3 | 3 | 2 / 1 | MCI 1, 75+ 1, 60-74 1 |
| 8 Pick interview outfit | error-269 | 8 | 8 | 4 / 4 | MCI 3, 75+ 2, 60-74 2, 45-59 1 |
| 8 Pick interview outfit | error-273 | 1 | 1 | 1 / 0 | MCI 1 |
| 8 Pick interview outfit | error-275 | 1 | 1 | 1 / 0 | OthMed 1 |
| 8 Pick interview outfit | error-278 | 1 | 1 | 1 / 0 | Risk 1 |
| 8 Pick interview outfit | error-279 | 2 | 2 | 1 / 1 | MCI 1, 75+ 1 |
| 8 Pick interview outfit | error-280 | 3 | 3 | 3 / 0 | MCI 1, 60-74 2 |
| 8 Pick interview outfit | error-281 | 2 | 1 | 0 / 1 | Dem 1 |
| 8 Pick interview outfit | error-283 | 2 | 1 | 1 / 0 | 60-74 1 |

The ADL scripted errors are the only ones with a concrete public description (Zenodo text, 20 participants each):

| Task | Scripted error |
|---|---|
| t1 phone | dials the wrong number, has to redial |
| t2 wash hands | does not turn the water off |
| t3 cook | does not turn the burner off |
| t4 eat | does not bring the medicine container |
| t5 clean | does not use water to clean the dishes |

### 3.5 Future information and label leakage

1. **Cross-participant feature statistics.**
   - `Support`, `EventNumProb`, `EventTimeProb` and the Poisson sensor-count probabilities are estimated "across all the participants" (paper §IV-A). The paper does not say whether test participants are included.
   - The released `trainData.csv` / `TestData.csv` were precomputed. Support values (e.g. 1/48 for cook) suggest they were fitted on the normal-only training group, but this cannot be verified.
   - **Recompute every such feature on the dev split only.**
2. **Oracle activity start.** `eventNum`, `eventTime` and the sensor counts are measured from the annotated `N-start`. At deployment that point is unknown.
3. **Annotation tokens.** Step labels (`1.4`), `N-start`/`N-end`/`incomplete` and error codes share columns with the raw stream. They must be stripped before feature extraction.
4. **Experimenter and system channels.**
   - `E002 START_INSTRUCT`/`STOP_INSTRUCT`/`OPEN`/`CLOSE`, `E003`, and `E01` (ADL).
   - `Kitchen`/`LivingRoom` prompt playback: 1,678 events in 222 sessions, concentrated in the cued tasks 9–16 and the Day-Out-Task period.
   - Prompts were given *because* the participant needed help, so they are near-labels for difficulty.
5. **Folder membership.** `normal/` vs `abnormal/` and the ADL `adl_error/` folder are labels.
6. **The task-level scores in CA** are computed after the task ends. They are future information relative to any within-task alert.
7. **Session identity.** CE and CA hold the same sessions under different IDs, so any CE/CA cross-use without the linkage leaks across splits.

### 3.6 Self-correction

- **0 annotated samples** in ADL, CE and CA: I searched the annotations for `correct|self|fix|redo|retry` and for error-end markers.
- The paper's error definition says an error "continues until the participant detects and corrects the error", but no end-of-error marker is released.

### 3.7 Can detection delay be measured objectively?

- **Partially, in CE only.** Delay = (alert time) − (annotated error event time) is computable because each error has a timestamped event.
- Limits:
  1. The reference is the annotator's sensor-event proxy, not a true behavioral onset.
  2. Inter-annotator agreement is about 80% for activities.
  3. The paper's own review found that unannotated error continuations and missed errors made up a large share of "false positives": 15 + 8 of 45 reviewed.
  4. Only one event per error is labelled, so there is no interval for "time to resolution".
- ADL has no error timestamp, so it cannot be used for delay.

---

## 4. Cross-dataset compatibility

| Aspect | ADL | CE | CA |
|---|---|---|---|
| Testbed | Chinook, 2008 layout | Chinook, 2009–11 layout | same as CE |
| Sensor IDs | `M01–M26`, `I01–I09`, `D01`, `AD1-A/B/C`, `asterisk`, `E01` | `M001–M051`, `MA`, `D`, `I`, `SS`, `A001–A003`, `P`, `T`, `LS`, `E002/3`, prompts | same as CE |
| Tasks | 5 kitchen ADLs | 24-task protocol, errors for 1–8 | 24-task protocol |
| Participant IDs | `p01–p59` | `P001–P388` | `001–400` |
| Labels | file-level scripted error | event-level error codes + type aggregates | scores + diagnosis + boundaries + steps |
| Row format | CSV, date+time | TSV, date+time | space-separated, time only |

- **Participant overlap.**
  - CE ⊂ CA, proven by exact event matching: 328/328 files, with reverse coverage 0.993–1.000.
  - ADL has no event overlap with CE/CA, and its dates (2008) precede them. Overlap of *people* between ADL and CA cannot be excluded or confirmed, because no demographics or cross-study IDs are released.
- **Is independent external evaluation defensible?**
  - *CE ↔ CA:* no, they are the same sessions.
  - *ADL as an external test for a CE-trained error detector:* only as a **domain-shift stress test** (different layout and sensor vocabulary, different task set, scripted errors, file-level labels). It is not an independent replication of the same construct, and it gives no timing ground truth.
  - *Free-living homes:* they have no error labels. They can serve only as an unlabelled "normal life" stream to measure alert burden, not to validate error detection.

---

## 5. Provisional split (created before any raw record was printed)

- Built by `scripts/make_split.py` with seed **20261202**, 70% dev / 30% holdout.
- Unit = person: CA ID is canonical, and CE IDs are mapped onto it. Stratified by CA diagnosis code; ADL persons stratified by group.
- Output: `data/splits/split_v0.csv` (SHA-256 `b1590f57…d0d7`).
  - CA: 280 dev / 120 holdout
  - CE (as mapped): 229 / 99
  - ADL: 31 / 13
- Representative records in this repo come from dev only. The exposures listed in §0.7 are disclosed.
- This is **provisional**. Before formal evaluation, decide whether the holdout should also be stratified by "has ≥1 CE error" and whether ADL needs its own split. Then freeze it and do not inspect holdout outcomes.

---

## 6. Prior research: Das et al. 2016 (DOI 10.1109/JSTSP.2016.2535972)

Read from the NIH author manuscript, PMC5061461. Key statements were checked against the full text.

| Paper statement | Value in paper | Public data | Agreement |
|---|---|---|---|
| Participants | "580 participants who were part of two smart home studies" | CE: 328 files / 326 sessions (Study 1 protocol only) | **Not reproducible**: Study 2 is not public |
| Study 1 activities | 8 (sweep/dust, medication, birthday card, DVD, plants, phone, cooking, outfit) | CE tasks 1–8 = same | ✔ |
| Study 1 activities used in experiments | 4: sweep/dust, medication, plants, cooking | All 8 annotated in CE | subset |
| Study 2 activities | 6: sweep/dust, countertops, medication, plants, wash hands, cooking (9 error types, 581 samples) | **Not in any audited record** | ✘ not public |
| Study 1 error types (Table II) | omission 71, substitution 7, irrelevant 9, inefficient 125 (= 212) | `ErrorTypes_AllActivities.csv` 71 / 7 / 9 / 125 | ✔ exact |
| Error origin | naturally committed during instructed tasks; webcam observation; external annotator | Zenodo record says "injected" | **Conflict**: paper + linkage favor natural |
| Label semantics | single sensor event, "beginning of an error" | README: "sensor events at which errors were detected" | ambiguous wording |
| Annotator agreement | "roughly 80%" (activity annotations) | not provided | n/a |
| Detector results | per-activity F1 0.014–0.197 (Table V); "average of 60% recall"; FPR "about 45%"; most predictions within ±4 events / <20 s | not reproducible as published (Study 2 missing; validation split not released) | — |
| Error-type classification | Study 1 weighted F1: C4.5 0.735, kNN 0.731, SMO 0.787 | could be re-run on the 212 rows, but without participant IDs, so no participant-grouped CV is possible | partial |
| Self-correction | Study 2 type "Error Detection" (22), "Microslip" (14) | absent | ✘ |

**Reproducible baselines on public data** (performance must not be compared with the paper's numbers):

1. Poisson sensor-count "Baseline" (product of per-sensor Poisson probabilities against a threshold).
2. One-class SVM on per-event features, trained on error-free dev participants per task.
3. Optionally the OCSVM+C4.5 ensemble.

Each must be re-implemented with features recomputed on dev only, participant-grouped validation, and the leakage channels in §3.5 removed. The paper's protocol is not comparable to ours because:
- it chose the threshold on a validation set containing outliers, with an unspecified split;
- it used 4 of the 8 Study 1 activities;
- it pooled Study 2.

The Dawadi, Cook & Schmitter-Edgecombe 2013 Day-Out-Task paper (179 participants) is probably the origin of CA's "179" figure. Only a search snippet supports this; it has not been verified.

---

## 7. Blockers before model development

1. **Error-code codebook.** Without it, there is no concrete "what went wrong" and no consequence rubric. Request it from CASAS/WSU (D. Cook, M. Schmitter-Edgecombe) together with:
   - the mapping from `ErrorTypes` rows to (participant, code)
   - the meaning of the CA score scale
   - the meaning of `incomplete`
2. **No self-correction, persistence or consequence labels.** These capabilities need controlled simulation or new annotation.
3. **Oracle segmentation.** Real-time claims must include online activity segmentation or be stated as "given task boundaries".
4. **Leakage channels** (§3.5) must be removed before any modeling.
5. **No independent external dataset** with event-level error ground truth exists among the audited records.
6. **Freeze the split** (§5) before any further look at labels.

Nothing in these data supports clinical claims. An annotated activity error is a deviation from a scripted protocol in a lab apartment: it is neither clinical urgency nor evidence of impairment (younger adults also have annotations, §2.2). Diagnosis codes describe group membership and were not assigned from these sensor data.
