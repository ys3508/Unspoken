# Provisional explanation integration contract (version `0.1-provisional`)

This is an **interface proposal from the website**, not a description of TRACE as implemented. When the TRACE team (Devin) publishes its integration contract, only the adapter in `public/assets/explain.js` (`validateExplanationFile`, `resolveState`) and this document should need to change. Care Review's layout stays the same.

## Where it plugs in

- Care Review shows an **Evidence** panel for each journal entry. The panel is rendered by `renderExplanation()` in `public/assets/explain.js`.
- Which content the panel shows is decided by `data/research-status.json` → `explanation.state`, **and** by the status of the matching research item:

| State | Shows | Required before it can appear |
|---|---|---|
| 1, existing evidence (current) | Facts read from the activity record (task, recorded duration, number of sensor events), plain comparisons with reference statistics, the actual ranking information, and what cannot be confirmed | Nothing. This is the default and the fallback |
| 2, deterministic engine (E0) | Approved E0 outputs | `items.explanation_e0.status = "approved_for_integration"`, and `data/explanations-e0.json` passes the contract check |
| 3, TRACE (E3) | Approved E3 outputs | `items.explanation_trace_e3.status = "approved_for_integration"`, and `data/explanations-e3.json` passes the contract check |

If any requirement fails, the panel falls back to state 1 and says why, in neutral words. The site never generates, verifies, edits or rewrites an explanation. It displays approved files exactly as supplied.

## File format

One JSON file per method. **Unknown fields are rejected at every level.**

```json
{
  "contract_version": "0.1-provisional",
  "method": "E3",
  "algorithm_version": "trace-1.1.0",
  "evaluation_status": "approved_for_integration",
  "explanations": [
    {
      "activity_ref": "r05",
      "verification_status": "verified",
      "ranking_rationale":      [{ "id": "k1", "text": "…", "evidence_ids": ["v1"] }],
      "verified_statements":    [{ "id": "s1", "kind": "observed_fact", "text": "…", "evidence_ids": ["v2"] }],
      "sensor_context":         [{ "id": "c1", "text": "…", "evidence_ids": ["v3"] }],
      "uncertainty_statements": [{ "id": "u1", "text": "…", "evidence_ids": [] }],
      "evidence": [
        { "id": "v1", "type": "ranking",  "provenance": "…" },
        { "id": "v2", "type": "event",    "provenance": "…", "event_index": 12, "t_s": 48.3 },
        { "id": "v3", "type": "reference","provenance": "…" }
      ]
    }
  ]
}
```

| Field | Meaning | Rule |
|---|---|---|
| `activity_ref` | Journal key (`r01`…) of the activity | Unique within the file |
| `method` | `E0` or `E3` | Must match the state that loads it |
| `algorithm_version` | Version of the method that produced the file | Non-empty; shown to the reader |
| `evaluation_status` | One of the research-status values | Shown to the reader |
| `verification_status` | `verified`, `unverified` or `not_applicable` | Required for each explanation |
| `ranking_rationale` | Why the existing model assigned the priority | Each line needs at least one evidence ID. Must not attribute the priority to sensor events: the ranking uses task and duration only |
| `verified_statements` | Factual statements; `kind` is `observed_fact` or `reference_statistic` | Each needs at least one evidence ID |
| `sensor_context` | Additional sensor evidence that may help a human reviewer | Shown under "Additional sensor context", with the note that it did not influence the priority |
| `uncertainty_statements` | What cannot be confirmed | Evidence IDs optional |
| `evidence` | Evidence items: `type` is `event`, `reference`, `documentation` or `ranking`; `provenance` says where it came from | `event` items need `event_index` (the index in the activity's timeline), which links to `index.html?activity=<ref>&ev=<index>` and highlights the event |

## Rendering rules (website side)

- Text is inserted as text, never as HTML.
- The method, version and status are shown under every explanation.
- **"What this cannot confirm"** from state 1 is always shown as well, in every state.
- An activity with no entry in an approved file shows *"No approved explanation exists for this activity."*
- E2.5 or any unverified internal arm must never be supplied to the site.

## Tests

`web/tests/explain.test.mjs` checks the contract with a **synthetic** fixture written for the test: unknown fields, dangling evidence, empty text, unknown kinds, wrong method, and state gating. The fixture is not an explanation of any real activity.
