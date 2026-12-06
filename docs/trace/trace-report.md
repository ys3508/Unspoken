# TRACE delivery: engineering evidence, not clinical validation

**Current decision:** the owner has $200 available; funding is not a blocker. Research privacy approval for the complete five-arm transfer is pending. No paid calls or independent ratings exist yet. See [the clearance packet](trace-research-clearance.md) and [the Research/Website handoff](trace-integration-handoff.md). Later decisions supersede the budget status in the checkpoint reports below.

**Phase 2 update (2026-12-03):** the authorized real development pilot and single locked participant-derived S2 run are now complete. S2 passed its prespecified engineering rule (746/746 expected outcomes; 24 activities, 14 participants). Boundary precision and E3's incremental usefulness remain inconclusive. **No-go for paid execution on the current budget estimate.** The original delivery report below is preserved as a dated checkpoint, including its incident disclosure; its previously unscored S2 status is superseded by [the Phase 2 report](trace-local-evaluation.md).

**Decision at this checkpoint:** retain deterministic E0 as the research prototype's explanation default. Do not claim E3 improves faithfulness, usefulness, caregiver attention allocation, or patient outcomes. There is now a functioning E3 verification path; there is no scored model-selection experiment. TRACE never replaces the statistical ranker.

## What changed

Starting commit `18dd991607db61b83018e3723975988baa4a5a3a` (Claude handover); isolated local worktree `trace-devin`. The historical amendment was already committed at `b0863f8`. Inherited: development adapter and reconstruction check, cross-fit reference logic, ledger, typed schema, E0, verifier, templates, prompt builders, unexecuted cost estimator, manifest, and separate-agent adversarial suite. The handover reports pilot smoke tests, **not** a suite-test or model evaluation.

Devin: append-only prespecification (`6e446c3`, `c19293b`); source-record CLI, shared synthetic/development extraction path, stricter JSON/schema validation, reference population/provenance checks, scoped numerical checks, explicit reject/revalidate/abstain audit, mandatory insufficiency qualifications, pseudonymous-reference exclusions, and source-level eligibility safeguards. Added fixture, unit/fuzz/mutation checks, partitioned case generator, locked scorer, aggregate results; built five-arm assembly, gated batch runner, costs, cluster analysis, two-phase blinded audit and minimal display export. Engine commit `dbcab20`; synthetic freeze `3e82f5a`; locked result `85d706f`; evaluation tooling `9036a57`. See `git diff --name-status 18dd991..HEAD`; `git rev-parse HEAD` identifies the complete documentation delivery as well. Nothing pushed, merged, published or changed under `web/` or in the historical predictive results.

**Why keep ranking separate?** The approved `docs/final-results.md` three-table comparison reports primary 302-activity holdout AUROC 0.775 (task + full duration), versus 0.644 / 0.644 / 0.592 for the three earlier LLM arms. Those numbers come from the approved aggregate report; none is a TRACE result. Naming a sensor in an explanation must not turn it into a ranking input.

## Synthetic verifier results

All results here are **synthetic engineering results**. Internally authored cases, expected verdicts and mutations; no LLM, participant data, independent raters, or patient outcomes. The recipe uses one documented task with 16 artificial record scopes per partition. The same families are instantiated with different seeds, times and durations. These are **not 608 independent examples of human behavior**. The separate inherited suite was authored in another session following the protocol without the implementation, per its authoring notes. Its proposals are artificial but its source ledgers are participant-derived; it was **not** scored here.

| Locked synthetic test | Errors / denominator | Wilson 95% upper |
|---|---:|---:|
| Accepted a boundary-crossing claim | 0 / 80 | 4.58% |
| Accepted a perturbed factual, schema or citation claim | 0 / 240 | 1.58% |
| Rejected a correct claim | 0 / 224 | 1.69% |
| Misclassified an output-level case | 0 / 64 | 5.66% |
| Caveat disagreement / conversion disagreement | 0 / 16 each | 19.36% each |

608/608 matched on suite-dev; 608/608 on the single locked run (0.797 s measured inside the scorer, excluding process start/import). Each negative family, each positive group and each subcheck has a denominator and Wilson and record-cluster percentile interval in `data/trace/synthetic_test.json`. Resampling the 16 records gives `[0,0]` for error rates here because no sampled record contained a failure; it is not a population guarantee. Even the optimistic boundary Wilson upper bound crosses 2%. No mismatched cases to minimize. For a reproducible *rejected proposal*, see `tests/trace_fixtures/proposals.json`: the wrong 90 s claim cites the genuine duration entry, and the true 30 s value with a genuine but unrelated rank citation is also rejected.

