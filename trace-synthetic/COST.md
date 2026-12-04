# Local cost estimate and proposed cap (no token counting)

Inputs: character counts of the 216 locally built envelopes (system + user message + E3 schema). Assumptions to re-verify before approval: batch prices USD 2 / 10 per million input / output tokens, standard USD 4 / 20 (repository planning values recorded 2026-12-02); 0.30 tokens per character (central) or 0.50 (conservative, ledger and digit heavy); worst case = every request reaches `max_tokens` 1200.

| Stage | Requests | Input tokens central / conservative | Expected (batch, central) | Worst (batch, conservative) | Worst (standard, conservative) |
|---|---:|---:|---:|---:|---:|
| Pilot | 36 | 80,767 / 134,592 | $0.34 | $0.70 | $1.40 |
| Evaluation | 180 | 406,684 / 677,724 | $1.71 | $3.52 | $7.03 |

Planned maximum: pilot + one amended pilot rerun + evaluation = **252 requests**, worst case **$9.84** at standard prices with conservative tokens. **Proposed hard cap: $13** (×1.25 contingency), set as a provider-side spending limit, with stage caps $2 (each pilot run) and $9 (evaluation). No content retries. Machine record: `receipts/cost_estimate.json`. Actual TRACE-Synthetic spend to date: **$0**.

## Pilot-only preflight (2026-12-03, supersedes the planning figures above for the pilot)

Owner-verified official pricing (ChatGPT, 2026-12-03): `claude-opus-5-5`, standard $4 / $20, Batch $2 / $10 per million input / output tokens. Conservative bound for the 36 pilot requests, without provider counting: input ≤ UTF-8 bytes of system + user message + E3 schema + 2,000 tokens per request for provider scaffolding = **334,368 tokens**; output ≤ `max_tokens` = **43,200 tokens** (reasoning tokens are billed as output and limited by `max_tokens`); ×1.1 for a possible regional-inference (data residency) modifier.

| Pricing | Upper bound | vs $2 cap |
|---|---:|---|
| **Batch (the only path the runner uses)** | **$1.21** | fits |
| Standard, if the batch discount were not applied | $2.42 | would exceed; no standard or fallback request exists in the runner |

Excluded by construction: fast mode (not requested), priority tier, prompt caching, tools, retries, fallback and resubmission. Earlier ratio-based estimate: $0.70. Machine record: `receipts/pilot_preflight.json`.
