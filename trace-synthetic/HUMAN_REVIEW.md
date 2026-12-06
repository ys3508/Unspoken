# Human review procedure (prepared; no reviewer has rated anything)

**Packets.** `run.py packet --stage evaluation --raters R1 R2` writes one JSON packet per rater with: anonymised scenario sheets (S01–S60) containing the evidence and the reference answers; 300 explanations (60 scenarios × 5 arms) under random item codes in a different random order per rater (seed 20261207); blank item and claim forms (CSV); and the shared notice. Text is normalised identically for every arm (footer removed, all abstention wording replaced by one marker, citations kept). The packet generator refuses to write a packet containing arm or system labels. The item-to-arm key is written separately (`packets/evaluation_KEY_DO_NOT_SHARE.json`) and is held by the coordinator.

**Blinding limits.** Template outputs (E0, E2.5, E3) look different from prose (E1, E2); E2 shows citations. Raters record an arm-style guess for each item so guessability can be reported.

**Raters.** At least two independent raters, recorded by role, not by name; ideally both rate all 300 items. Minimum fallback: one rater on all items plus a second on a random 25% (75 items, seeded) for agreement. No LLM may act as rater or adjudicator. Raters do not see model metadata, verifier outputs or each other's forms.

**Workload estimate.** About 2–4 minutes per item; 10–20 hours per complete rater. **This may be infeasible within the competition schedule.** If no independent ratings are completed, primary outcomes are reported as not evaluated (PROTOCOL.md section 7); verifier acceptance is never presented as semantic correctness.

**Pilot.** A 60-item pilot packet (12 × 5) may be used to train raters and check the form; pilot ratings do not change the evaluation rubric or outcomes.

**Returns.** Coordinator merges forms into `ratings.json` (key `scenario|arm` → record with `status`, `claims`, `key_facts`, `key_covered`, `qualifications_required`, `qualifications_present`) and runs `run.py analyse --stage evaluation --ratings ratings.json`.
