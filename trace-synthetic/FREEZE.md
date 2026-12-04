# Freeze and versioning plan

| Version | When | What is hashed | Command |
|---|---|---|---|
| v1.0-design | now, before any provider request | evaluation manifest and answer key, protocol, rubric, review procedure, this plan, generator, oracle, outcome and automated-check code, adapter, reused-core pins, locked configuration (model, counts, bootstrap, contrasts, seeds) | `run.py freeze-design` → `locks/design_freeze.json` |
| pilot amendments | after authorized pilot outputs, before v1.1 | only prompts, runner, packet or provider code and non-locked configuration; each change dated in `AMENDMENTS.md` with the pilot evidence | — |
| v1.1-final | after the pilot, before the evaluation | everything above plus prompts, request builder, arms, packet, provider, runner, full configuration, amendments, pilot files and the evaluation request digest; re-verifies v1.0-design | `run.py freeze-final` → `locks/final_freeze.json` |
| formal run | once, after explicit owner authorization | exclusive marker `results/evaluation_submitted.json`; no resubmission | `run.py submit --stage evaluation` |

Locks are exclusive-create; a lock cannot be overwritten, and the provider module refuses if any hashed file differs. Evaluation scenarios, answer keys, primary outcomes and criteria are never amended; a later change is a new, separately reported experiment. Optional: commit `trace-synthetic/` and tag `tsyn-v1.0-design` locally (not done in this preparation; no push).

**Pilot isolation.** Pilot tasks, steps, sensors and layouts are disjoint from the evaluation set. Pilot commands read only pilot manifests; no evaluation response can exist before v1.1. The author designed both sets, so pilot-driven changes are limited to defects demonstrated by pilot outputs.
