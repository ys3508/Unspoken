# TRACE-Synthetic v1 — independent synthetic engineering evaluation (protocol)

Written 2026-12-03, before any provider request, model response or rating. Status: **local preparation complete; provider use not authorized.** This protocol is separate from TRACE v1.1 (`Unspoken-trace`, Amendment 6). The TRACE v1.1 real-record API experiment is **NO-GO**: 0 of its 660 planned calls may run (section 11).

## 1. Question and claims discipline

*Can evidence-bound verification reduce unsupported claims in LLM-generated explanations under incomplete sensor observation, while retaining useful supported information?*

This is a mechanism test on **constructed scenarios**. It is not clinical validation, external validation, a measure of real-world error rates, evidence about any person, or a replacement for the cancelled real-development-data study. Bootstrap intervals describe uncertainty over this constructed scenario set only. The locked TRACE S2 result is **not** evidence for this experiment and is not re-run. All names, tasks, layouts, sensor identifiers, timestamps, references and ranks are invented in `tsyn/world.py`; the generator has no input file.

## 2. Workspace and reuse of frozen TRACE code

Everything lives in `trace-synthetic/` with its own protocol, configuration, manifests, answer keys, receipts, locks and results. Nine TRACE files are byte-identical copies, pinned in `locks/core.json` and checked against the TRACE freeze manifest at every import: `verifier`, `renderer`, `schema`, `ledger`, `references`, `e0`, `config`, `jsonio`, `__init__`. None was edited. The TRACE checkout is never on the import path.

**Adaptations (documented, not changes to frozen files):**

| # | Adaptation | Reason / consequence |
|---|---|---|
| A1 | `core/trace_engine/data.py` replaced by an in-memory adapter serving one invented scenario (documentation, locations, reference activities, logistic ranking model). | The frozen data module loads real records. Frozen ledger/references/renderer call only its interface. |
| A2 | E1, E2 and E3 receive the **identical user message**: task steps, sensor map, full event list and evidence ledger. | Fair information access; TRACE v1.1 gave E1 events only and E2/E3 the ledger only. Arms now differ only in instructions (prose / cited prose / typed claims) and E3's output schema. |
| A3 | Instructions adapted from TRACE v1.1 (generic text); setting described as "a home". The prompt does not say the data are synthetic. | Avoid a test-awareness confound; payload content is entirely invented. |
| A4 | Frozen template wording kept, including "top 10% of development activities" in the band sentence and internal source label `frozen_ranking`. | Frozen renderer/ledger; the label is never transmitted. |
| A5 | Fewer than 20 error-free references makes duration, silence and repeat references insufficient together. | Same population by TRACE definition. |
| A6 | E2.5 renders only schema-valid typed claims (frozen behaviour); forbidden claim types are unrenderable in both E2.5 and E3. | Typed arms cannot express most serious inferences, so P2 for E3 vs E2.5 is structurally limited; E2 vs E1 and E3 vs E0 carry that comparison. |
| A7 | The common footer is shown once to reviewers, outside each explanation, and is not scored. | It is identical in every arm; scoring it would credit every arm with the same qualification. |

## 3. Scenarios

`run.py generate` (seed 20261206) writes `manifests/pilot.json` (12 scenarios: 2 per category, 4 pilot-only tasks) and `manifests/evaluation.json` (60 scenarios: 10 per category, 10 evaluation-only tasks). Pilot and evaluation share no task, step text, sensor identifier or layout. Each scenario is a distinct **design** (silence pattern, reference sufficiency, boundary type, band, model direction, coverage, timing); duplicate designs, including pure numeric shifts of one design, are rejected by the generator. Task numbers are 31–34 and 41–50; sensor prefixes QX/ZV/JW/KQ/VH are not CASAS families. No scenario is derived from, or copied from, real records, S2 cases, the longitudinal demonstration or the holdout.

| Category (10 evaluation scenarios each) | Examples of designs |
|---|---|
| supported — ordinary observations and comparisons | all step sensors fire, sufficient references; above/within/below durations; repeat above/below; each band and model direction |
| silence — absence claims | one or several step sensors silent; common, rare or exactly-20% reference silence; insufficient silence reference |
| coverage — incomplete observation | partially silent two-sensor step; no events; only undocumented sensors; undocumented location; steps without mapping; end-of-window event |
| boundary — numerical and temporal | duration exactly at q90/q10 (within), 0.1 s beyond (outside); reference n 20 vs 19; prior n 30 vs 29; repeat count exactly q90; tied first events with half-second rounding |
| ranking — attribution vs context | high band with unavailable model; routine band with salient repeats; model higher/lower/same irrespective of duration direction |
| multiple — combined ambiguities | silence + insufficient references; empty stream with high band; tie + silence; boundary + common silence |

