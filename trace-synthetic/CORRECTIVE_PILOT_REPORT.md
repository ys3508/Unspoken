> **Public derivative** of `trace-synthetic/CORRECTIVE_PILOT_REPORT.md` (main:trace-synthetic/CORRECTIVE_PILOT_REPORT.md (untracked working tree); original SHA-256 `99743febc6ffd64d…`). Redactions: provider_batch_id x2. Wording and numbers are otherwise unchanged. The original is retained in the private research archive; see `RELEASE_MANIFEST.json`.

# TRACE-Synthetic — Corrective Pilot Report

**Status: experimental execution closed** (`locks/execution_closed.json`). This report covers two pilot batches on the same 12 **invented** scenarios. Every result here is preliminary engineering evidence. It is not a formal evaluation, not an independent semantic assessment, not clinical validation, and not evidence about real people or homes. The two pilots used **different E3 generation conditions** and are never pooled.

Machine-readable records:
- Corrective results: `results/corrective/pilot_report.json` (plus `pilot_responses.jsonl`, `pilot_transport.json`, `pilot_arms.json`, `pilot_autocheck.json`, `pilot_batch.json`).
- Audit: `receipts/corrective/execution_audit.json`, `privacy_audit.json`, `outbound_pilot.jsonl`, `first_pilot_preservation.json`.
- First pilot: `PILOT_RESULTS.md` and `results/pilot_*` (unchanged).

## 1. What was fixed

| | First pilot E3 | Corrective E3 |
|---|---|---|
| Output schema | frozen `anyOf` over 15 strict claim objects, each with a nested strict `fields` object (31 object nodes, 5,813 B) | flat transport: `{type: enum(same 15), fields_json: string, cites: [string]}` (2 object nodes, 645 B, no union, no optional property) |
| Provider result | 12/12 rejected: "The compiled grammar is too large…" | 12/12 succeeded |
| System prompt | frozen E3 prompt | the same prompt, byte for byte, plus an appended transport note |
| Field typing | enforced by provider grammar and by local frozen validation | enforced **only** by local frozen validation (`schema.check_schema` inside the frozen verifier) |

The rejected schema was within the published explicit limits (0 optional parameters, 1 union parameter). It failed the provider's internal limit on compiled grammar size.

Unchanged:
- the frozen TRACE schema, verifier, renderer, ledger, references and E0 (9 pinned files, hash-verified);
- the design freeze (60 evaluation scenarios, answer keys, rubric, outcomes);
- the pilot scenarios and answers;
- the 24 E1/E2 request envelopes (byte-identical);
- model, `max_tokens` and effort.

`fields_json` is decoded with the frozen strict JSON parser, with no repair or coercion. E2.5 and E3 consume the same decoded bytes of each response (12/12 verified). Request-set SHA-256: first `08a874f7…e1ac`, corrective `ef19f8b8…b217`. Full amendment text: `AMENDMENTS.md`.

The test-isolation fix applied before execution:
- sandbox flag;
- temporary lock and result directories;
- the `anthropic` import is blocked;
- sockets are blocked;
- the real records are checked unchanged with dummy credentials and full fake authorizations present.

30 tests pass.

## 2. Side-by-side summary

| | First pilot (`msgbatch_[redacted]`) | Corrective pilot (`msgbatch_[redacted]`) |
|---|---|---|
| E3 condition | frozen `anyOf` schema | transport schema (amended) |
| Processing time | 164 s | 81 s |
| Succeeded / 36 | 24 (E1 12, E2 12) | **36** (E1 12, E2 12, E3 12) |
| Provider errors | 12 (all E3, grammar too large) | 0 |
| Refusals (`stop_reason: refusal`) | 0 | 0 |
| `max_tokens` stops | 0 | 0 |
| E3 / E2.5 valid scenarios | 0 / 0 | 12 / 12 |
| E3 claims proposed → accepted | — | 80 → 80 (0 rejected) |
| Tokens in / out | 55,376 / 18,078 | 100,002 / 23,045 (6,411 thinking, counted as output) |
| Cost (batch list price $2 / $10 per MTok) | **$0.29** | **$0.43** |

