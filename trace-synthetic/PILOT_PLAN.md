# TRACE-Synthetic pilot-only plan (awaiting final execution authorization)

**Every pilot result is preliminary engineering evidence on 12 invented scenarios. It is not a formal evaluation, not independent semantic assessment, not clinical validation, and not evidence about real people or homes.** The 60 formal evaluation scenarios and answer keys stay locked; `locks/scope.json` makes evaluation submission and collection refuse.

## Execution (only after the owner completes `locks/authorization_pilot.json` from the template)

1. `../.venv/bin/python run.py submit --stage pilot` (anthropic SDK 2.16.0; key from `TSYN_ANTHROPIC_KEY`; gate `TSYN_PROVIDER_AUTHORIZED`). One Message Batch with exactly the 36 audited requests (request-set SHA-256 `08a874f7…e1ac`). Exclusive marker; `max_retries=0`; no resubmission, fallback, token counting, tools or fast mode.
2. `../.venv/bin/python run.py collect --stage pilot` after the batch ends; never resubmit a pending batch.
3. `run.py assemble --stage pilot`, then `run.py autocheck --stage pilot`. Optional `run.py packet --stage pilot` for reviewer training only.
4. Reconcile actual billed usage (from returned `usage` and the Console) against the $2 cap; record any discrepancy.

## Report, kept in separate sections

| Section | Content | Not claimed |
|---|---|---|
| Feasibility | batch status, processing time, succeeded / 36, usage tokens and computed cost vs bound | performance at scale |
| Response failures | errored, expired, canceled, `max_tokens` stops, E3 parse failures (by reason); counted as invalid, not repaired or retried | — |
| Refusals | E1/E2 prose declining the task; E3 empty claim lists; counted, not excluded | — |
| Deterministic verification behaviour | E3 accepted / rejected (by reason) / converted / caveat-attached / truncated claims; E2.5 vs E3 differences on the identical E3 response | that rejected claims were semantically false, or accepted ones semantically true |
| Limited reference-answer comparison | automated same-author oracle labels for E0, E2.5, E3 typed claims (key-fact matches, unsupported categories); E1/E2 prose listed without automated labels | independent semantic correctness; any E2 − E1 conclusion; any intervals or success criteria (12 scenarios, descriptive counts only) |

Pilot findings may motivate only logged amendments to prompts or runner code (AMENDMENTS.md). They cannot change evaluation scenarios, answer keys, outcomes or criteria, and they do not authorize the formal evaluation.
