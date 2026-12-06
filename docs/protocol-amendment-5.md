> **Public derivative** of `docs/protocol-amendment-5.md` (main:docs/protocol-amendment-5.md@9b9c741; original SHA-256 `c13ca9094c0ba681…`). Redactions: provider_batch_id x2. Wording and numbers are otherwise unchanged. The original is retained in the private research archive; see `RELEASE_MANIFEST.json`.

# Protocol amendment 5 — extending the holdout LLM comparison to the full primary holdout

Written 2026-12-03, on the project owner's instruction. It was committed before any extension call was made. It is logged in `docs/protocol-changes.md`.

## A5.a What changes

**Before.** The holdout LLM comparison (A2.c, run once at `evaluation-v1`) scored a cap-limited subset:
- 302 of the primary Option A holdout activities;
- the seeded task × label prefix of `evaluate_final.llm_pool`;
- capped at USD 12 = USD 20 total minus the USD 8 development reserve.

**The cap was a budget limit, not a scientific choice.** No part of the protocol chose 302 activities for statistical reasons. The subset size was whatever fitted the money available.

**The owner has removed the cap.** The extension scores **only the remaining primary holdout activities not in the 302-activity subset** (expected: 158, for 460 in total). It uses the same frozen setup as the first run:

| Element | Value |
|---|---|
| Prompts | the three frozen prompts (conditions A, B, C); prompt hash `5f7da38c…5705`, unchanged |
| Model | `claude-opus-5-5` |
| Settings | `max_tokens` 1024, effort `low`, the same JSON output schemas |
| Request builder | `run_llm_baseline.build_request` (file unchanged; frozen SHA-256 unchanged) |
| Ordering | the same `llm_pool` |
| Parse rule | the same: a response counts only if it succeeded and parsed to a numeric `review_score`; otherwise the activity is dropped from every row |

**Nothing already scored is re-scored.** The 302 activities keep their existing responses (batch `msgbatch_[redacted]`).

## A5.b Which result is primary

- **The prespecified 302-activity subset result stays the primary holdout LLM result.**
- The full 460-activity result is reported **next to it, as a logged extension**, with the same table and the same paired differences.
- Where the two differ, the 302-activity result governs every statement of the primary result.

## A5.c Who had seen holdout LLM results before this decision (disclosure)

- **Claude had viewed the holdout LLM results before this decision.**
  - After the owner's run and merge (11:41–11:45), Claude read `data/final/holdout/internal/llm_merge.json`. That covered pooled AUROC, AUPRC and top-k metrics with CIs, the paired differences, within-person results, score ranges and per-condition token cost.
  - Claude wrote these into `docs/final-results.md` §5.1 and `data/interface/results.json`, and committed them locally at 11:48 (commit `91e5ded`).
  - This happened before the owner's instruction to extend arrived.
  - Claude had not yet reported the numbers in the conversation when the instruction arrived.
- **The owner's own commands printed no metric.**
  - The `--confirm` step prints batch status, token counts and cost.
  - `llm-merge` prints only the number of merged activities ("merged on 302 activities").
  - Whether the owner opened the result files was for the owner to state. **The owner's statement (2026-12-03, after the extension run): "I did not open any holdout LLM result file before deciding to extend."**
- **Consequence.** The decision to extend was made after holdout LLM results existed and had been seen by Claude, though not by the owner. The extension therefore cannot be treated as blind to those results. This is the reason the 302-activity result stays primary (A5.b), and the 460-activity result is labelled an extension.

## A5.d Implementation and safeguards

**The new code.** A separate step in `scripts/evaluate_final.py`, with two commands:
- `llm-extend` (plan, or `--confirm` to submit);
- `llm-extend-merge`.

Both run only at the new tag `evaluation-v1-llm-ext`. The earlier commands (`evaluate`, `llm`, `llm-merge`) still require exactly `evaluation-v1`, so they refuse at the new tag.

**Before any submission, `llm-extend`:**
- requires `--authorize-holdout`, HEAD exactly at `evaluation-v1-llm-ext`, no modified tracked file except the execution log, and every frozen artefact matching its hash;
- requires the earlier holdout LLM results and state, with the same prompt hash, and checks that the earlier subset is exactly the leading prefix of `llm_pool`;
- builds requests **only** for activities with no existing response in any condition;
  - it refuses if any request ID already exists in the earlier results;
  - it refuses if the number of remaining activities is not 158;
- requires the model ID returned by the API to equal the earlier run's;
- aborts if the worst-case cost estimate exceeds **USD 10**. This is a sanity check only; no subset is shrunk to fit it.

**Logging.**
- It logs `started` and `completed` under a **separate kind, `llm_holdout_extension`**. It is a new owner-run step, not a repeat of `llm_holdout`.
- A second start of the extension is refused.
- `--acknowledge-repeat` is not accepted by the extension, and is never used on the earlier step.

**Separate output files** (the earlier files are never overwritten):
- `data/final/holdout/internal/llm_ext_batch.json`
- `data/final/holdout/internal/llm_ext_results.jsonl`
- `data/final/holdout/internal/llm_merge_full460.json`

**Frozen-file changes.** The changes touch two hashed code files:
- `scripts/unspoken_data.py`: the holdout lock now also accepts the extension tag;
- `scripts/evaluate_final.py`: the new commands.

Their entries in `data/final/frozen_config.json` are re-hashed. The earlier hashes are kept in the same file under `amendment_5`. No model, threshold, feature, calibration, endpoint, prompt or other frozen artefact changes.

## A5.e Not changed

- The main holdout evaluation (`evaluate`) is not re-run.
- The earlier `llm_holdout` step is not repeated.
- No Study A or Study B result changes.
- The development LLM comparison is unchanged.

## A5.f Run record (added after the extension run)

- **Batch:** `msgbatch_[redacted]`, run by the owner at tag `evaluation-v1-llm-ext` (commit `6bdda27`), from a separate worktree.
- **Execution log:** `llm_holdout_extension` started at 11:54:28 and completed at 11:57:30. There was no repeat.
- **Requests:** 158 activities × 3 conditions = 474 requests. All 474 succeeded and parsed, with model `claude-opus-5-5` and prompt hash `5f7da38c…5705`.
- **No overlap:** none with the 302 activities or their 906 responses. Those earlier files are byte-identical before and after.
- **Cost:** USD 1.80 (worst-case estimate USD 6.32; sanity limit USD 10).
- **Merged:** `llm_merge_full460.json`, 460 activities, no failures.
- **Results:** `docs/final-results.md` §5.1.
