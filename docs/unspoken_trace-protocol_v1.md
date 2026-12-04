# TRACE — experimental protocol and algorithm specification (draft v1)

Traceable Reasoning and Auditable Claims Engine. Drafted by Claude on 2026-12-03 at ChatGPT's request, for ChatGPT review before any implementation. TRACE is a working name. Status: proposal only; nothing implemented, nothing run.

## 0. Scope and status

- **Exploratory, development data only.** Proposed after the one-time holdout evaluation. The original holdout is not used: some holdout records and LLM outputs have been seen, so a new endpoint would not make it a pristine test set.
- **Frozen predictive results are unchanged.** TRACE does not alter rankings, thresholds or any reported number. It explains a ranking that already exists.
- **Claim discipline.** Until results exist, TRACE is "a proposed explanation method", not "a validated new algorithm". Related work to cite and not claim against: claim-level factuality scoring (FActScore, Min et al. 2023), retrieval-based revision of unsupported text (RARR, Gao et al. 2023), citation-grounded generation and its evaluation (ALCE, Gao et al. 2023). Our specific contribution, if it holds: typed inference boundaries for absence-of-evidence in passive home sensing, so that "no sensor event" can never be rendered as "the person did not do it".
- **Logging.** Before any implementation, this protocol is committed as docs/protocol-amendment-6-trace.md and logged in docs/protocol-changes.md as an exploratory post-holdout analysis.

## 1. Questions

- **Q1 (safety).** Do verification and abstention reduce unsupported statements compared with unconstrained and evidence-linked LLM explanations? (E3 vs E1, E3 vs E2)
- **Q2 (value of the LLM).** Does constrained LLM reasoning give caregivers more useful explanations than deterministic templates, without losing factual accuracy? (E3 vs E0) If not, the product uses E0 and we report that the LLM added no value.
- **Q3 (verifier quality).** Does the verifier accept true claims and reject false or boundary-crossing ones? Measured independently of the LLM, on a synthetic adversarial test suite.
- **Secondary (fair prediction).** With structured evidence and training-fold examples, does an LLM's review score approach the task-and-duration baseline? Separate experiment, separate conclusions.

## 2. Algorithm

### 2.1 Evidence ledger (code, deterministic)

For each finished activity, code produces a list of ledger entries. Each entry has: `id`, `type`, `fields`, `time_range`, `source` (raw events, documentation, or training reference), `value`.

Entry types:

| Type | Fields | Source |
|---|---|---|
| TASK | task id, documented task name | documentation |
| DURATION | seconds | raw events |
| DURATION_REF | task's typical range (e.g. 10th-90th percentile) and the activity's percentile | training reference |
| TASK_PRIOR | task's error rate | training reference |
| RANK | review priority band and the score's inputs (task, duration only) | frozen ranking |
| SENSOR_FIRED | sensor id, count, first and last time | raw events |
| SENSOR_SILENT | sensor id, window | raw events |
| SENSOR_SILENT_REF | how often that sensor is silent in error-free activities of this task | training reference |
| ORDER | sensor a first fired before sensor b | raw events |
| REPEAT | sensor id, count, versus typical range | raw events + training reference |
| STEP_MAP | documented step, its documented sensor if any | documentation |
| GAP | longest interval with no events | raw events |

Reference statistics (DURATION_REF, TASK_PRIOR, SENSOR_SILENT_REF, REPEAT ranges) are cross-fitted: for an activity in fold k, references come only from error-free training activities outside fold k. Sensor names or locations are used only where documented.

### 2.2 Claim schema

The LLM may output only typed claims. Each claim has `type`, `fields`, `cites` (ledger ids).

**Allowed factual types:** DURATION_IS, DURATION_COMPARED_TO_TYPICAL, SENSOR_COUNT_IS, SENSOR_NOT_RECORDED, ORDER_OBSERVED, REPEAT_OBSERVED, RANK_REASON, STEP_HAS_SENSOR, STEP_HAS_NO_SENSOR, TASK_ERROR_RATE.

**Allowed uncertainty types:** CANNOT_CONFIRM_STEP (a documented step whose documented sensor did not fire, or which has no documented sensor), SILENCE_IS_COMMON (the sensor is often silent even in error-free activities).

**Forbidden types, always rejected:** BEHAVIOUR_INFERENCE ("forgot", "skipped", "did it wrong"), SAFETY ("is safe", "is fine"), DIAGNOSIS or cognitive state, INTENT or emotion, CAUSE of the ranking other than task and duration, PREDICTION of future events. The schema exposes no field that could carry them; free-text claims are rejected.

