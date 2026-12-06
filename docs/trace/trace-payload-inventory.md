# Payload inventory and spending gate

**Current owner decision:** $200 is available for the full primary comparison. The old $20 project ceiling and $12.45 remainder below are historical, not a reason to reduce the design. The unchanged local reserve estimate of $13.03 fits. No live counts or spend. [Research clearance request](trace-research-clearance.md) identifies both device codes and both request-set digests. The full candidate screen passed locally, but the operative allowlist has not been changed, and neither external preflight nor transfer has been cleared.

**Phase 2 update:** the real-manifest, offline-only estimate is now available in `data/trace/local_cost_summary.json`. Primary: 2,321,717 estimated input tokens, $7.94 expected, $12.56 at maximum output, **$13.03 with the input contingency** vs $12.45 remaining. This supersedes the illustration below for decision-making. No provider-side counts, transfer, scored inference, or spend occurred. See `docs/trace-local-evaluation.md`.

**Local readiness finding (after S2): transfer blocked independently of cost.** Under the same development-only access guard, the frozen `trace_study.requests` builder completed all 60 pilot requests; no user payload flagged the supplemental CA-ID, calendar-date, source-filename or target-annotation patterns. The evaluation builder stopped on its existing event-field allowlist before completing the 600 requests. An aggregate-only local check of the same predicate found 0/1,858 pilot events and 120/16,535 evaluation events with a disallowed state value (two distinct values, across 21/200 evaluation activities); no sensor identifier failed the format check. No state values, IDs, or payloads are reproduced here. An unexpected state is a reason for review, **not proof that it contains personal information**. The character-based cost estimator does not enforce this gate; its estimate still describes the unchanged full sample. No events or cases were dropped or modified.

**Do not start network preflight, even on the pilot:** the existing workflow counts the pilot remotely before building the evaluation stage, so it could partially transfer data before failing. The owner/data steward must adjudicate the unexpected states locally against authoritative source documentation and transfer terms. Any proposed handling that changes the frozen request construction requires a separately approved, documented version before use; this check made no such change. Require a complete offline pass of both stages before seeking separate approval for provider counting. A clean field-pattern screen alone would not establish anonymity, consent, or authorization.

No network provider call (including token counting), real preflight or paid pilot was run here. Only authorized local owner processes may do so. No dotenv discovery. Pricing reference: [Anthropic model and batch pricing](https://platform.claude.com/docs/en/about-claude/pricing); [token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting) gives an **estimate**, not a billing guarantee.

| View | Leaves the machine only if authorized | Excluded |
|---|---|---|
| E0, verifier, rendering, S2, human scoring | No API payload | No LLM dependence |
| E1 | Task title, band, duration, documentation/steps and map, relative times, sensor IDs and state readings | Names, participant IDs, dates, diagnosis, target outcome, prompt/error annotations |
| E2, E3 | Documented task, map and steps, compact scoped ledger values including rank, aggregate n and reference statistics. E3 also sends typed schema. | Personal IDs, raw reference arrays, target labels, other participants' individual records |
| E2.5 | None; same E3 response, no second call or factual verification | Internal audit only; never product text |
| D, D+ | Not enabled in the batch runner. D excludes RANK/RANK_MODEL, scores/bands/decisions and target outcomes. D+ adds three positive and three negative same-task training examples, excluding target fold/person even from the example reference pools. Refuse incomplete quotas. | No target annotations or final risk-ranker output. Separate authorization and review required |

Sequence/timing fingerprints and scoped IDs remain linkable to public recordings; they are **not anonymous**. Provider custom IDs use arm and sequence number only. A blocklist is not a privacy guarantee: the owner must review the schema, event allowlist, local samples, transfer terms, provider retention and use of batch processing before any preflight. Use a trusted local console; do not paste payloads, audit packets, failed proposals or provider errors containing data into submission/chat. CASAS (Diane Cook, Washington State University), [original CE data](https://doi.org/10.5281/zenodo.15716889), CC BY 4.0. Changed here: bounded relative windows, training aggregates, evidence summaries and scoped references. The synthetic fixtures use documented task/sensor semantics, not participant events.

## Primary budget

Anthropic Messages Batches, pinned `claude-opus-5-5`, low effort, no sampling parameter, 1,200 output tokens maximum per request. Recheck current provider terms and prices before approving. Batch prices assumed USD 2/M input, USD 10/M output. No prompt caching/tool charges requested. Pilot 20 x 3 = 60; evaluation 200 x 3 = 600; total 660. Preflight separately transfers all 660 requests for token counts plus one model availability check (no scored response).

| Stage | Expected output tokens (350/450/700 by arm) | Max output | Output charge expected / max | Input charge |
|---|---:|---:|---:|---|
| Pilot | 30,000 | 72,000 | $0.30 / $0.72 | add $2 per million input |
| Evaluation | 300,000 | 720,000 | $3.00 / $7.20 | same |
| Total | 330,000 | 792,000 | $3.30 / $7.92 | same |

**Illustration only**, not a real-data estimate: the small medication fixture gives character-based planning estimates of 1,193 / 1,833 / 5,684 input tokens (E1/E2/E3 at 0.5 tokens/character, including schema for E3). If every activity had that size, pilot input ~174,200, expected ~$0.65, max-output estimate with 10% input reserve ~$1.10; whole primary input ~1,916,200, expected ~$7.13, reserved ~$12.14. Real streams/ledgers can be much larger. **No conclusion that the study fits.**

Before paid calls, report the authorized local `offline` and provider `preflight` stage totals, requested model, reviewable payload inventory and signed owner go/no-go. Reserve `$7.92 + 2e-6 * ceil(1.10 * counted_input)` approximately for the primary worst-output case (implementation rounds the reserve per stage). Remaining USD 12.45 permits only about 2.06M counted primary input tokens with the reserve. Token estimates are not hard upper bounds: use a dedicated billing limit confirmed by the owner, or do not submit. Pilot expenditure actually measured for TRACE: $0. No paid retries, subsets or cheaper models silently substituted. If >20% E3 parse failures, stop with failures retained. Pending batches may take up to 24 hours; do not sacrifice gates to the deadline.

Secondary 199 x 2 = 398 additional calls if later feasible. With the current cap, primary + secondary **max output alone** would cost $12.696 before any input. Not a viable joint worst-case plan. Do not run it.
