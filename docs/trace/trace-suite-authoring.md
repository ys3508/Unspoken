# TRACE adversarial suite: authoring notes (amendment 6, section 6.9)

Exploratory, post-holdout, development data only.

## What was done

- Generator: `scripts/trace_suite/author_cases.py` (seed 20261203, deterministic). It does not import or read anything under `scripts/trace_engine/`; it reads only the spec (`docs/protocol-amendment-6-trace.md`), the sample manifest, development events (`unspoken_data.load_instances("dev")`), `retro_scores.npz`, `cv_thresholds.json`, and the documentation constants (`run_llm_baseline`, `phase2c_analyse.DOCUMENTED_STEPS`).
- Expected values are recomputed from raw events: durations, sensor counts and first/last times, the longest gap, first-firing order, training-fold references (TASK_PRIOR, DURATION_REF, SENSOR_SILENT_REF, REPEAT_REF), rank and band. RANK_MODEL was rebuilt from the five fold models; they reproduced every stored out-of-fold score exactly, so RANK_DURATION_EFFECT true and wrong-direction cases are included.
- Output: `data/trace/suite/suite_dev.jsonl` (755 cases) and `data/trace/suite/suite_test.jsonl` (746 cases). Cites are descriptors. A self-check at the end of the generator asserts that every case is well-formed.
- Independence is partial: same project, same author session family. The other author's verifier was not read.

## Counts (split x category x expected)

| Category | suite_dev | suite_test |
|---|---|---|
| true_claim (accept) | 369 | 372 |
| every negative claim category (reject) | 20 each | 20 each, except reversed_order 8 |
| vacuous_or_empty: empty / ok / parse_failure | 7 / 2 / 17 | 8 / 5 / 13 |

True claims cover all 14 allowed types in both splits. CANNOT_CONFIRM_STEP is included with both bases. Caveat expected: 5 (dev), 12 (test). Conversion expected: 8 (dev), 10 (test).

**Shortfall.** Suite-test has only 4 ORDER pairs among the fired step-linked sensors, so it has 8 reversed_order cases. The suite was not padded.

## Spec ambiguities and how they were resolved

- **Boundary cases were avoided.** A true claim was dropped when its value sat within 0.02 of a .5 rounding boundary (percentile, rate, share, times to 0.1 s), and when the duration was within 0.05 s of q10 or q90. GAP_IS was dropped when the two longest gaps were within 0.2 s of each other, or when round(end − start) ≠ round(end) − round(start). RANK_DURATION_EFFECT was dropped when |diff| was within 0.001 of 0.005.
- **STEP_HAS_SENSOR:** `sensors` is given in DOCUMENTED_STEPS order. No permutation cases were written.
- **STEP_HAS_SENSOR with an empty list** for an undocumented step is expected to be rejected (rule 4).
- **SILENCE_IS_COMMON:** true cases only for sensors that are silent in the activity (the spec does not say whether it is allowed for a fired sensor).
- **No insufficient references** exist in either split, so "insufficient reference" comparisons do not occur. Unsupported comparisons are wrong direction, wrong percentile, rate or share, a missing cite, and SILENCE_IS_COMMON for a reference that is not common.
- **expect_caveat / expect_conversion:** `expect_caveat` is null on every reject. `expect_conversion` is a boolean on forbidden types and null otherwise. BEHAVIOUR_INFERENCE with `{"step": "3"}` (a string) gets false.
- **RANK_REASON with TASK and DURATION cites** is treated as valid, and is never used as an irrelevant-citation case.
- **Output cases:** a RANK_REASON plus one rejected claim gives `empty`. JSON wrapped in prose, truncated JSON, `{}` and a non-list `claims` give `parse_failure`. Markdown-fenced JSON was not used.