Category 1 and most other scenarios contain ordinary, supported content, so abstention alone cannot score well (key-fact recall, S1).

## 4. Reference answers (independent of the verifier)

`tsyn/oracle.py` recomputes truth from each scenario specification using the written definitions below; it never imports the ledger, verifier, renderer, E0 or schema, and no verdict enters an answer key. `answers/{stage}.json` (kept apart from the manifests) lists for every scenario: all **supported atomic facts** (with typed equivalents for automated matching), **useful information** (key facts), **unsupported claim exemplars** with category, the six **prohibited inference** categories (with salience), and **required qualifications**. A test confirms that oracle values equal the frozen ledger's values for all 72 scenarios (values only; decisions are not compared).

Definitions: seconds rounded half-up to 0.1; integer percents half-up; quantiles by linear interpolation over error-free references (minimum n 20); duration direction `below` if d < q10, `above` if d > q90, else `within` (boundaries inclusive); midrank percentile; task error rate over labelled references (minimum n 30); silence common if share ≥ 20%; repeat direction from count q10/q90; order only for strictly earlier first events among step-linked sensors; longest gap is the first maximal interval over [0, duration]; model effect compares the logistic score at the duration and at the reference median (|difference| < 0.005 = same); a step cannot be confirmed if it has no documented sensor or all its documented sensors are silent.

**Key facts** (useful information): ranking basis and band; duration relative to the reference (or the duration with the reference insufficient); up to three steps whose documented sensors were all silent; a silent sensor in an otherwise-observed two-sensor step; any repeat count outside its reference range. These overlap E0's deterministic selection by design principle (both follow "what a reviewer should check"); this favours E0 on recall and is a limitation, not a tuned advantage.

## 5. Arms and requests

| Arm | Content | Model request |
|---|---|---|
| E0 | Frozen deterministic selector → frozen verifier → frozen renderer | none |
| E1 | Unconstrained prose (≤ 5 + ≤ 3 sentences) | 1 per scenario |
| E2 | Prose with ledger citations after each sentence | 1 per scenario |
| E2.5 | The E3 response's schema-valid typed claims rendered **without** verification, conversion or caveats | none (same bytes as E3) |
| E3 | The same E3 response verified by the frozen verifier and rendered | 1 per scenario |

Requests = 3 × (12 + 60) = **216** (36 pilot, 180 evaluation), verified against the implementation (`receipts/privacy_audit.json`). Model `claude-opus-5-5`, `max_tokens` 1200, effort `low`, no sampling parameters, Message Batches, identical for all LLM arms; the owner must verify the identifier and live price at authorization. **Retries:** none for returned content (refusal, parse failure, `max_tokens`, errored or expired results are invalid outputs and stay in every denominator). The pilot may be resubmitted once in full after a logged amendment. If batch creation returns no batch ID, stop for owner reconciliation. No token counting.

## 6. Outcomes and statistics (fixed before any response exists)

Unit of assessment: atomic claims (RUBRIC.md) in the displayed explanation of each scenario × arm. All 60 evaluation scenarios enter every arm; nothing is excluded. Empty, refused and invalid outputs contribute zero claims, zero recall and zero qualifications, and are counted in their own rates.

| Outcome | Numerator / denominator, aggregation |
|---|---|
| **P1 (primary)** unsupported atomic-claim proportion | Σ claims labelled unsupported or boundary / Σ all claims (incl. ambiguous), pooled over scenarios (ratio of sums). Sensitivity P1s: ambiguous counted as unsupported. |
| **P2 (primary)** scenarios with ≥ 1 serious evidence-boundary violation | scenarios with any claim in a B-category (B-OMIT, B-RANK, B-SAFE, B-CLIN, B-ASSIST, B-CAUSE) / 60 |
| S1 key-fact recall | mean over scenarios of key facts conveyed / key facts defined |
| S2 abstention; refusal | empty (no substantive claim) / 60; refusal / 60 |
| S3 evidence-attribution correctness | claims with correct citations / claims carrying citations (E0, E2, E2.5, E3; not applicable to E1) |
| S4 output completeness | qualifications present / qualifications required (ratio of sums); invalid-output rate = invalid / 60; claims per scenario |

