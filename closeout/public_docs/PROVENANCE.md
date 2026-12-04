# Provenance

All dates are 2026, US Eastern unless marked UTC. Commit hashes refer to the **private research archive**, whose Git history is not published with this release (see "Original vs public" below).

## Protocol versions and freezes

| Item | Version / tag | Commit | Date | Holdout status at the time |
|---|---|---|---|---|
| Preregistered protocol | `protocol-v1` | a331a43 | 2 Dec 22:21 | before any holdout access |
| Amendments 1–4 | `docs/protocol-amendment-{1..4}.md` | see `docs/protocol-changes.md` | 2–3 Dec | before holdout. Amendment 4 (A4.a) discloses one earlier aggregate holdout-session parse |
| Final models, thresholds and manifests frozen | `evaluation-v1-candidate` | 30c596d | 3 Dec 10:21 | before holdout |
| One-time holdout evaluation | `evaluation-v1` | 5771592 | 3 Dec 10:31 (run once; never with `--acknowledge-repeat`) | evaluated |
| Holdout LLM comparison (302) | at `evaluation-v1` | 91e5ded | 3 Dec | after holdout, prespecified |
| Amendment 5: LLM extension to 460 | `evaluation-v1-llm-ext` | 6bdda27 | 3 Dec 11:51 | after holdout, logged before any extension call |
| Amendment 6: TRACE v1.1 (explanations) | `docs/trace/protocol-amendment-6-trace.md` | b0863f8 | 3 Dec 13:18 | post-holdout, development data only |
| TRACE synthetic freeze, then the locked synthetic run | TRACE branch | 3e82f5a, 85d706f | 3 Dec 13:48–13:49 | synthetic |
| TRACE S2 freeze, then the single locked run | TRACE branch | e218146, 3f1277a | 3 Dec 14:16–14:17 | participant-derived development evidence |
| Post-hoc Prioritize intervals | `results/prioritize/posthoc/` | private package; SHA-256 in `results.json` | 3 Dec | post hoc, on saved scores only |
| Longitudinal protocol freeze | `longitudinal-protocol-v1` | 3eeca27 | 3 Dec 18:35 | separate study; one formal run, 23:35–23:36 UTC 3 Dec |
| TRACE-Synthetic design freeze | `trace-synthetic/locks/design_freeze.json` | untracked in archive | 3 Dec 21:20 | synthetic |
| First synthetic pilot | batch 1 (ID redacted) | — | 4 Dec 02:42–02:45 UTC | 36 requests |
| Corrective synthetic pilot (amended E3 transport) | batch 2 (ID redacted) | — | 4 Dec 04:46–04:48 UTC | 36 requests; then execution closed |

**Seeds:**

| Seed | Used for |
|---|---|
| 20261202 | CV folds, participant bootstrap (2,000), LLM subset, event deletion, post-hoc bootstrap |
| 20261203 | Longitudinal home bootstrap (10,000) |
| 20261205 | Synthetic bootstrap (unused) |
| 20261206 | Synthetic scenarios |
| 20261207 | Rater packet |

**Environment:** CPython 3.14.0, pinned in `requirements-lock.txt`. The post-hoc intervals were computed with NumPy 2.5.2 and reproduce identically with 2.5.5 (errata E5).

## Original vs public

| Aspect | Private research archive | This public release |
|---|---|---|
| Git history and tags | full, with the original tags above | not included (no `.git`); hashes cited for provenance only |
| Frozen reports and protocols | unchanged originals | identical copies, or **public derivatives** carrying a banner and listed in `RELEASE_MANIFEST.json` (`status: public_derivative`, original SHA-256, redaction counts) |
| Redactions in derivatives | — | CASAS and CE participant IDs → `CA###` / `P###`; a list of holdout IDs withheld; five ID + diagnosis example rows renamed "Example 1–5"; provider batch and request IDs → `[redacted]`; local paths → `<repo>`. Wording and numbers are otherwise unchanged |
| Participant-level artefacts | per-activity outputs, scores, labels, caches, splits, linkage, fold assignments, models, thresholds, TRACE suites, raw LLM responses | withheld (`RELEASE_EXCLUSIONS.md`). Their SHA-256 values remain listed in `data/final/frozen_config.json` |
| TRACE S2 | `real_test.json` and the participant-linked suite | `results/trace/s2_aggregate.json`: aggregate keys only. **This is not the frozen suite** |
| Longitudinal | full `formal/` outputs, including per-home records and the unrounded demo | owner-approved rounded v3 `public/` files and `results_aggregate.json` (aggregate keys only) |
| TRACE-Synthetic | complete, including the locked 60-scenario evaluation materials and the scenario generator | pilot materials and both pilots' results. Withheld: evaluation manifests, answer keys and requests; `tsyn/world.py`; `tsyn/oracle.py`. The last two regenerate the evaluation answer keys |
| TRACE engine | main repository holds an older handover copy | the frozen, S2-tested engine from the TRACE branch (03aeb9a). Its 9 pinned files match `trace-synthetic/locks/core.json` |

Built from main `3eeca27` and TRACE `03aeb9a`, by an allowlist builder that copies committed blobs and never copies a directory wholesale.
