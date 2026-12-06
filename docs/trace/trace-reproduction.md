# Run TRACE

**Network commands below are historical, not current authorization.** The owner has made $200 available, but the frozen runner uses the old cap and state gate. Do not run it for preflight. See `docs/trace-research-clearance.md` for the required Research decision and delivery-control change. No S2 rerun is needed or allowed.

**Locked evaluation already completed:** see `docs/trace-local-evaluation.md` for the exact guarded commands used from `a600b39`. Do **not** execute the historical Gate 1 dev/freeze/test sequence below or remove the start marker. Inspect `data/trace/real_freeze.json`, `real_test.json` and `local_test_summary.json` instead. No transfer or paid run is authorized.

Work in the isolated `trace-devin` worktree. The examples below start at its root. Local setup used macOS and Python 3.14.0 with the existing locked NumPy/scikit-learn environment. For a clean authorized checkout create a virtual environment and install `requirements-lock.txt`; the provider SDK is needed only for the optional owner network workflow. No token, `.env`, salt, raw CASAS directory or previous model response is needed for the synthetic review and tests. Do **not** use `python -O` (inherited split/reconstruction checks include assertions).

## Reproduce the deterministic example (no participant access or network)

```bash
.venv/bin/python scripts/trace_review.py --input tests/trace_fixtures/medication.json --view ledger
.venv/bin/python scripts/trace_review.py --input tests/trace_fixtures/medication.json --view text
.venv/bin/python scripts/trace_review.py --input tests/trace_fixtures/medication.json \
  --claims tests/trace_fixtures/proposals.json --view audit
.venv/bin/python scripts/trace_review.py --schema
.venv/bin/python scripts/trace_contract.py --input tests/trace_fixtures/medication.json
.venv/bin/python -m unittest discover -s tests -p 'test_trace_*.py' -v
```

`--export-audit <new-local-filename>` writes the decisions once; `--view review` returns the full private JSON envelope. Malformed source input exits nonzero without inference; malformed proposal JSON yields `parse_failure` with exit code 2. Syntactically valid but unsupported claims remain in the private rejection audit, not the rendered explanation. All-empty proposals are not evidence of safety.

**Worked example.** The fixture contains just two invented M001 records at seconds 2 and 8 of a 30-second task-2 window. The longest event-free gap is 22 s, from 8 to 30. The frozen documentation associates step 1 with cupboard sensors; none recorded an event in this invented window. No training rows were supplied, so `n=0`, not "0% silent" or "silence is common." In the supplied proposals, 30 s is supported, 90 s is not, and the correct duration citing the RANK id is still unsupported. The behaviour claim is rejected, a separately checked cannot-confirm item survives with insufficiency caveats, and the safety claim is rejected outright. This is not an LLM response or a development case.

**Benchmark artifacts.** `scripts/trace_suite/synthetic.py` defines the artificial records/oracles; `data/trace/synthetic_{dev,freeze,test_started,test}.json` is the pre-freeze run, hash manifest, lock and one locked score. Do not delete markers or rerun a locked test. You can check frozen SHA-256 without invoking inference:

```bash
PYTHONPATH=scripts .venv/bin/python -c 'import json; from trace_suite import score; assert json.loads((score.BASE/"synthetic_freeze.json").read_text())["hashes"] == score.hashes("synthetic"); print("freeze matches")'
```

For reproducibility, the sequence executed on this branch was `score.py synthetic dev`, commit, `score.py synthetic freeze`, commit, `score.py synthetic test`, commit. It is intentionally not an overwriteable benchmark. Subsequent verifier changes require a versioned implementation, separate held-back suite and new prespecification.

## Gate 1: only after owner approval of local development processing

Requires the original authorized local development CE raw source directory and existing version-matched phase-2/2c development intermediates, split/linkage metadata, and frozen manifest. Use only trusted repository artifacts (some upstream arrays/meta use pickle). No fetching/loading the original holdout, no `.env` reads, no all-cohort diagnosis table. References use other eligible development training-fold activities; authorizing this stage entails local processing beyond the 24 suite activities. The stored score is the authority; any reconstructed fold model is a read-only check. The raw-data symlinks in the local worktree are not committed.

