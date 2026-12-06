# Unspoken — Scientific Feasibility Matrix (Phase 0)

The classes are:
- **Direct**: directly supported by the available ground truth.
- **Simulation**: supported only through controlled simulation.
- **Not supported**: not supported by the available data.

Evidence for every row is in `docs/data-audit.md`, with section numbers in brackets.

| Capability | Verdict | Data that supports it | Why / main caveats |
|---|---|---|---|
| **Activity recognition** (which of the 24 scripted tasks is in progress) | **Direct**, lab, scripted | CA/CE `N-start`/`N-end` markers in 309–343 sessions per task (1–16) and 172–221 (17–24); step labels for tasks 1–16; ADL 5 tasks (file = task) [§2.3, §3.1] | Scripted tasks in one lab apartment, with annotator boundaries (about 80% agreement). Free-living activity labels exist in 15708568 `labeled_data` (81 homes) but were inventoried, not audited. Generalisation to real homes is **not** shown by these records. |
| **Error detection, event level** (flag the event where a task error appears) | **Direct** for CE tasks 1–8, given task boundaries | CE: 885 error annotations, 194 participants, 194 codes [§2.2] | Labels are single events, "beginning of error" per the paper. Natural errors in scripted lab tasks, not injected. 134 CE participants have no errors. Codes are undefined. Requires oracle segmentation, or combining with activity recognition. Paper baselines are weak (F1 ≤ 0.20). |
| Error detection, task level (did this task contain an error) | **Direct** | CE per-task presence; ADL `adl_error` vs `adl_noerror` (scripted, different people) [§2.1, §2.2] | ADL: the error group and no-error group are disjoint people, so person and condition are confounded. |
| **Real-time detection delay** | **Direct, with limits**: CE only | Timestamped annotated error event [§3.7] | The delay is measured to an annotator's proxy event, not a true onset. About 24% of annotations sit in the last 10% of a task, and `(time)` errors only become evident after elapsed time. ADL cannot be used (no error time). |
| **Self-correction detection** | **Not supported** | 0 annotations in any record [§3.6] | The paper's Study 2 "Error Detection" type (22 samples) is not public. Would need new annotation or **simulation** (scripted error-then-fix). |
| **Consequential-error identification** (which errors matter: safety, health, function) | **Simulation** only | ADL scripted errors with explicit descriptions (burner left on, water left running, medicine forgotten, wrong number, no water for dishes), 20 people each, file level [§3.4] | CE has no consequence labels and no code meanings. ErrorTypes are broad categories (omission / substitution / irrelevant / inefficient), not consequences. A consequence rubric can be applied to the ADL scripted errors now. Applying it to CE needs the codebook from the data owners. Consequence ≠ clinical urgency. |
| **Unnecessary-interruption measurement** (how often an alert would fire when no help was needed) | **Simulation**, plus a proxy only | Error-free CE task instances (normal participants per task) give a false-alert rate against annotations. Free-living streams (15708568 / 16343844) give an unlabelled alert-burden rate. CA cued tasks contain real system prompts (1,678 events, 222 sessions) [§3.5] | "Unnecessary" is not labelled. Annotations are incomplete: the paper's review found 23 of 45 sampled false positives were real or continuing errors. The prompts show when the experimenter judged help was needed, not whether it was unnecessary, and must not be used as features. |
| **External functional validation** (independent dataset, same construct) | **Not supported** for event-level errors; **Simulation**-level only via ADL | CE and CA are the same sessions [§0.1, §4]; ADL differs in layout, era, task set and label granularity | ADL can serve as a domain-shift stress test for scripted errors at file level. Free-living data has no error labels. None of the audited datasets is an independent replication with event-level error ground truth. |
| Association of task performance with diagnosis group | Direct (descriptive only) | CA scores and diagnosis codes for 350 sessions; CE errors via the linkage [§2.3] | Group-level association only. No individual diagnostic or clinical claim is supported. The score scale is undocumented. |
| Abandonment / incompleteness | Direct for Day-Out-Task only | `incomplete` markers on 244 task instances, tasks 17–24 [§2.3] | The meaning (abandonment, time-out or experimenter stop) is undocumented. Not available for tasks 1–16. |

## Preconditions for any modeling claim

1. Freeze `data/splits/split_v0.csv` (or a revised version) and touch holdout outcomes only for final evaluation.
2. Strip the leakage channels: annotation tokens, `E*` experimenter events, `Kitchen`/`LivingRoom` prompts, folder membership, and post-hoc scores.
3. Recompute every cross-participant statistic (support, event-number/time probabilities, Poisson λ) on dev only.
4. State "given task boundaries" for every result that uses annotated `N-start`, or pair it with online segmentation.
5. Obtain the CE error-code codebook before writing or applying a consequence rubric to CE.
6. Phrase results as deviations from a scripted protocol in a lab apartment. Do not equate an activity error with clinical urgency.
