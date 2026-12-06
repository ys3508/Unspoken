# Privacy disclosure and proposed remediation

**Status: disclosure complete. Of the proposed remediation, only step 1 has been carried out: on 5 December 2026 the repository was made private and replaced (§1.7).** No provider was contacted, no remote record was deleted, and nothing was force-pushed.

## 1. Facts

### 1.1 Historical provider-visible request identifiers

In the completed LLM comparison (USD 7.55), **1,977 provider-visible Message Batch `custom_id` values contained a source participant and task code**. They break down as 597 development, 906 holdout primary and 474 holdout extension. This was verified by counting every saved response envelope.

The prompt bodies had no dedicated participant-ID field, and no absolute timestamp or diagnosis field. The protocol (Amendment 2 §A2.c) excluded participant IDs from the prompt *fields*. It did not address the batch envelope (errata E4).

### 1.2 What is not claimed

There is no evidence of, and we do not claim:

- re-identification of a natural person;
- a legal or contractual violation;
- a data breach.

The codes are pseudonymous identifiers that also appear in the public CASAS release. Linkage risk is not zero: public event data and diagnosis files exist for the same codes.

### 1.3 Provider-side records

These have **not been deleted**, and no deletion was requested. The retention, training-use, workspace, Console-access and inference-region settings of the account used are recorded as **unverified** (all seven settings, as the owner directed). The provider reported `inference_geo: global` for the synthetic pilot requests.

### 1.4 Billing

Every cost in this release is **calculated** from returned token usage × batch list price:

| Item | Calculated cost |
|---|---:|
| Historical LLM experiments | $7.55 |
| First synthetic pilot | ≈ $0.29 |
| Corrective synthetic pilot | ≈ $0.43 |
| **Total** | **≈ $8.27** |

The Console-billed amount has **not been verified**.

### 1.5 Synthetic pilots

The synthetic pilots sent only invented scenarios, with ordinal `custom_id`s (no participant keys). A local privacy audit passed before each pilot. Batch and request IDs are redacted in this release.

### 1.6 Existing public GitHub exposure

The former public repository's `main` branch (commit 51b73da, 2 Dec) contained 11 Phase 0 files. It was made private on 5 December 2026 (§1.7). Among them:

- `data/splits/split_v0.csv`: dev/holdout assignment of every CASAS person ID; 772 rows, 232 of them holdout;
- `data/splits/linkage_cognitive_errors_to_assessment.csv`: the cross-dataset linkage table;
- `data/audit/dev_examples.txt`: one header pairs a CASAS ID with a diagnosis code;
- `data/audit/audit_results.json` and `docs/data-audit.md`: contain CE/CASAS IDs.

The owner's release decision now excludes split assignments, linkage tables and ID–diagnosis pairings, so these files conflict with that policy. This release candidate does not contain them.

### 1.7 Public exposure of the private working repository

Public exposure of the private working repository (5 December 2026). Between 21:43 EST on 2 December 2026 (02:43 UTC, 3 December) and about 20:18 EST on 5 December 2026 (01:18 UTC, 6 December), the project's private working repository was publicly readable at github.com/ys3508/Unspoken, on branches main and redesign-linea. It contained files that this release withholds, as listed in RELEASE_EXCLUSIONS.md, including participant-level derived files and split and linkage files. It contained no credentials and no raw CASAS archives. When it was made private, the repository showed 0 forks. Copies cloned or downloaded during that period cannot be recalled, and we do not know whether any exist. The repository was made private and renamed, and this public release was published in a new repository with no earlier history.

## 2. Proposed remediation (owner authorization required for each step)

| # | Area | Proposed action | Status |
|---|---|---|---|
| 1 | Public GitHub | Make the repository private, **or** replace `origin/main` with this candidate as a new history. The latter needs an explicit force-push decision and should state that earlier clones and forks may persist. Before either, run `public_verify/screen_release.py` on what will be pushed | done 5 December 2026: made private and renamed; this release was published in a new repository with no earlier history, without a force-push (§1.7) |
| 2 | Public GitHub | Add a short notice to the public repository stating which Phase 0 files were removed and why, without repeating their content | proposed |
| 3 | Provider records | In the provider Console, read the actual retention and training-use settings for the account used. Optionally request deletion of the historical batches (IDs held in the private archive). Record the response verbatim. Do not describe records as deleted until the provider confirms it | proposed |
| 4 | Billing | Reconcile Console-billed spend for 2–4 Dec against the estimates in §1.4 | proposed |
| 5 | Governance | Send `PRIVACY_DISCLOSURE.md`, errata E4 and the private privacy-audit packet to an independent reviewer (institutional data steward or ethics contact). The review covers the 1,977 identifiers, the GitHub exposure, and whether CASAS licence or terms need any notification | proposed |
| 6 | Future provider use | Synthetic data only. Use ordinal `custom_id`s, never source keys. Pass a local privacy audit of the exact request bytes before submission. Verify and record the account settings before the first request. Allow one submission per authorization record, with no automatic retry. Close execution afterwards. The TRACE-Synthetic runner already enforces most of these; extend the same envelope screen to any new runner | proposed (partly implemented in the synthetic runner) |

## 3. Completed in this release

- Participant-level and linkage files are excluded. Derivative documents are redacted. Provider batch and request IDs are redacted.
- The release was screened automatically (`public_verify/screen_release.py`), and the high-risk files were inspected by hand.
- Historical records and disclosures are preserved unchanged in the private archive.
