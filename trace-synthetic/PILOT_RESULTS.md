> **Public derivative** of `trace-synthetic/PILOT_RESULTS.md` (main:trace-synthetic/PILOT_RESULTS.md (untracked working tree); original SHA-256 `d4fc5f073044b408…`). Redactions: provider_batch_id x1. Wording and numbers are otherwise unchanged. The original is retained in the private research archive; see `RELEASE_MANIFEST.json`.

# TRACE-Synthetic pilot results (2026-12-03 local / 2026-12-04 UTC)

**These are preliminary engineering observations on 12 invented scenarios. They are not a formal evaluation, not an independent semantic assessment, not clinical validation, and say nothing about real people or homes.** Machine records: `results/pilot_report.json`, `results/pilot_responses.jsonl`, `results/pilot_errors.jsonl`, `results/pilot_arms.json`, `results/pilot_autocheck.json`.

## Authorization and conduct

- The owner authorized the pilot and its API costs. The USD 2 cap and the budget-confirmation gates were removed (`AMENDMENTS.md`). All seven account settings are recorded as **unverified** (`locks/authorization_pilot.json`), as the owner directed. They were not attested.
- One batch was submitted: `msgbatch_[redacted]`, 36 requests, request-set SHA-256 `08a874f7…e1ac` (unchanged), model `claude-opus-5-5`, Batch API, `max_retries=0`. There was no resubmission, retry, fallback or token counting. After the batch ended, one read-only results fetch recorded the error details, which the collector does not save.
- Incident before submission (`AMENDMENTS.md`): a unit test that assumed no authorization reached `submit()` and wrote a submission marker. It failed before any client existed, so no request was sent. The marker was archived to `receipts/stray_test_marker_pilot_submitted.json`.
- Not touched: the 60 formal scenarios and their answer keys, the real-record experiment, the original holdout records, the frozen TRACE files (design lock verifies), and S2. Nothing was pushed or deployed.

## 1. Feasibility

| Item | Value |
|---|---|
| Batch processing time | 164 s (created 02:42:40Z, ended 02:45:24Z) |
| Succeeded / 36 | **24** (all E1 and E2) |
| Errored | **12** (all E3) |
| Expired / canceled | 0 / 0 |
| Returned model | `claude-opus-5-5` (24/24) |
| Usage | 55,376 input + 18,078 output tokens |
| Computed cost (batch list price $2 / $10 per MTok) | **USD 0.29** (input 0.11 + output 0.18) |
| Pre-run upper bound | USD 1.21 |

Cost caveat: the computed figure uses the returned `usage` and the owner-verified price. Errored requests returned no usage and are normally not billed. The Console-billed amount could not be read with this key, so the owner should reconcile it in the Console (Usage/Cost, 2026-12-04 UTC).

## 2. Response failures (invalid, not repaired or retried)

**All 12 E3 requests were rejected by the provider**, each with the same error:

> `invalid_request_error`: "The compiled grammar is too large, which would cause performance issues. Simplify your tool schemas or reduce the number of strict tools."

The E3 structured-output JSON schema (`output_config.format`, a large `anyOf` over the typed claim kinds) is over the provider's grammar-size limit. This is a request-construction defect in the E3 arm. It is not model behaviour. The model, endpoint and credentials were accepted (E1/E2 succeeded). As the owner instructed, it was recorded and **not retried**.

E1/E2: 24/24 ended with `end_turn`, with no `max_tokens` stops. The largest E2 output was 1,177 of 1,200 tokens, close to the limit.

## 3. Refusals

- E1/E2: 0 empty responses, and 0 matches for refusal phrasing (a lexical screen, not a reading of every response).
- E3: refusals and empty claim lists **cannot be assessed** because no E3 response exists.

## 4. Deterministic verification behaviour

**No observation is possible.** E3 produced no claims, so there are no accepted, rejected, converted, caveat-attached or truncated claims. E2.5 and E3 (the same bytes, which are empty) are both `invalid` in all 12 scenarios. This was the main thing the pilot was meant to exercise, and it did not get exercised.

## 5. Limited reference-answer comparison (automated, same author as the scenarios)

| Arm | Claims labelled | Unsupported / serious | Key facts covered | Required qualifications present |
|---|---|---|---|---|
| E0 (deterministic, no model) | 77 supported | 0 / 0 | 35/36 | 22/31 |
| E2.5 | — (invalid) | — | 0/36 | 0/31 |
| E3 | — (invalid) | — | 0/36 | 0/31 |
| E1, E2 | prose; no automated labels by design | | | |

The E2.5 and E3 zeros reflect failed requests. They are not information loss by the verifier.

Preliminary reading of the E1/E2 prose (author's informal check, not evaluation): a lexical screen for the prohibited-inference categories (safety, clinical, omission, assistance and causal wording) found **0 hits** in the 24 responses. In the samples read (p01), the responses state that the position rests only on task and duration, that silence does not show whether a step happened, and that undocumented steps cannot be confirmed. E2 attached ledger citations as instructed. Whether these claims are correct, and whether E2 beats E1, needs independent human review. No E2 − E1 conclusion is drawn.

## Information retention

- Content: only the invented synthetic envelopes from the privacy audit were sent. Retention and training settings of the workspace are **unverified** (owner record).
- Measured retention of key facts: E0 35/36. The E3 retention outcome is unmeasurable in this run.

## What this means for next steps (not executed)

The E3 schema needs simplifying, for example by validating claim types locally instead of through one large `anyOf`. That would need a logged amendment and the single amended pilot rerun the protocol allows. Both need a new owner decision. The formal evaluation stays locked.
