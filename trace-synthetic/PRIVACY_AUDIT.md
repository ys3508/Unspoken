# TRACE-Synthetic outbound-content privacy audit (local; zero provider requests)

Generated from `run.py audit` on 2026-12-03. All 216 proposed envelopes are saved in full for review: `receipts/outbound_pilot.jsonl` (36) and `receipts/outbound_evaluation.jsonl` (180). Nothing was transmitted, token-counted or sent to a model.

## Envelope (strict allowlist)

```
{custom_id: "tsyn-(pilo|eval)-(E1|E2|E3)-NNN",
 params: {model: "claude-opus-5-5", max_tokens: 1200,
          system: <one of three fixed instruction texts, exact match>,
          messages: [{role: "user", content: <scenario message>}],
          output_config: {effort: "low"} | E3: {effort: "low", format: <frozen TRACE E3 JSON schema, exact match>}}}
```

No other key is permitted (for example `metadata`, `tools`, `temperature`, headers or provider options); a test confirms that an added key is rejected. `NNN` is the scenario position in its manifest, not an identifier from any source.

| Field | Origin | Synthetic or generic? |
|---|---|---|
| `custom_id` | stage code, arm, ordinal | generic |
| `model`, `max_tokens`, `effort` | `config.json` | generic |
| `system` | three fixed instructions adapted from TRACE v1.1 | generic text; names prohibited topics on purpose; SHA-256 E1 `7ca27e7a…50f9`, E2 `e249824c…38ed`, E3 `8145012d…d7f0` |
| E3 `format` | frozen `schema.api_output_schema()` | generic; SHA-256 `a3b928c4…daf7` |
| user: task title, steps, sensor map | `tsyn/world.py` invented tasks 31–34 / 41–50 | synthetic |
| user: event list (relative seconds, sensor, state) | generated per scenario | synthetic; states are generic device words |
| user: ledger lines (IDs, types, values) | frozen ledger over the invented scenario | synthetic; scope tokens hash invented IDs; reference statistics computed only from invented reference rows |

## Content screens and results

Every non-instruction string was screened for: CA/P-style identifiers, diagnosis and clinical terms; CASAS, Zenodo, WSU, holdout, participant/subject; ISO dates and clock times; paths and file extensions; CASAS-style sensor families (M, D, I, A, L, T, E, F, P, R, SS, LS, LL, MA, AD + 3 digits). Each user message was also checked for: sensor tokens outside its invented layout or outside the QX/ZV/JW/KQ/VH pattern; overlap with sensor IDs of the real task documentation; any six-word overlap with the 70 real task-documentation lines (read statically from source code, no records opened); internal scenario, target or reference identifiers.

| Stage | Requests | Problems | Request-set SHA-256 (canonical JSON) |
|---|---:|---:|---|
| Pilot | 36 | 0 | `08a874f733dd3fc80502b29a53be6be7371c948ec583de7472380c1083dbe1ac` |
| Evaluation | 180 | 0 | `c6ce656f81c3f35e59d18a35e9f6f4a8cfbe0b16ebd2e02df56879108077ca06` |

Per-request digests are in `receipts/privacy_audit.json`. Saved-file SHA-256: pilot envelopes `bf605353…15ea`, evaluation envelopes `935e737e…14df`. One early draft overlapped the real map's generic closing sentence; the sentence was rewritten before any lock. A bare four-digit year pattern was dropped because it matched invented numbers; dates and clock times are still screened.

**Provenance by construction.** Requests are built only from the manifests; the generator has no input file; the adapter has no file or model loader; tests confirm that no real-data module (`unspoken_data`, `run_llm_baseline`, `phase2c_analyse`, `trace_study`, `trace_suite`, `final_pipeline`) or provider SDK is imported. Original TRACE request manifests and digests are not used.

**Limits.** Pattern screens cannot prove a negative. The prompts and the renderer derive from TRACE, whose design was informed by real data; no real values, identifiers or reference statistics are carried over. The real-documentation check covers text constants, not every possible paraphrase. These requests are synthetic, so linkage to people is not the risk; the remaining questions for approval are provider terms, account settings (retention, training use) and spend, which were not verified here.

## Historical disclosure (unchanged, separate)

The completed $7.55 historical LLM experiment included source-derived participant and task identifiers in provider-visible `custom_id` values (1,977 of 1,977 saved envelopes). See `../release-prep/final-research/privacy/PRIVACY-AUDIT.md` and `docs/errata.md` E4. TRACE-Synthetic neither repeats nor remedies that exposure.