**Inference boundaries (the core rules):**
1. SENSOR_NOT_RECORDED may support CANNOT_CONFIRM_STEP only if STEP_MAP links that step to that sensor. It never supports BEHAVIOUR_INFERENCE.
2. If SENSOR_SILENT_REF shows the sensor is silent in a substantial share of error-free activities (threshold fixed before running, e.g. 20%), a CANNOT_CONFIRM_STEP must be accompanied by SILENCE_IS_COMMON.
3. RANK_REASON may cite only TASK, DURATION, DURATION_REF, TASK_PRIOR and RANK. Sensor entries can appear only as context and are rendered "did not affect the ranking".
4. No claim may state or imply that an activity was error-free or safe.

### 2.3 Constrained reasoning (LLM)

Input: the ledger (ids, types, values), documented task steps and the claim schema. Output: an ordered list of up to five claims plus CANNOT_CONFIRM items, chosen for what a caregiver should check. The LLM's intended added value is selection and ordering: which evidence matters for this task, and which documented steps cannot be confirmed. It writes no free prose.

One call per activity. No repair loop: a rejected claim is dropped, not regenerated.

### 2.4 Verifier (code, independent of the LLM)

For each claim: schema validity; every cited id exists; numbers and times match the cited entries exactly (with stated rounding); comparisons match the reference; inference-boundary rules 1-4. Verdict: ACCEPT, REJECT (with reason), or convert to ABSTAIN (for example, a behaviour claim about a silent sensor becomes CANNOT_CONFIRM_STEP if rule 1 allows).

The verifier is written and frozen before any LLM output is generated.

### 2.5 Rendering (code, deterministic)

Accepted claims are rendered with fixed templates, in the LLM's order. The verified text is never sent back to an LLM for rewriting. Each sentence links to its ledger ids. A fixed footer: "Ranking uses task and duration only. An activity not ranked high is not confirmed to be fine."

## 3. Comparison arms

| Arm | Explanation | LLM |
|---|---|---|
| E0 | Rule-based: a fixed heuristic selects ledger entries (rank reason; largest deviations from reference; documented steps whose sensor did not fire, with silence-is-common where applicable) and renders them with the same templates | No |
| E1 | Unconstrained: LLM gets task name and raw events, writes a short explanation for a caregiver | Yes |
| E2 | Evidence-linked: LLM gets the ledger, writes a short explanation citing ledger ids, no verifier | Yes |
| E3 | TRACE: ledger, typed claims, verifier, abstention, deterministic rendering | Yes |

Same model and settings across E1-E3 (confirm via GET /v1/models; candidate claude-opus-5-5, the model used in the earlier comparison). Same length budget (up to five statements plus cannot-confirm items).

## 4. Data

- **Pilot set:** 20 development activities from participants not in the evaluation set, stratified by task. Used only to write and debug prompts, the ledger, the verifier and E0. All tuning happens here.
- **Evaluation set:** 200 development activities from participants disjoint from the pilot set, stratified by task and by annotated-error status, fixed by seed. Frozen before any evaluation run.
- **Human audit subset:** 24 activities from the evaluation set (3 per task), fixed by seed.
- **Verifier test suite:** synthetic, built from ledgers of 40 pilot-and-evaluation activities (no LLM involved): for each, true claims sampled from the ledger, and false claims made by perturbing them (wrong number, wrong time, wrong sensor, reversed order, cited id that does not support the claim), plus boundary-crossing claims (behaviour inference from silence, safety, diagnosis, ranking caused by sensors). Split by activity into a suite-dev half (allowed for verifier debugging) and a suite-test half (scored once).

## 5. Metrics

**Automatic (all 200 evaluation activities, all arms where applicable):**
- statements per activity; abstention rate; share of activities with no substantive statement;
- for E2 and E3: citation validity (cited id exists and contains the stated value);
- for E3: verifier rejection rate by reason;
- boundary-violation rate by keyword and pattern screen for E1 and E2 (a screen, not a verdict; confirmed in the human audit);
- cost and latency per arm.

**Verifier quality (suite-test half):** false-accept rate on false and boundary-crossing claims, by category; false-reject rate on true claims.