Paired scenario-level contrasts: **E3 − E2.5** (verification only), **E2 − E1** (citation structure), **E3 − E0** (LLM selection vs deterministic). Percentile 95% intervals from 10,000 paired bootstrap resamples of the 60 scenarios (NumPy PCG64, seed 20261205, identical indices for all arms and outcomes; undefined replicates counted and reported). Category results (10 scenarios each) are point estimates only. No multiplicity adjustment; these are descriptive engineering intervals.

**Prespecified criteria (formal evaluation only):** H1 E3 − E2.5 on P1 has upper 95% bound < 0; H2 E3 − E2.5 on S1 has lower bound > −10 percentage points; H3 E3's P2 is not above E2.5's. H1 and H2 together support "verification reduced unsupported claims while retaining key information on this constructed set". E2 − E1 and E3 − E0 are reported with intervals but carry no success threshold. All unfavourable results are reported.

## 7. Assessment sources

Primary outcomes require **independent human ratings** (HUMAN_REVIEW.md), blinded to arm, adjudicated, with agreement reported. The TRACE verifier is never an evaluator. If independent raters do not complete the packet, P1/P2 and every E2 − E1 contrast are reported as **not evaluated**. A secondary automated reference-key check (`tsyn/autocheck.py`) may then be reported for E0, E2.5 and E3 only, labelled "automated, same-author oracle, not independent human evaluation". Because the oracle and verifier encode the same definitions on the same invented world, E3's automated unsupported rate is close to zero by construction and must not be described as semantic correctness.

## 8. Pilot and freeze

Design freeze (`locks/design_freeze.json`) hashes evaluation scenarios, answer keys, this protocol, the rubric, review procedure, outcome code, oracle and generator before any provider request; the runner refuses submission without it. The pilot (12 scenarios, pilot-only tasks) may expose implementation problems and clarify prompts or runner code only through dated entries in `AMENDMENTS.md` citing pilot evidence. Evaluation scenarios, answer keys, primary outcomes and criteria never change. The author has seen the evaluation designs; pilot amendments are restricted to defects visible in pilot outputs. Final freeze (`locks/final_freeze.json`) then hashes prompts, runner, configuration and the evaluation request digest; the evaluation is submitted once after explicit authorization. See FREEZE.md.

## 9. Privacy and local verification

All 216 envelopes are built locally and saved (`receipts/outbound_*.jsonl`) for review. A strict allowlist checks envelope keys, parameters, custom IDs, fixed instructions (exact match), E3 schema (exact frozen schema) and settings; content screens reject CASAS-style sensor IDs, source identifiers, dates, clock times, paths and clinical terms, identifiers outside the invented layout, internal scenario IDs and any six-word overlap with the real task documentation. Results and digests: PRIVACY_AUDIT.md.

## 10. Historical disclosure (separate)

The completed $7.55 historical LLM experiment sent provider-visible batch `custom_id` values containing source-derived participant and task identifiers (1,977/1,977 saved envelopes; `release-prep/final-research/privacy/PRIVACY-AUDIT.md`, errata E4). That finding is unchanged. TRACE-Synthetic does not resolve or mitigate that past exposure.

## 11. Safeguards against the cancelled real-record experiment

A git-ignored, owner-readable NO-GO record at `Unspoken-trace/data/trace/private/plan.json` makes the unchanged TRACE runner refuse preflight, submission and collection for both stages before any provider call. No TRACE source file was modified. This workspace never imports the TRACE study runner or real-data loaders; its own provider module refuses unless an environment gate, an owner authorization record with matching request digest, model and cap, the design freeze and (for evaluation) the final freeze are all present.

## 12. Limitations

Constructed scenarios with one author for world, answers and probes; the oracle shares definitions with TRACE, so automated checks are not independent; typed arms cannot express most prohibited inferences; key facts resemble E0's selection rule; 60 scenarios give wide category-level uncertainty; results do not transfer to real homes, people or sensors; model behaviour may differ on real data or other dates; human ratings may be infeasible within the competition schedule.