**Total for both pilots: about $0.72.** This is computed from the usage the API returned. The Console-billed amount was not read, so the owner should reconcile it there. The provider reported `service_tier: batch`, `speed: standard` and `inference_geo: global` on every request (no regional premium).

E1 and E2 were sent byte-identically in both pilots. Their outputs differ between runs (E1 output 7,811 vs 7,273 tokens), as expected for sampled generation. They are not pooled.

## 3. Corrective pilot: detailed results

### 3.1 Request outcomes by arm
E1 12/12, E2 12/12 and E3 12/12 succeeded, all ending with `end_turn`. The largest outputs were E1 719, E2 1,187 (close to the 1,200 limit) and E3 589 tokens. There were no schema-compilation errors and no provider errors.

### 3.2 Invalid outputs and refusals
- E3 top-level parse failures: 0. E3 empty claim lists: 0. E1/E2 empty texts: 0.
- `stop_reason: refusal`: 0.
- The lexical refusal screen found 0 hits.

### 3.3 Transport, original schema and verifier (recorded separately)

| Level | Count |
|---|---|
| Transport failures (shape, `fields_json` not JSON or not an object) | **0** |
| Original frozen-schema failures | **0** |
| Verifier rejections (any reason) | **0** |

### 3.4 E2.5: candidate claims before verification
80 candidate claims were decoded, and 80 were rendered as unverified (0 unrenderable). By type:

| Claim type | Count |
|---|---:|
| CANNOT_CONFIRM_STEP | 20 |
| RANK_REASON | 12 |
| DURATION_COMPARED_TO_TYPICAL | 11 |
| GAP_IS | 10 |
| TASK_ERROR_RATE | 9 |
| RANK_DURATION_EFFECT | 5 |
| SENSOR_NOT_RECORDED | 3 |
| REPEAT_OBSERVED | 3 |
| SILENCE_IS_COMMON | 2 |
| TASK_IS | 2 |
| DURATION_IS | 2 |
| SENSOR_COUNT_IS | 1 |

Each scenario had 6–8 claims, all within the budget of 5 statements plus 3 cannot-confirm items.

### 3.5 E3: accepted, rejected, transformed and qualified claims
- **Accepted 80, rejected 0, converted 0, truncated 0.**
- **Caveats attached: 5** (silence-reference qualifications, e.g. "sensor ZV122 also recorded nothing in 36% of 25 reference activities").
- E3 showed exactly the same 80 claims as E2.5. In this pilot, the only visible effect of verification was these 5 caveats.

### 3.6 Evidence-boundary enforcement
**Not exercised.** The model proposed no claim with a wrong value, a wrong or out-of-scope citation, an unsupported comparison, or a ranking input other than task and duration. So the verifier had nothing to reject.

The structural boundary held:
- the grammar admits only the 15 allowed types, so no forbidden type can be produced;
- the BEHAVIOUR_INFERENCE conversion path therefore remains unreachable under both schemas.

**This pilot gives no evidence about how well the verifier catches errors in real model output.** The existing local tests (injected wrong values) remain the only evidence for that.

### 3.7 Reference-answer comparison (automated; written by the scenario author; not independent)

| Arm | Valid | Claims: supported / unsupported / serious | Correct citations | Key facts covered | Required qualifications present |
|---|---:|---|---|---:|---:|
| E0 (deterministic) | 12 | 77 / 0 / 0 | 77/77 | 35/36 | 22/31 |
| E2.5 (unverified) | 12 | 80 / 0 / 0 | 80/80 | 35/36 | 23/31 |
| E3 (verified) | 12 | 80 / 0 / 0 | 80/80 | 35/36 | 24/31 |

E1/E2 prose was not auto-labelled, by design. "Supported" means the claim matches the author's reference key. It does not mean an independent judge found it correct.