```bash
export TRACE_LOCAL_DEV=1
.venv/bin/python scripts/trace_review.py --pilot-index 0 --view text
.venv/bin/python scripts/trace_suite/score.py real dev
.venv/bin/python scripts/trace_suite/score.py real freeze
```

Run in order; stop on any error. Review and locally commit `data/trace/real_dev.json` and `data/trace/real_freeze.json` **before** the single `.venv/bin/python scripts/trace_suite/score.py real test` run. Do not open the test case file, regenerate cases/manifests, or bypass the lock. Check that manifest and suite inputs equal their handover blobs. Both dev and test compare expected verdict, caveat and conversion. A failure, crash after start marker, or hash mismatch is a stop/report event, not permission to rerun. Case IDs point to local reproducible counterexamples; do not publish underlying records. If dev fails on the current engineering version, diagnose on dev only and version separately; do not tune the already scored synthetic verifier in place.

## Gate 3: local planning, then separately authorized transfer/spend

Run `scripts/trace_study.py offline` **locally only after data approval** for a character-based estimate from actual inputs. The `preflight` command transfers participant-derived payloads even though it does not generate scored responses. Check `docs/trace-payload-inventory.md`. Run the network steps only as the owner, with the owner process already configured for `UNSPOKEN_ANTHROPIC_KEY`; never put credentials on a command line, in this repository, or in a message. A passing real locked test is required for the primary study. The hashed real freeze binds inputs, verifier and study code. The prototype disables automatic SDK retries.

```bash
.venv/bin/python scripts/trace_study.py offline
# Only after separate approval of all primary payloads for token counting:
.venv/bin/python scripts/trace_study.py preflight --allow-transfer
# STOP for owner review of the printed plan, prices and enforceable billing cap.
.venv/bin/python scripts/trace_study.py submit --stage pilot --allow-transfer --authorize-spend
# When the batch has ended (this never submits a second batch):
.venv/bin/python scripts/trace_study.py collect --stage pilot --allow-transfer
.venv/bin/python scripts/trace_study.py assemble --stage pilot
.venv/bin/python scripts/trace_study.py freeze-pilot --stage pilot
# Only with evaluation approval, same frozen request hashes and sufficient remaining funds:
.venv/bin/python scripts/trace_study.py submit --stage evaluation --allow-transfer --authorize-spend
.venv/bin/python scripts/trace_study.py collect --stage evaluation --allow-transfer
.venv/bin/python scripts/trace_study.py assemble --stage evaluation
```

`data/trace/private/` is git-ignored except its ignore rule. Do not share it. The output includes exclusive submission markers, batch IDs, raw local response/audit files and aggregate metrics. A possibly submitted request with no saved batch ID requires owner/provider reconciliation; do not remove the marker. Do not count a failed, missing, refused or token-truncated response as a valid explanation. A missing result/billing discrepancy requires owner reconciliation before further spend. Stop above the budget or above the E3 parse-failure threshold. This version freezes the prompt/schema more conservatively **before** the pilot; the pilot milestone verifies that freeze instead of editing it. A revised prompt is a separate study, not a retry.

## Gate 4: human assessment

Only after owner authorization for rater access and the actual evaluation. Keep all files local to the approved environment. `docs/trace-human-audit.md` is the recording/return guide.

```bash
.venv/bin/python scripts/trace_audit.py part1 R1 R2
# Once both *_references.json files have been returned:
.venv/bin/python scripts/trace_audit.py blind R1 R2
# After independent ratings and then separate preference returns:
.venv/bin/python scripts/trace_audit.py analyse R1 R2
```

For the 25% second-rater overlap use separate `part1 R1` and `part1 R2 --overlap-only` instead of the first line. Without raters, do not run `analyse` or write placeholder human results. No LLM judge. Do not execute D/D+; the primary runner has no D/D+ execution mode.

## Gate 5

Local branch only. Review scientific claims and redistribution rights before any website export, merge, push or publication. E2.5 and private diagnostics must never become a user-facing explanation.