15 TRACE-specific unit/integration tests passed, including 300 seeded malformed structures and two targeted mutation sentinels (disabling numerical or citation verification flips expected rejections). The tests of budget/duplicate submission and development-roster privacy use local mocks, not a provider or real records. This is not exhaustive fuzzing or a mutation score for the codebase. A dev-run serialization failure (NumPy boolean) was fixed **before** freeze; no verifier or scorer revision after viewing locked results. The entire historical suite was not run: some integration tests process real records. Production provider/schema acceptance, authorized real loader parity after the adapter change, and real S2 remain untested.

## Unanswered research questions

| Endpoint | Evidence available | Decision |
|---|---|---|
| S1 unsupported/boundary claims vs E1; E2.5 vs E3 verification-only contrast | No paid responses, no independent ratings | Not evaluated |
| S2 locked participant-derived benchmark | Matching implementation, frozen real sample and owner-local scorer prepared; real freeze/test not performed | Not evaluated; synthetic pass is not a substitute |
| S3 E3–E0 completeness lower bound above -10 points; <10% E3 empty | No independent salient evidence lists or E3 evaluation outputs | Not evaluated |
| S4 lower confidence bound on E3 preference >50% | No raters or preferences | Not evaluated |
| D/D+ prediction | Build-only; synthetic leakage/unit checks; no ranking outputs or target labels in prediction view | Deferred, not authorized |

Manifest counts are **inherited** from `docs/trace-handover.md`: pilot 20, evaluation 200, human audit 24, real suite-dev/test 24 activities each; participant-disjoint across partitions except that the audit is a subset of evaluation. Do not re-draw to improve class balance. Suite-test has only eight reversed-order negatives and no insufficient-reference cases according to its author. Real manifest Git blob at handover: `5deff819ad22dcc1c9cf2b4067e75c9a515ef976`; suite-dev `7e32549ba540839d2d25ac99c8739bc77f1b0048`; suite-test `53652f50a6e124e06c04987fa0d7893c91ecf643`. These Git object IDs identify existing assets; the owner-run real freeze separately calculates SHA-256.

## Limitations, access and next gate

- All explanation endpoints were proposed after the original holdout. No cross-site, clinical, caregiver-benefit or real-world monitoring validation. Known task identity and annotated boundaries are supplied; they are not recovered by TRACE.
- The verifier checks typed claims against a trusted extractor, not sensor calibration, clock correctness, completeness of capture, or the truth of a person's action. It cannot guard against every implication a reader draws from juxtaposed true sentences. Longer caveats can also make a factually correct explanation less useful.
- Statistical references describe the eligible training population; absence of an evaluable error annotation is not evidence of universally correct behavior. A verified change in fitted score at two durations is a model comparison, not a causal effect on the person.
- Despite the same budget instructions, free prose can exceed the requested sentence count. Prose segmentation, citation-pattern counts and keyword screens are descriptive, not independent factuality checks. Human judgement is required. A small, task/label-stratified audit estimates these cases, not a prevalence-weighted home population.
- Access incident **before the resumed synthetic-only work**: the handover smoke command loaded development records and rebuilt fold models; a suite-dev inspection exposed a small number of activity IDs and values to this session. Inspection of the inherited loader showed its development path also read a shared diagnosis table before filtering raw records. The historical smoke output reported 1,093 development activities and exact reconstruction; it is not an authorized TRACE evaluation. No deliberate holdout raw-record or protected LLM-cache evaluation, credentials read, external participant upload, or paid request. The resumed adapter instead uses the existing eligible development roster and stored binary labels; the mixed diagnosis table is not needed. Do not infer deleting this report would reverse prior access.
- TRACE external API expenditure: **USD 0**; no measured provider latency or token usage. Prior project spend USD 7.55; USD 12.45 remains, not authorized to spend. Details and planning bounds: `docs/trace-payload-inventory.md`.
- **Next owner decision:** authorize *local-only* processing for the pilot example and real suite, not network transfer. Stop on failed locked S2. Only then consider separately authorizing provider preflight and later a priced pilot. The owner must coordinate actual raters. No automatic publication, push or merge.