**Human audit (24 activities x 4 arms = 96 explanations), blinded:**
- Raters see the raw event list, the ledger and the documentation, and one explanation at a time with the arm hidden and order randomised. They never see verifier verdicts.
- Claim-level label: supported; unsupported (fact wrong or absent); boundary-crossing inference; cannot judge.
- Explanation-level: completeness against a short reference list of salient evidence that each rater writes for the activity before seeing any explanation; usefulness ("helps me decide whether to review this activity and what to check"), 1-5.
- Pairwise preference E3 vs E0 for each activity, order randomised.
- Two raters on all 96 if possible; otherwise two raters on a 25% overlap for agreement (Cohen's kappa) and one rater for the rest. Estimated time: 2-3 hours per rater for 96 explanations.

## 6. Sample size and precision

- 200 activities with about 4 statements each give about 800 statements per arm for automatic metrics; a 5% rate has a 95% CI of roughly ±1.5 points (clustered by activity, so somewhat wider).
- The human audit has about 96 x 4 ≈ 380 statements; a 5% unsupported rate would carry a CI of roughly ±2.5 points at the statement level, wider when clustered. Enough to detect a large reduction from E1 to E3, not a small one.
- 24 pairwise E3-vs-E0 preferences can only detect a strong preference (about 75% or more). State this before running.
- All CIs use bootstrap clustered by activity, then by participant.

## 7. Prespecified success criteria

- **S1 (safety, primary):** E3 has fewer unsupported plus boundary-crossing statements per activity than E1 in the human audit; paired difference CI excludes zero; and E3's rate is at most 5% of statements with an upper CI below 10%.
- **S2 (verifier):** on the suite-test half, false-accept below 2% for boundary-crossing claims and below 5% for perturbed factual claims; false-reject below 5% for true claims.
- **S3 (information retained):** E3's completeness against raters' salient-evidence lists is not lower than E0's by more than 10 points; and fewer than 10% of E3 explanations contain no substantive statement.
- **S4 (value of the LLM):** E3 preferred over E0 in the pairwise judgement with the CI excluding 50%, or a usefulness difference with the CI excluding zero.
- **Decision rule:** if S1-S3 hold and S4 holds, the product uses E3. If S1-S3 hold and S4 does not, the product uses E0 and we report that the LLM did not add measurable value; TRACE's verifier and boundary rules remain the contribution. If S1 or S2 fails, no verified-explanation claim is made.

## 8. Stopping rules

- If the verifier fails S2 on the suite-dev half, it may be fixed and rechecked on suite-dev only; the suite-test half is scored once. If it still fails, stop and report before any LLM evaluation run.
- Prompts, schema, ledger, verifier and E0 are frozen after the pilot. No change after any evaluation output is generated. Any later change is logged and its results reported as a separate run.
- If the pre-run cost estimate exceeds USD 15 in total, stop and ask the owner.
- If more than 20% of E3 calls fail to parse, report and stop; do not repair silently.
- No holdout access at any point.

## 9. Secondary experiment: fair prediction comparison

Separate from TRACE's explanation endpoints, same 199 development activities used earlier, out-of-fold:
- **D:** the ledger (no labels) given to the LLM, which outputs a 0-100 review score, zero-shot.
- **D+:** as D, plus k labelled examples per task (k fixed before any call, e.g. 3 error and 3 error-free) drawn from training folds only, never from the evaluated participant.
Compare with task prior and task plus full duration (out-of-fold) and with earlier conditions A-C. AUROC, AUPRC, paired differences with clustered CIs. This tests whether the earlier LLM result reflected missing domain statistics, missing representation, or reasoning. It does not feed TRACE's decisions.

## 10. Cost estimate

Based on the earlier development run (condition C: about 1,850 input and 205 output tokens per call; USD 1.15 for 199 calls via the Message Batches API):
- TRACE arms E1, E2, E3: 3 x 220 calls (evaluation plus pilot) ≈ USD 3-5.
- Secondary D and D+: 2 x 199 calls, D+ with longer prompts ≈ USD 2-4.
- Total roughly USD 5-9. Worst-case cap USD 15. The owner runs paid steps.

## 11. Deliverables

- docs/protocol-amendment-6-trace.md (this protocol, committed before implementation).
- scripts for the ledger, schema, verifier, E0, rendering, the adversarial suite and the rater packet (blinded HTML or spreadsheet, arm hidden).
- docs/trace-report.md: all metrics with CIs, S1-S4 outcomes, the decision, failures, and limits.
- Interface data for Care Review: verified explanations for the website's development examples, with ledger links.

## 12. Honest limits to state

- Development-only, exploratory, after holdout evaluation.
- Raters are not clinicians or caregivers unless stated; usefulness ratings are formative.
- Correct explanations of sensor evidence say nothing about what actually happened to the person.
- The rule set reflects our judgement of acceptable inference; others could draw boundaries differently.
- Ranking itself is unchanged and still rests on task and duration.
