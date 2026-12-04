# TRACE-Synthetic (pilots complete; experimental execution closed)

**Status (2026-12-03): two pilot batches run on 12 invented scenarios (first: E3 rejected by the provider, `PILOT_RESULTS.md`; one corrective run with an amended E3 transport, `CORRECTIVE_PILOT_REPORT.md` / `CORRECTIVE_PILOT_REPORT_ZH.md`). Execution closed (`locks/execution_closed.json`). Formal evaluation never run and locked.**

Isolated synthetic engineering evaluation of evidence-bound verification. Start with `PROTOCOL.md`.

| Deliverable | Files |
|---|---|
| Protocol | `PROTOCOL.md`, `config.json` |
| Scenarios / separate reference answers | `manifests/{pilot,evaluation}.json`, `answers/{pilot,evaluation}.json`, generator `tsyn/world.py`, oracle `tsyn/oracle.py` |
| Rubric and human review | `RUBRIC.md`, `HUMAN_REVIEW.md`, `tsyn/packet.py` |
| Local execution code and tests | `run.py`, `tsyn/`, `core/` (9 pinned TRACE files + synthetic adapter), `tests/test_tsyn.py`, `receipts/test_results.txt` |
| Freeze and versioning | `FREEZE.md`, `locks/`, `AMENDMENTS.md` |
| Privacy audit | `PRIVACY_AUDIT.md`, `receipts/privacy_audit.json`, `receipts/outbound_*.jsonl` |
| Cost estimate | `COST.md`, `receipts/cost_estimate.json` |

Local commands (no network): `python3 run.py audit` (refuses to overwrite receipts), `python3 -m unittest tests/test_tsyn.py -v`. Provider commands refuse unless the owner gates in `tsyn/provider.py` are satisfied.
