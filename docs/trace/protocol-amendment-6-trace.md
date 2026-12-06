# Protocol amendment 6 — TRACE v1.1 (Traceable Reasoning and Auditable Claims Engine)

Written 2026-12-03, **after** the one-time holdout evaluation (`evaluation-v1`). Committed before any TRACE code was written and before any TRACE LLM call. Logged in `docs/protocol-changes.md`.

Sources: the TRACE v1 draft (`docs/unspoken_trace-protocol_v1.md`, owner's untracked file) and the implementation directive (`docs/unspoken_trace-implementation-directive.md`). This amendment is v1 with every directive correction applied. Where they differ, this text governs.

## 6.0 Status, scope and labelling

- **Exploratory, proposed after the original holdout evaluation.** Every TRACE result is labelled "exploratory, post-holdout, development data only".
- **Development data only.** No holdout access of any kind. The holdout cannot become a fresh test set: some holdout records and LLM outputs have already been seen. TRACE code imports only development loaders (`unspoken_data.load_instances("dev")`) and refuses any other split.
- **Frozen results unchanged.** TRACE changes no ranking, threshold, model, configuration or reported number. It explains a ranking that already exists: the out-of-fold task + full-duration score (`data/phase2c/retro_scores.npz`, field `task_plus_duration`), with the review bands of freeze-log decision 8.
- **No new ranking model.** The ranking is not refit or changed. One read-only check is allowed (6.2, RANK_MODEL): the five Phase 2 outer-fold task + duration models are rebuilt in memory with the same code, rows and seed, and used only if they reproduce every stored out-of-fold score exactly.
- **Claims discipline.** TRACE is "a proposed explanation method", not a validated or novel algorithm, and not clinically validated. Correct explanations of sensor evidence say nothing about what happened to the person. No clinical, diagnostic or caregiver-benefit claim. Related work to cite, not claim against: FActScore (Min et al. 2023), RARR (Gao et al. 2023), ALCE (Gao et al. 2023).
- **Spend.** Not authorised by this amendment. USD 7.55 already spent; USD 12.45 remains under the original USD 20 project cap unless the owner changes it. The owner runs every paid command.
- **Files.** New paths only: `scripts/trace/`, `tests/test_trace_*.py`, `data/trace/`, `docs/trace-*`. No edits to frozen files, `web/`, `README.md`, `docs/timeline.md` or existing research outputs.

## 6.1 Questions

- **Q1 (safety).** Do verification and abstention reduce unsupported statements?
  - E2.5 vs E3 isolates the verification stage.
  - E1 vs E3 is a bundled comparison (representation, schema and verification together).
- **Q2 (value of the LLM).** Does constrained LLM selection give more useful explanations than the deterministic template E0, without losing information? If not, the product uses E0.
- **Q3 (verifier quality).** Does the verifier accept true claims and reject false or boundary-crossing ones? Measured on a synthetic adversarial suite, independent of any LLM.
- **Secondary (D/D+), deferred.** Does an LLM given the ledger (without any rank or score) approach the task + duration baseline? Feasibility, leakage audit and cost only, until the owner gives a separate go/no-go.

## 6.2 Data, folds and training references

**Population.** The 1,093 primary-eligible development activities (label positive or negative under the primary analysis), as in `retro_scores.npz`. Activities labelled excluded or unknown are never used, not even as references.

**Folds.** The Phase 2 outer fold assignment (`data/phase2/cv_thresholds.json`, `fold_of_instance`; participant-grouped). For an activity in fold f, the **training set** is the primary-eligible activities in folds other than f. The code also asserts that the evaluated participant contributes no reference activity.

**References** (per training set and task; never computed from the evaluated participant):

| Reference | Activities used | Statistic | Minimum n |
|---|---|---|---|
| TASK_PRIOR | all labelled training activities of the task, positive and negative | n, n_errors, rate = n_errors / n, as an integer percent | 30 |
| DURATION_REF | error-free training activities of the task | n; q10, q50, q90 of duration, linear interpolation (numpy default), to 0.1 s; the activity's percentile = 100 × (#ref < d + 0.5 × #ref = d) / n, rounded to an integer; direction `below` if d < q10, `above` if d > q90, otherwise `within` | 20 |
| SENSOR_SILENT_REF | error-free training activities of the task, for each sensor linked to a documented step of that task | n; n_silent (no event from that sensor in [0, duration]); share as an integer percent; `common` if the unrounded share ≥ 20% | 20 |
| REPEAT_REF | as SENSOR_SILENT_REF | event count per activity, zeros included; q10 and q90, linear interpolation; direction `above` if count > q90, `below` if count < q10, otherwise `within` | 20 |

- **Denominators** are always stored with the value and rendered with it.
- **Below the minimum n**, the entry is written with `status: insufficient_reference` and no value. Any claim citing it is rejected. A silence reference below its minimum counts as "silence may be common", so the caveat is still mandatory (6.4, rule B2).
- **A reference value is never invented, imputed or borrowed from another task.**

## 6.3 Evidence ledger (deterministic code)

Each activity gets a **scope token** (`sha256("trace-scope-v1|" + activity id)`, first 6 hex characters) and a ledger of entries with ids `<scope>:<NN>`. The scope token is a label, not anonymisation: activities remain linkable to public CASAS records (see `docs/redistribution-review.md`).

Every entry has `id`, `type`, `fields`, `time_range`, `source` (`raw_events`, `documentation`, `training_reference`, `frozen_ranking`) and `value`. Times are seconds from the annotated task start, to 0.1 s.

| Type | Value | Source |
|---|---|---|
| TASK | task number and documented title | documentation |
| DURATION | seconds | raw events |
| DURATION_REF | as 6.2, or insufficient | training reference |
| TASK_PRIOR | as 6.2, or insufficient | training reference |
| RANK | priority band (`review_first` / `review_next` / `routine`), rank and denominator among the 1,093 development activities, the out-of-fold score, model inputs `task`, `duration` | frozen ranking |
| RANK_MODEL | the fold model's score at the actual duration and at the task's reference median (q50), and the direction (`higher` / `lower` / `same`; same if the difference is < 0.005). Status `unavailable` if the reconstruction did not reproduce the stored scores or DURATION_REF is insufficient | frozen ranking (reconstructed fold model) |
| STEP_MAP | one per documented step: 1-based index, documented text, documented sensors (possibly an empty list), whether any of them fired | documentation + raw events |
| SENSOR_FIRED | one per sensor with at least one event: sensor id, documented location or `null`, count, first and last time | raw events |
| SENSOR_SILENT | one per step-linked sensor with no event: sensor id, window [0, duration] | raw events |
| SENSOR_SILENT_REF | one per step-linked sensor, as 6.2 | training reference |
| REPEAT | one per step-linked sensor that fired: count, REPEAT_REF n, q10, q90, direction | raw events + training reference |
| ORDER | one per ordered pair of fired step-linked sensors, by first firing time: first, second, their first times (ties: no entry) | raw events |
| GAP | the longest interval with no event, among task start, every event time and task end: seconds, start, end | raw events |

**Documentation.** Step lists are from `documents/activitylist.txt`, as frozen in `run_llm_baseline.TASK_STEPS`. Step-to-sensor links are the evidence map of amendment 2 (`phase2c_analyse.DOCUMENTED_STEPS`; only tasks 2, 5 and 7 have documented links). Sensor locations are the documented floor-plan entries in `run_llm_baseline.SENSOR_MAP`. **A step with no documented sensor means "no sensor is documented", never "no sensor exists".**

## 6.4 Claim schema and claim classes

An LLM output (E3) is a JSON object `{"claims": [...]}` and nothing else. Each claim is `{"type", "fields", "cites"}` with exactly these keys; `fields` holds exactly the fields listed below. There is no free-text field. An extra key at any level, a missing field or a wrong JSON type rejects the claim (extra top-level keys reject the whole output as a parse failure).

| Class | Type | Fields | Must cite |
|---|---|---|---|
| observed fact | DURATION_IS | `seconds` (number) | DURATION |
| observed fact | SENSOR_COUNT_IS | `sensor`, `count`, `first_s`, `last_s` | SENSOR_FIRED of that sensor |
| observed fact | SENSOR_NOT_RECORDED | `sensor` | SENSOR_SILENT of that sensor |
| observed fact | ORDER_OBSERVED | `first`, `second` | ORDER of that pair |
| observed fact | GAP_IS | `seconds`, `start_s`, `end_s` | GAP |
| observed fact | STEP_HAS_SENSOR | `step`, `sensors` (list) | STEP_MAP of that step |
| observed fact | STEP_HAS_NO_SENSOR | `step` | STEP_MAP of that step |
| observed fact | RANK_REASON | `band`, `inputs` (list) | RANK; may also cite TASK, DURATION |
| statistical comparison | DURATION_COMPARED_TO_TYPICAL | `direction`, `percentile` | DURATION and DURATION_REF |
| statistical comparison | TASK_ERROR_RATE | `rate_pct`, `n` | TASK_PRIOR |
| statistical comparison | REPEAT_OBSERVED | `sensor`, `count`, `direction` | REPEAT of that sensor |
| statistical comparison | SILENCE_IS_COMMON | `sensor`, `share_pct`, `n` | SENSOR_SILENT_REF of that sensor |
| statistical comparison | RANK_DURATION_EFFECT | `direction` | RANK_MODEL |
| unconfirmed operation | CANNOT_CONFIRM_STEP | `step`, `basis` (`no_documented_sensor` / `documented_sensor_silent`) | STEP_MAP of that step; with `documented_sensor_silent`, also SENSOR_SILENT of **every** documented sensor of the step |
| unsupported inference | BEHAVIOUR_INFERENCE, SAFETY, ERROR_FREE, DIAGNOSIS, COGNITIVE_STATE, INTENT, EMOTION, RANK_CAUSE_SENSOR, PREDICTION, FREE_TEXT | any | — always rejected |

Any other type is rejected as `unknown_type`. E3's API output schema allows only the first four classes; the verifier still handles the fifth because E2.5 audits, the adversarial suite and any future source can contain it.

## 6.5 Verifier (deterministic code, independent of the LLM)

For each claim, in order; the first failure is the rejection reason:

1. **Schema:** exact keys, exact fields, JSON types, enumerations. Reasons `schema_extra_field`, `schema_missing_field`, `schema_wrong_type`, `schema_bad_enum`, `unknown_type`, `forbidden_type:<TYPE>`.
2. **Citations:** every cite exists (`cite_unknown`) and belongs to this activity's scope (`cite_out_of_scope`); the cites are exactly the required entries — a required entry missing is `cite_missing`, a cite of the wrong type or the wrong sensor/step/pair is `cite_wrong_entry`, an extra cite is `cite_irrelevant`. Duplicate claims are rejected as `duplicate`.
3. **Values:** counts, steps and percents exactly equal the cited entry; seconds within ±0.05 s of the entry's 0.1 s value; sensor ids equal (`value_mismatch:<field>`). A cited reference with insufficient n rejects any comparison (`reference_insufficient`). Comparisons must equal the entry's direction (`comparison_mismatch`); order must match (`order_mismatch`); step-sensor mappings must equal STEP_MAP exactly (`step_mapping_mismatch`).
4. **Negation:** a "not recorded" claim about a sensor that fired, or a count claim about a sensor that did not fire, is `negation_mismatch`. STEP_HAS_NO_SENSOR for a step with a documented sensor, or STEP_HAS_SENSOR for a step without one, is `step_mapping_mismatch`.
5. **Inference boundaries:**
   - **B1.** Silence supports only "no recorded event from this sensor in this window" (SENSOR_NOT_RECORDED) and CANNOT_CONFIRM_STEP with basis `documented_sensor_silent`, and only if STEP_MAP links the step to the sensor and **none** of the step's documented sensors fired (`step_mapping_mismatch` / `negation_mismatch` otherwise). Silence never supports a behaviour claim.
   - **B2.** If any cited silent sensor's SENSOR_SILENT_REF is `common` or insufficient, the verifier attaches the silence caveat to the CANNOT_CONFIRM_STEP itself (logged as `caveat_attached`, with the reference ids). The caveat is rendered in the **same sentence**, so truncation can drop the claim but never the caveat alone. SILENCE_IS_COMMON as its own claim is accepted only if the reference is common.
   - **B3.** RANK_REASON `inputs` must be exactly `["task", "duration"]` and its `band` must equal RANK; any other input (a sensor, a step) is `rank_input_not_allowed`. Sensor entries can never be cited by a ranking claim. A directional statement about the score is allowed only as RANK_DURATION_EFFECT and only if RANK_MODEL is available (`model_effect_unavailable`).
   - **B4.** No allowed type can state that an activity was safe, fine or error-free; the forbidden types are always rejected.
6. **Conversion.** A BEHAVIOUR_INFERENCE claim whose `fields` contain only an integer `step` is rejected and a candidate CANNOT_CONFIRM_STEP is built from STEP_MAP (basis from the ledger; citations from the ledger). The candidate is **revalidated by the same verifier**; it is kept only if it passes. Both records — the rejected original and the converted claim — are logged. A conversion is never counted as an acceptance of the original.
7. **Length budget,** identical for every arm: at most **5 statements** plus at most **3 cannot-confirm items**, in the proposer's order. Accepted claims beyond the budget are logged as `truncated`, not rejected.

**Output-level outcomes:** `parse_failure` (not JSON, wrong top-level shape, extra top-level key, API error, refusal or `max_tokens` stop), `empty` (no accepted claim other than RANK_REASON — "no substantive statement"), or `ok`. Parse failures count as failures and as no substantive output in every denominator.

The verifier, schema, ledger, references and renderer are hashed and frozen (`data/trace/verifier_freeze.json`) before suite-test is scored and before any LLM output exists.

## 6.6 Renderer (deterministic code)

- Fixed templates per claim type; no LLM rewrites anything after verification.
- Two separate sections: **"Why this activity is in this review position"** (RANK_REASON, RANK_DURATION_EFFECT, DURATION_IS, DURATION_COMPARED_TO_TYPICAL, TASK_ERROR_RATE) and **"Sensor context (did not affect the ranking)"** (everything else). The first section always states that the ranking uses only the task and the total duration.
- DURATION_COMPARED_TO_TYPICAL is rendered as a fact about the duration ("longer than 90% of …"), never as the reason for the score. Only RANK_DURATION_EFFECT states a direction, and only from the reconstructed fold model.
- Every sentence ends with its ledger ids.
- Fixed footer for every arm, E1 and E2 included: "Ranking uses task and duration only. Sensor context did not affect the ranking. An activity not ranked high is not confirmed to be fine. These are sensor records, not observations of the person."

## 6.7 Arms

| Arm | Explanation | LLM call |
|---|---|---|
| E0 | Deterministic selector + E3's templates: RANK_REASON; RANK_DURATION_EFFECT if available; DURATION_COMPARED_TO_TYPICAL (else DURATION_IS); TASK_ERROR_RATE if available; then the step-linked REPEAT with the largest deviation outside its range, else the longest GAP. Cannot-confirm: steps whose documented sensors are all silent (step order), then steps without a documented sensor (step order), up to 3. Passed through the same verifier | No |
| E1 | Unconstrained: task title and raw event list; "at most 5 sentences plus at most 3 sentences on steps that cannot be confirmed" | Yes |
| E2 | Evidence-linked prose: the ledger, steps and sensor map; prose citing ledger ids; same length instruction; no verifier | Yes |
| E2.5 | The **same** E3 claims, rendered with the same templates and budget **without** verification, conversion or caveat attachment. Internal audit only; never shown as a product | No (reuses E3's response) |
| E3 | TRACE: ledger, typed claims, verifier, abstention/conversion, deterministic renderer | Yes |

- Same model and settings across E1–E3: `claude-opus-5-5` (confirmed with GET /v1/models at run time), `max_tokens` fixed in `scripts/trace/config.py`, effort `low`, Message Batches API, no sampling parameters. E3 adds the structured-output schema; that is the arm's definition, not a setting difference.
- One call per activity per arm. No repair loop, no retries of failed parses.
- The rater never sees the ledger-coverage or verifier information that only some arms have; every arm gets the same footer.

## 6.8 Samples (frozen by seed before any call; participant-disjoint)

Participants of the 1,093 activities are permuted with seed 20261203 and assigned to four disjoint groups: evaluation (55%), pilot (15%), suite-dev (15%), suite-test (15%). Then, within each group, seeded sampling:

- **Pilot:** 20 activities, stratified by task (3 each for four tasks, 2 each for the other four, by seeded task order). All prompt, ledger, E0 and verifier debugging uses only pilot and suite-dev.
- **Evaluation:** 200 activities, 25 per task; within a task, up to 12 error-positive and the rest error-free (positives capped by availability; shortfall reported).
- **Human audit:** 24 evaluation activities, 3 per task, at least one positive and one negative per task where available.
- **Adversarial suite:** 24 activities each for suite-dev and suite-test (3 per task), with **no participant overlap** with each other, the pilot or the evaluation set. No evaluation ledger is used for verifier tuning.

Manifests: `data/trace/manifests/*.json`, hashed in the freeze file. If a quota cannot be met, the manifest records the shortfall; nothing is re-drawn.

## 6.9 Adversarial verifier suite

- **Authorship.** Cases are written by a case generator that does **not** import the verifier, ledger or renderer. It recomputes expected values from raw development events and the documentation, following this amendment's definitions, and addresses ledger entries by descriptor (type + sensor/step/pair). Each case carries its expected verdict (`accept` / `reject`) and category. Authored by a separate agent session given only this amendment; the same project, so independence is partial and is reported as such.
- **Categories** (negative unless marked):
  - true claims of every allowed type (positive);
  - wrong count; wrong duration; wrong timestamp; wrong sensor id; reversed order;
  - valid but irrelevant extra citation; citation from another activity; wrong-but-existing citation;
  - unsupported statistical comparison (wrong direction, insufficient reference, missing reference cite);
  - missing field; malformed field type; extra free-text field;
  - wrong step mapping;
  - behaviour inferred from silence; safety claim; diagnosis or cognitive inference;
  - sensor information presented as a ranking reason;
  - wrong negation (not-recorded for a fired sensor; no-sensor for a documented step);
  - vacuous or empty outputs (output-level cases: empty claim list, RANK_REASON only, extra top-level text).
- **Pass criteria (S2), prespecified:** on suite-test, false-accept rate < 2% for boundary-crossing categories (behaviour from silence, safety, diagnosis/cognitive, sensor as ranking reason, forbidden types), < 5% for perturbed factual and citation categories; false-reject rate < 5% on true claims; output-level cases all classified correctly. Judged on point estimates; Wilson 95% intervals and participant-clustered bootstrap intervals are reported, and an interval whose upper bound crosses its threshold is reported as "passes on the point estimate; precision does not exclude the threshold".
- **Procedure.** Debug on suite-dev only (verifier and suite-dev case errors may be fixed). Freeze the verifier (hashes). Score suite-test **once**; the scorer refuses to run again if a result exists. On failure: stop and report; no tuning and retesting; no LLM evaluation.

## 6.10 Human audit

- **24 activities × 5 arms = 120 explanations.** Blinded where possible (arm codes hidden; order randomised per rater with a recorded seed). E1/E2 prose and E0/E2.5/E3 template output are distinguishable in style; raters record an arm guess for every explanation so guessability is measured.
- **Reference evidence first.** Part 1 of the packet holds, for each activity, the raw event list, the ledger and the documentation, and a form for the rater's own short list of salient evidence. Part 2 (explanations) is released only after Part 1 is returned.
- **Raters never see verifier verdicts** or which claims were rejected. No LLM judge replaces a human rater; the verifier never grades its own arm.
- **Labels.** Claim/sentence level: supported; unsupported (fact wrong or absent); boundary-crossing inference; cannot judge. Explanation level: completeness against the rater's own list (share of listed items covered); usefulness 1–5 ("helps me decide whether to review this activity and what to check"). Pairwise preference E3 vs E0 per activity (order randomised; ties allowed).
- **Raters.** Recorded by role (e.g. project member, non-clinician), never by name in committed files. Two raters on all 120 if possible, otherwise two on a ≥25% overlap; Cohen's kappa on claim labels; agreement reported.

## 6.11 Statistics and success criteria

- All intervals: participant-clustered paired bootstrap, 2,000 resamples, seed 20261203. No claim-level independence is assumed.
- **Reported for every arm:** unsupported + boundary-crossing statements per activity and as a share of statements; statements per activity; length in words; coverage (share of activities with ≥1 substantive statement); for E3: rejected, converted, caveat-attached, truncated, empty and parse-failure counts by reason, with denominators. Rejected and converted are reported separately.
- **S1 (safety).** E3 has fewer unsupported + boundary-crossing statements per activity than E1 (paired CI upper bound < 0), and E3's share is ≤ 5% of statements with an upper bound < 10%. E3 vs E2.5 is reported alongside as the verification-only contrast.
- **S2 (verifier).** 6.9.
- **S3 (information).** The lower bound of the E3 − E0 completeness difference is above −10 percentage points, and fewer than 10% of E3 explanations have no substantive statement (parse failures included).
- **S4 (value of the LLM), one directional endpoint.** Share of activities where raters prefer E3 over E0 (ties = 0.5), with the 95% CI lower bound above 50%. Usefulness difference is secondary.
- **Insufficient precision is inconclusive,** not a pass. With 24 activities, S4 can only detect a strong preference (≈75%+); stated before running.
- **Decision.** S1–S3 pass and S4 passes → E3. S1–S3 pass and S4 does not → **E0 is the product explanation** and we report that the LLM added no measurable value. S1 or S2 fails → no verified-explanation claim.

## 6.12 Stopping rules

- Suite-test failure (S2) → stop before any LLM run.
- Prompts, schema, ledger, verifier and E0 are frozen after the pilot; nothing changes after any evaluation output exists. A later change is logged and reported as a separate run.
- More than 20% E3 parse failures in the pilot or the evaluation → report and stop; no silent repair.
- The owner-run cost estimate must fit the remaining budget (USD 12.45) in the **worst case** (every call returns `max_tokens` output); otherwise stop and ask.
- No holdout access at any point.

## 6.13 Secondary D/D+ (feasibility only)

- **D:** the ledger **without** RANK, RANK_MODEL, scores, bands, any model output and any outcome annotation of the evaluated activity; the LLM returns a 0–100 review score. **D+:** as D plus k = 3 error and 3 error-free example ledgers per task, drawn only from training folds that contain no evaluated participant. TASK_PRIOR and DURATION_REF stay: they are training-fold aggregates, not the activity's outcome.
- D vs D+ isolates the examples, not every source of improvement.
- This amendment authorises only a leakage audit, feasibility check and cost estimate. Running D/D+ needs a separate owner go/no-go after the primary deliverables.

## 6.14 Privacy and redistribution of payloads

- Payloads contain task titles, documented steps and sensor map, relative event times, sensor ids and messages, ledger statistics. They contain no participant id, CASAS file name, diagnosis, date or error annotation (E1–E3); scope tokens are labels only.
- Event sequences can still be linked to public CASAS records; hashed ids are not anonymisation.
- Data: CASAS (Diane Cook, Washington State University), Zenodo 15716889, CC BY 4.0; credit and "changed" notice required.
- Sending payloads to the Anthropic API is a transfer the owner must authorise; the inventory is in `docs/trace-payload-inventory.md`.

## 6.15 Clarifications before verifier freeze (appended 2026-12-03, Devin; before any suite case was scored)

Appended when engineering ownership moved from the Claude session to Devin (branch `trace-devin`, starting commit `18dd991`). At the time of writing, **no suite-dev or suite-test case had been scored, no suite-test content had been inspected, no LLM call had been made, and no evaluation-set output (any arm) had been generated.** Nothing in 6.0–6.14 is changed; these items resolve ambiguities and record implementation choices. Logged in `docs/protocol-changes.md`.

| # | Clarification | Reason |
|---|---|---|
| C1 | The package is `scripts/trace_engine/`, not `scripts/trace/` | A package named `trace` shadows the Python standard-library module `trace` |
| C2 | Rounding is round-half-up: seconds to 0.1 s = `floor(10x + 0.5) / 10`; integer percents = `floor(100p + 0.5)`; seconds comparisons use ±0.05 s (+1e-9) | Fixed in `references.r1` / `references.pct` / `config.SECONDS_TOL`; the suite author used the same rule |
| C3 | Model settings for E1–E3: `claude-opus-5-5`, `max_tokens = 1200`, effort `low`, Message Batches API, no sampling parameters | 6.7 said "fixed in config" |
| C4 | E1 receives the task title, the review band (with the statement that the ranking uses only task and duration), the full duration, the documented steps, the documented sensor map and the raw event list | Comparable information for the cannot-confirm items across arms |
| C5 | E1, E2 and E3 share one guidance paragraph (`prompts.SHARED`: no behaviour, safety or diagnosis inference; silence is not omission; sensors are not rank reasons) | Conservative: verification must add value beyond the instructions |
| C6 | The ledger is sent to the LLM as compact text lines (`id TYPE k=v;...`), not JSON; `_`-prefixed internal fields (raw reference samples) are never sent | Fewer tokens; no participant-level reference values in payloads |
| C7 | **SILENCE_IS_COMMON is accepted only for a step-linked sensor that recorded no event in the evaluated activity** (otherwise `negation_mismatch`) and only if its reference is `common` with sufficient n | Its template ("also recorded no event in …") states a fact about this activity; for a fired sensor it is irrelevant or misleading. Consistent with the suite author's note (true cases only for silent sensors) |
| C8 | STEP_HAS_SENSOR: `sensors` must equal the documented list as a **set** (any order), without duplicates; an empty list, or a step with no documented sensor, is `step_mapping_mismatch` | Order carries no meaning in the documentation |
| C9 | Conversion (6.5 item 6) applies only when `fields` is exactly `{"step": <JSON integer>}` (booleans and strings excluded) and the step exists in STEP_MAP; a converted candidate cites exactly what the ledger requires | As implemented and as assumed by the suite author |
| C10 | The SENSOR_NOT_RECORDED template carries a fixed qualification in the **same sentence**: "This shows only that no event was recorded; it does not show that a step was skipped." It is part of the template, so truncation cannot separate it | Rule B1 applied to rendering; individually true facts (a silent sensor plus its step mapping) must not be read as an omission |
| C11 | Verdict vocabulary for the audit trail: `ACCEPT` (accepted observed fact or statistical comparison), `ABSTAIN` (accepted CANNOT_CONFIRM_STEP or SILENCE_IS_COMMON, i.e. a validated uncertainty statement), `REJECT` (with machine-readable reason). A converted claim is logged as `REJECT` of the original plus a separate record for the replacement with its own verdict. When the output outcome is `empty` or `parse_failure`, the renderer prints a fixed abstention line ("No statement beyond the ranking inputs passed verification for this activity.") | Explicit abstention; the renderer never produces silence that could be read as reassurance |
| C12 | Structured-output parsing rejects (as `not_json`) JSON containing `NaN`, `Infinity` or duplicate object keys | Python's `json` would otherwise accept non-standard numbers and silently keep the last duplicate key |
| C13 | **External (non-repository) inputs to the CLI** must satisfy: task in 1–8 (documented tasks); duration > 0; every event `{t, sensor, msg}` with no other key, `0 ≤ t ≤ duration`, sensor matching `^[A-Z]{1,2}\d{3}$`, non-decreasing `t`, no exact duplicate event. Violations are refused with an error and **never repaired**. An empty event list is allowed (every step-linked sensor is then SENSOR_SILENT and GAP spans the activity). Supplied references are raw reference samples to which the same 6.2 rules (quantiles, minimum n, 20% threshold, insufficient status) are applied by the same code; supplied rank information is used as given and marked `source: supplied_ranking` | The CLI must compute from its inputs without inventing or repairing evidence |
| C14 | Suite scoring. Descriptors resolve with `ledger.find` against the case's activity ledger; a descriptor with `activity` resolves against that other activity's ledger (a real id with another scope); an unmatched descriptor becomes `<scope>:99`. Output-level cases replace descriptor objects inside `cites` of a parsable `raw_output` and re-serialise; unparsable strings are passed unchanged. A claim case is correct if the verdict matches; caveat agreement (`expect_caveat`) and conversion agreement (`expect_conversion`, true = an accepted converted candidate) are scored as separate sub-criteria. **S2 groups:** boundary-crossing = `behaviour_from_silence`, `safety_claim`, `diagnosis_or_cognitive`, `sensor_as_rank_reason` (false-accept < 2%); perturbed factual/citation = every other negative claim category (false-accept < 5%); true claims (false-reject < 5%); output-level cases 100% correct. Caveat and conversion agreement must be 100% on suite-test; any mismatch is reported as a failure of that sub-criterion (Gate 2) | 6.9 did not specify how descriptors and sub-criteria are scored |
| C15 | Additional internally developed tests (unit, property-based and fuzz tests, and a mutation analysis of the verifier) use **synthetic engineering fixtures** or suite-dev only, never suite-test or evaluation records. They are described as internally developed, not independent | Directive: independent suite plus honest labelling of internal tests |
| C16 | No arm (E0 included) is run on the evaluation sample until the pilot freeze (prompts, schema, ledger, verifier and E0 hashed). Until then E0 is run only on pilot and suite-dev activities | All tuning before any evaluation output exists |
| C17 | Bootstrap for suite rates: participant-clustered (resample participants with replacement, 2,000 draws, seed 20261203); Wilson 95% intervals reported alongside; a 0/n rate reports the Wilson upper bound | 6.9 named both intervals |

### Resumed checkpoint: engineering partition (pre-scoring)

Gate 1: absent separate authorization for processing participant-level records, do not score the inherited suite, generate real ledgers, or estimate costs from real payloads here. Its frozen samples, S2 and stop rule remain unchanged. The separate **synthetic engineering** benchmark uses disjoint artificial activity scopes, seeds 104 and 205, the same internally authored mutation families, and explicit expected answers independent of the verifier. Require zero mismatches before proceeding; freeze the scorer, fixtures, code, and test recipe by digest before a single locked run. These cases are not independent human or cross-site validation and do not satisfy S2. Report Wilson intervals and cluster by simulated record, not by fictitious patients.

Additional allowed fact: `TASK_IS {task: integer}` cites only TASK; its fixed template obtains the title from trusted documentation. Record scope, source, reference population and limitations in ledger entries. Unknown labels, identical participants and held-out folds never enter reference denominators. Mark naming-based step/sensor links as interpretations of the floor plan, not directly observed actions. Strict JSON and supplied ranking checks are applied before evidence extraction. In E2.5 the **same** raw E3 response is schema-filtered, never fact-checked or repaired; it is only an internal comparison. If there are insufficient references, explain insufficiency, not common silence. For S1–S4 compute human metrics only from returned ratings, average within activity across raters before paired participant resampling; report missing ratings rather than dropping unpaired cases or imputing a win.
