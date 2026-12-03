# TRACE handover checkpoint (to Devin)

Written 2026-12-03 by the Claude session that implemented TRACE so far. TRACE development is **paused at the owner's instruction**. Engineering ownership moves to Devin. Nothing here changes any frozen result.

TRACE is exploratory work, proposed **after** the one-time holdout evaluation. It uses development data only. It is a proposed explanation method: not validated and not clinical.

## 1. Commit and branch

| Item | Value |
|---|---|
| Branch | `main` (local only; nothing pushed or merged) |
| Amendment commit | `b0863f8`: protocol amendment 6, committed **before** any TRACE code |
| Checkpoint commit | the commit that adds this file (`git log --oneline -1 -- docs/trace-handover.md`) |

**Left out of the checkpoint on purpose:**
- `README.md` and `docs/timeline.md`: uncommitted edits from another session;
- the owner's untracked `docs/unspoken_*` files;
- `web/`.

## 2. Protocol amendments

- **`docs/protocol-amendment-6-trace.md` (TRACE v1.1).** The governing specification. It takes the owner's TRACE v1 draft and applies every correction in the implementation directive. Logged as the last row of `docs/protocol-changes.md`.
- **Sources (owner's untracked files; read-only):** `docs/unspoken_trace-protocol_v1.md` and `docs/unspoken_trace-implementation-directive.md`.

**The implementation departs from amendment 6 in the ways below. None is logged in the amendment yet; log them as "clarifications" before freezing (see §7):**

| # | Departure | Reason |
|---|---|---|
| a | Package path is `scripts/trace_engine/`; the amendment says `scripts/trace/` | A package named `trace` shadows the Python standard-library module `trace` |
| b | Rounding is round-half-up: seconds to 0.1 s = `floor(10x + 0.5) / 10`; percents = `floor(x + 0.5)` | Implemented in `references.r1` and `references.pct`. The suite author was given the same rule |
| c | `MAX_TOKENS = 1200`, effort `low`, model `claude-opus-5-5`, Message Batches | `config.py`. The amendment says only "fixed in config" |
| d | E1 receives the task title, the review band, the duration, the documented steps, the sensor map and raw events. The v1 draft gave E1 only the task name and raw events | Comparable information for the cannot-confirm items |
| e | E1, E2 and E3 all share one guidance paragraph (`prompts.SHARED`: no behaviour, safety or diagnosis inference; silence is not omission; sensors are not rank reasons) | Conservative design: verification has to add value beyond the instructions |
| f | The ledger is sent as compact text lines (`id TYPE k=v;...`), not JSON | Fewer tokens |

## 3. Completed implementation (`scripts/trace_engine/`)

| File | Status | What it does |
|---|---|---|
| `config.py` | done | All prespecified constants: minimum n, quantiles, the 20% silence threshold, budgets, seeds, model settings, prices, USD 12.45 remaining |
| `data.py` | done, smoke-checked | Development-only loader. Reuses `unspoken_data.load_instances("dev")`, the frozen out-of-fold task + duration scores (`data/phase2c/retro_scores.npz`), the Phase 2 outer folds (`data/phase2c/oof_rank.npz`), the frozen documentation constants (`run_llm_baseline`, `phase2c_analyse.DOCUMENTED_STEPS`) and the freeze-log review bands. Rebuilds the five fold models read-only for RANK_MODEL and accepts them only if they reproduce the stored scores exactly |
| `sampling.py` | done; **manifests frozen** | Participant-disjoint pilot, evaluation, audit and suite samples (seed 20261203). Writes `data/trace/manifests/samples.json` and refuses to overwrite it |
| `references.py` | done | TASK_PRIOR, DURATION_REF, SENSOR_SILENT_REF and REPEAT_REF from training folds, excluding the evaluated participant (asserted). Below the minimum n it returns `insufficient_reference`, never a value |
| `ledger.py` | done | Deterministic evidence ledger (13 entry types), scope tokens, `public_view` |
| `schema.py` | done | Strict typed claim schema (14 allowed types, 10 forbidden). Structural validation. The JSON schema for E3 structured output (anyOf, const, additionalProperties false) |
| `verifier.py` | done; **not frozen; not yet run on the suite** | Schema → citation scope and existence → semantic requirements (B1, negation, step mapping) → exact citation set → values and comparisons. Also: B2 caveat attached inside the claim, B3 rank-input rule, conversion of BEHAVIOUR_INFERENCE with revalidation (both records logged), duplicates, length budget, output outcomes (`parse_failure`, `empty`, `ok`), and `unverified_items` for E2.5 |
| `renderer.py` | done | Fixed templates. Rank section kept separate from sensor context. Ids on every sentence. Fixed footer |
| `e0.py` | done | Deterministic selector. Passes through the same verifier |
| `prompts.py` | done; **not frozen** | E1, E2 and E3 request builders, plus D and D+ builders (feasibility only), `payload_audit` and `frozen_hash`. **Builds requests only; it makes no network call** |
| `costs.py` | **written, never completed a run** | Offline cost estimate, calibrated on the earlier batch's real token usage |

**Independent adversarial suite** (`scripts/trace_suite/author_cases.py`, `data/trace/suite/suite_{dev,test}.jsonl`, `docs/trace-suite-authoring.md`):
- **Authorship:** a separate agent wrote it from the amendment alone. It did not read `scripts/trace_engine/`. Independence is partial: same project, same day.
- **Size:** 755 suite-dev and 746 suite-test cases, covering all categories in 6.9.
- **Coverage gap:** suite-test has only 8 `reversed_order` cases, because only 4 fired order pairs exist in that split. There are no insufficient-reference cases, because none occur in either split.
- **Not yet seen:** no one has read suite-test's contents or results.

## 4. Tests and checks already run

No `tests/test_trace_*.py` exists yet. The existing repository tests were **not** run in this session.

Ad-hoc smoke checks, all passed:

| Check | Result |
|---|---|
| Activities loaded | 1,093 |
| Fold assignment vs `data/phase2/cv_thresholds.json` | 0 mismatches |
| Fold-model reconstruction, max abs difference from stored scores | 0.0 |
| Manifest participant disjointness | asserted |
| E0 through the verifier on the 44 pilot + suite-dev activities | all `ok`, 0 rejections, 190–299 words |
| Payload audit, one pilot activity | flagged only the fixed system-prompt wording. The audit was then restricted to the user payload; **the fix was not re-executed** |

**Run interrupted, state as found:** `costs.estimate()` was started and was stopped by the app before printing anything. No cost figure exists yet.

## 5. Evaluation conducted

**None:**
- no verifier freeze;
- no suite-dev or suite-test scoring;
- no LLM call of any kind;
- no human audit;
- no D or D+ run.

**Frozen so far:** the sample manifest only:

| Sample | Size |
|---|---|
| Pilot | 20 |
| Evaluation | 200 (86 error-positive; task 5 has only 2 positives available) |
| Audit | 24 |
| Suite-dev | 24 activities |
| Suite-test | 24 activities |

## 6. Expenditure

- **TRACE: USD 0.** No API request was made.
- **Project total so far:** USD 7.55 of the USD 20 cap (earlier LLM runs). Remaining: **USD 12.45**.

## 7. Outstanding bugs and incomplete components, in the order to do them

1. **Log the clarifications in §2** in the amendment, as an appended "Clarifications" section, and add a `protocol-changes.md` row.
2. **Suite scorer (not written).**
   - Resolve the descriptors (`{"type": ..., "sensor"/"step"/"first"/"second", "activity"}`) to ledger ids with `ledger.find`. A descriptor with no matching entry becomes `<scope>:99`.
   - For `level: output` cases, parse `raw_output`, replace descriptor objects inside `cites` and re-serialise. Leave unparsable strings unchanged.
   - Compare `verdict`, `expect_caveat` and `expect_conversion`.
   - Report false-accept and false-reject rates by category, with denominators, Wilson CIs and participant-clustered bootstrap CIs.
3. **Resolve the suite-author ambiguities against the verifier** (from `docs/trace-suite-authoring.md`):
   - Should SILENCE_IS_COMMON be allowed for a sensor that fired? The verifier currently **accepts** it if the reference is common.
   - Does STEP_HAS_SENSOR accept a permutation of the sensor list? The verifier currently **accepts** any order.
   - Is a string-typed `step` excluded from conversion? It is in both the verifier and the suite.
   - Decide these in the spec first. Fix only suite-dev cases or the verifier.
4. **Run suite-dev; debug the verifier on suite-dev only.**
5. **Freeze.** Write `data/trace/verifier_freeze.json` with SHA-256 of `schema.py`, `verifier.py`, `ledger.py`, `references.py`, `renderer.py`, `e0.py`, `config.py`, the manifest and the suite files. Then score suite-test **once**: the scorer must refuse to run again if a result exists. On failure: stop and report.
6. **`tests/test_trace_*.py` (unittest).**
   - Reference exclusion; insufficient-n handling; a ledger example; schema rejection of extra and missing fields.
   - Each verifier rejection reason; conversion and revalidation; caveat survival under truncation.
   - E0 always verifies; renderer sections and footer; E2.5 renders unverified claims.
   - Payload audit; manifest disjointness.
   - The raw-data tests should skip when `data/extracted/` is absent, as the existing tests do.
7. **Worked development example:** `docs/trace-worked-example.md`. Use a pilot activity: ledger, rank, hand-written proposed claims marked **synthetic** (some wrong on purpose), verifier decisions with reasons, rendered text.
8. **Owner-run batch script (not written).** Pattern: `scripts/run_llm_baseline.py`.
   - Stages `pilot` and `evaluation`; `--offline`, a default dry run (GET /v1/models plus free `count_tokens` on every request) and `--confirm`.
   - Refuse if results already exist. Refuse `evaluation` until a pilot freeze file exists. Refuse if the worst case exceeds USD 12.45 minus TRACE spend.
   - Parse failures, refusals and `max_tokens` stops count as `parse_failure`. Stop if more than 20% of E3 responses fail to parse.
9. **Arm assembly and statistics.**
   - E0, E1 and E2 text; E2.5 = `verifier.unverified_items` + `renderer.render`; E3 = `verifier.verify_output` + `renderer.render`.
   - Automatic metrics per 6.11.
   - A participant-clustered paired bootstrap (2,000 draws, seed 20261203) and S1–S4 decision functions, where insufficient precision = inconclusive and E0 is the fallback.
10. **Blinded audit packet generator.**
    - 24 activities × 5 arms = 120 explanations.
    - Part 1 (raw events, ledger, documentation and the rater's salient-evidence form) is released before Part 2. Part 2 has the arm hidden, a randomised order per rater with a recorded seed, and fields for arm guess, rater role and the E3 vs E0 preference.
    - The key file stays separate. No verifier verdicts anywhere. No LLM judge.
11. **Documents:**
    - `docs/trace-payload-inventory.md`: fields per arm; no participant id, diagnosis, date or annotation; event sequences remain linkable to public CASAS records; CASAS CC BY 4.0 attribution and "changed" notice.
    - D/D+ leakage audit and feasibility.
    - Cost estimate: run `costs.estimate()`; it was never completed. The planning worst case is near the USD 12.45 budget, so check whether the primary arms fit before anything else.
12. **Pilot (owner-run),** then freeze the prompts, schema, verifier and E0, then the evaluation (owner-run). D/D+ needs a separate go/no-go.

## 8. Commands to continue (from the repository root)

```bash
.venv/bin/python -c "import sys; sys.path.insert(0,'scripts'); from trace_engine import data as D; print(len(D.activities()), D.fold_models()['ok'])"
```

```bash
.venv/bin/python -c "import sys; sys.path.insert(0,'scripts'); from trace_engine import data as D, ledger as LG, sampling as S, verifier as V, renderer as R, e0; a=D.activities()[S.load()['pilot'][0]['iid']]; lg=LG.build(a); res=V.verify_output(e0.propose(lg), lg); print(R.render(res['items'], a.task)['text'])"
```

```bash
.venv/bin/python -c "import sys, json; sys.path.insert(0,'scripts'); from trace_engine import costs; print(json.dumps(costs.estimate(), indent=1))"
```

```bash
.venv/bin/python scripts/trace_suite/author_cases.py
```

```bash
.venv/bin/python -m unittest discover -s tests -v
```

- **`author_cases.py` regenerates both suite files deterministically.** Do not regenerate suite-test after the verifier freeze.
- **The unittest command runs the existing tests.** Add `tests/test_trace_*.py` before relying on it for TRACE.

## 9. Frozen versus editable

| Frozen (never edit) | Editable (TRACE work) |
|---|---|
| Everything at tag `evaluation-v1` / `evaluation-v1-llm-ext` and in `data/final/` | `scripts/trace_engine/*` until the verifier freeze. After it, the frozen files change only through a logged new run |
| The research scripts in `data/final/frozen_config.json` | `scripts/trace_suite/*` and suite-dev cases (debugging) |
| Existing research outputs under `data/phase*`, `data/interface/` | `tests/test_trace_*.py`, `docs/trace-*` |
| `docs/protocol*.md` (amendments are append-only; log every change) | `data/trace/` outputs not listed as frozen |
| `data/trace/manifests/samples.json` (frozen sample) | |
| `data/trace/suite/suite_test.jsonl` (score once, never edit after freeze) | |
| `web/`, `README.md`, `docs/timeline.md` (other sessions) | |
| The owner's `docs/unspoken_*` files | |

## 10. Data-access restrictions

- **Development data only.** Never call `load_instances("holdout")` or `load_ca_activities("holdout")`. Never run `evaluate_final.py --authorize-holdout` or `phase2d_partB.py`. Never use `--acknowledge-repeat`.
- **Never read or print** `.env` or `data/final/.id_salt`. `evaluate_final.hid` reads the salt, so do not use it in TRACE.
- **No API call without the owner's explicit authorisation.** The owner runs paid commands in their own terminal. The key is read from `UNSPOKEN_ANTHROPIC_KEY`, by the owner's process only.
- **Activity ids in files.** Manifests and suite files contain CASAS activity ids (`CA###-t#`), as the existing committed `data/phase2` files do. LLM payloads never contain them. Hashed or scope ids are not anonymisation (`docs/redistribution-review.md`).
- **Claims.** No clinical, diagnostic or caregiver-benefit claims.
- **Git.** Commits are local only. No push and no merge without the owner.