### 3.8 Supported-information retention
The three typed arms each covered 35 of 36 key facts, but they missed different ones:
- **p09:** E0 missed `K-PART-JW103` (the silent utility-tap sensor). E2.5 and E3 included it.
- **p12:** E2.5 and E3 missed `K-STEP-2`. The model used its 3 cannot-confirm slots on steps 4, 3 and 1, and step 2 was cut by the budget it chose. E0 listed it.

The verifier never removed a supported claim.

### 3.9 Representative examples
- **Successful (p01, E3):** routine band, citing only task and duration; duration at the 56th percentile (n=25); "no event from ZV122 … does not show that a step was skipped", with the caveat "silent in 36% of 25 reference activities"; step 2 cannot be confirmed (sensor silent); step 3 has no documented sensor. Every value and citation matches the ledger.
- **Unfavourable, selection (p12, E3):** a 435-second activity with no sensor events at all. E3 reported steps 4, 3 and 1 as unconfirmable and left out step 2, which the reference key counts as a key fact. E0's fixed ordering included it.
- **Screen false positive (E1-012):** the lexical screen flagged "skipped", but the sentence correctly says that silence "does not show whether any step was done or skipped". Lexical screening cannot replace human reading.

## 4. Limitations
1. There are 12 invented scenarios written by the same author as the answer keys and the oracle. Counts are descriptive only, with no intervals, no success criteria and no E2 − E1 or E3 − E0 conclusions.
2. The verifier rejected nothing, so the pilot does not test error-catching. E2.5 and E3 differ only by 5 caveats.
3. The corrective E3 is a revised condition, because field typing moved from the provider grammar to local validation. It is not comparable with any result from a grammar-typed `fields` schema.
4. The E1/E2 prose has no automated or human semantic assessment. Human review (`HUMAN_REVIEW.md`, `run.py packet`) was not done.
5. Account settings (retention, training, workspace, access, region) remain **unverified**. The data was synthetic only.
6. Cost is computed, not billed.

## 5. Reporting paragraph (README / Evidence Lab / Devpost / video)

> In a small synthetic engineering pilot (12 invented scenarios; no real people or homes), we sent the same evidence ledger to Claude Opus 5.5 under three conditions: free prose, prose with ledger citations, and typed claims checked by TRACE's deterministic verifier. Our first run exposed an API compatibility problem: the typed-claim schema was too complex to compile, and all 12 typed requests failed. After a logged, single corrective run with a simpler transport format and unchanged verification code, all 36 requests succeeded. All 80 typed claims matched the evidence ledger, and none needed rejection. By our own automated reference check, the verified typed output covered as many key facts as the deterministic template (35 of 36), but the two missed different facts. Because the verifier never had to reject anything, this pilot does not show that verification catches model errors, and it is not a clinical or formal evaluation. Total API cost was under $1.

Short form for the video: *"In a 12-scenario synthetic pilot, Claude's typed claims all passed our evidence checks — but the pilot was too small and too clean to show the checker catching mistakes. The deterministic template stays the default."*

## 6. Recommendation: E0 should remain the product default
**Yes, keep E0 as the default.** In this pilot:
- E3 matched E0 on automated key-fact coverage (35/36 each) and had no unsupported claims. It did not improve on E0, and it chose different facts, sometimes leaving out a key one.
- E0 is deterministic and reproducible, needs no network or third-party data sharing, and costs nothing per explanation.
- E3's added value (a model choosing which evidence to show first, plus verification) has no supporting evidence here. The verifier was never challenged, and no human assessed usefulness.

E3 could at most be offered as an optional, clearly labelled reviewer aid behind the verifier, and only after independent human review on the locked formal set. That is a new owner decision and is not authorized now.

## 7. Closure
- Experimental execution is closed: `locks/execution_closed.json` makes `tsyn/provider.py` refuse every submission (verified).
- Not run: the 60-scenario formal evaluation, the original real-record TRACE experiment, any further API experiment, and S2.
- Not accessed: original holdout data.
- Not modified: frozen TRACE components, the longitudinal study, the website.
- Not done: push or deploy.
