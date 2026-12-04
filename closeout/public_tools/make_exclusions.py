"""List every file in the private archive (main working tree + TRACE checkout) that is NOT in the candidate, with a
category and reason. Usage: make_exclusions.py <candidate_root> <out_tsv>"""
import json
import re
import sys
from pathlib import Path

MAIN = Path(__file__).resolve().parents[2]
TRACE = MAIN.parent / "Unspoken-trace"
cand, out = Path(sys.argv[1]), Path(sys.argv[2])
used = {m["source"].split("@")[0].split(" (")[0] for m in json.loads((cand / "RELEASE_MANIFEST.json").read_text())["files"]}
RULES = [  # (regex, category, reason)
    (r"(^|/|:)\.env|\.devin/|\.claude/|\.id_salt", "credentials/local config", "API credentials, environment files, identifier salt, local tool config"),
    (r"^main:web/", "website (pending)", "active development by another agent; final snapshot and build verification pending"),
    (r"^main:release-prep/", "private governance/handoff", "complete release-prep directory withheld (aggregate post-hoc outputs published separately under results/prioritize)"),
    (r"^main:data/raw/|^main:data/extracted/|casas_longitudinal/cache/", "raw data", "raw CASAS archives; obtain from Zenodo"),
    (r"data/splits/|holdout_fold_assignment|dataset_manifest\.json|quarantine", "split/linkage", "original-ID split assignments, fold assignments and cross-dataset linkage"),
    (r"llm_results\.jsonl|llm_ext_results\.jsonl|llm_batch\.json|llm_ext_batch\.json", "historical LLM records", "raw LLM responses and provider batch/request identifiers (custom_id embeds source keys)"),
    (r"per_instance_|retro_scores\.npz|oof_|ticks_dev|\.pkl$|events_dev|sessions_dev|oracle_dev|studyb_dev|_thresholds|thresholds\.json|cv_log|studyA_activities|studyB_activities|interface/results\.json|eligibility_counts|protocol_v1_dev_stats|open_questions_results|dev_error_examples|audit/|partB_|phase2d/partA_oof|sensor_lists", "participant-level derived", "linkable per-activity predictions, labels, scores, caches, models, thresholds or examples"),
    (r"execution_log|holdout_run_stdout|formal_attempts|\.npz$|\.csv(\.gz)?$", "participant-level derived / local logs", "per-activity arrays, local execution logs"),
    (r"data/trace/suite/|data/trace/manifests/|data/trace/private/|real_dev|real_freeze|real_test|local_.*summary|local_privacy", "TRACE participant-linked", "original participant-linked TRACE suites, samples, real-record runs and local receipts (aggregate S2 published as a derivative)"),
    (r"scripts/trace_local|trace_local_phase2|trace_study|trace_audit|trace_review|trace_contract|author_cases|test_trace_access|test_trace_study", "TRACE real-record tooling", "real-record execution, audit and provider tooling; private"),
    (r"main:scripts/trace_engine/|main:scripts/trace_suite/", "superseded copy", "older handover TRACE engine; the frozen TRACE-branch engine is published instead"),
    (r"answers/evaluation|manifests/evaluation|outbound_evaluation|packets/|tsyn/world\.py|tsyn/oracle\.py", "unexecuted formal synthetic evaluation", "locked 60-scenario materials, answer keys, rater keys and the generator/oracle that regenerate them"),
    (r"authorization_pilot\.json|authorization_pilot_corrective|research-clearance|integration-handoff|reviews/|LABEL_REVIEW|STAGE1|review_only|longitudinal-website|chatgpt_label_review|privacy/|PRIVACY-AUDIT", "private governance/review", "authorization records, internal reviews, privacy-review packages, superseded handoffs"),
    (r"casas_longitudinal/formal/|casas_longitudinal/inventory/|timezone_sources|prepare_review|package_handoff|publish_saved|verify_public_handoff|mapping\.proposed|casas_longitudinal/README", "longitudinal household-level / internal", "household and household-class records, unrounded demo, inventory, internal handoff tooling (aggregate and v3 public files published)"),
    (r"docs/unspoken_|docs/trace-handover\.md$|docs/trace-suite-authoring\.md$|docs/protocol-amendment-6-trace\.md$", "drafts / superseded copies", "private drafts; main-repo TRACE docs superseded by the TRACE-branch copies"),
    (r"cv_revised_log|studyb_cohort", "participant-level derived / local logs", "local CV log with absolute paths; per-person cohort table"),
    (r"dryrun/results_|partD_results|synthetic_test_started", "aggregate, not required", "development dry-run / Phase 2d Part D aggregates and start markers; not needed for public verification, kept in archive (conservative default)"),
    (r"^trace:(data/(final|interface|phase)|docs/(?!trace-|protocol-amendment-6)|scripts/(?!trace_)|tests/(?!test_trace_|trace_fixtures)|README|LICENSE|requirements)", "TRACE-branch duplicate", "copy of a main-repository file at the TRACE branch point; the main copy is the release source"),
    (r"RESEARCH_CLOSEOUT|FINAL_RELEASE_REPORT|^main:closeout/|README\.md$|requirements|\.gitignore|\.python-version|LICENSE|\.keep$|pilot_errors|pilot_submitted|pilot_batch", "private closeout / replaced", "private closeout records, or replaced by public README/derivatives"),
]
rows = []


def files(repo, prefix):
    for p in sorted(repo.rglob("*")):
        rel = p.relative_to(repo).as_posix()
        if p.is_file() and not re.search(r"(^|/)(\.git|\.venv|__pycache__)(/|$)|\.DS_Store$|\.pyc$", rel):
            yield f"{prefix}:{rel}"


for key in list(files(MAIN, "main")) + list(files(TRACE, "trace")):
    if key in used:
        continue
    for rx, cat, why in RULES:
        if re.search(rx, key):
            rows.append((key, cat, why))
            break
    else:
        rows.append((key, "UNCLASSIFIED", "not on the allowlist (default exclude)"))
out.write_text("source\tcategory\treason\n" + "".join("\t".join(r) + "\n" for r in rows))
cats = {}
for _, c, _ in rows:
    cats[c] = cats.get(c, 0) + 1
print(json.dumps(cats, indent=1))

if len(sys.argv) > 3:
    md = Path(sys.argv[3])
    by = {}
    for k, c, w in rows:
        by.setdefault((c, w), []).append(k)
    lines = ["# Release exclusions", "",
             "Every file in the private research archive (the main working tree and the TRACE branch checkout) that is **not** in this release, grouped by reason. "
             "The default is exclusion: a file appears in this release only if it is on the builder's explicit allowlist (`RELEASE_MANIFEST.json`). "
             "Removing identifiers alone was not treated as making participant-level records safe.", "",
             "| Category | Files | Reason | Examples |", "|---|---:|---|---|"]
    for (c, w), ks in sorted(by.items(), key=lambda x: -len(x[1])):
        ex = ", ".join(f"`{k.split(':', 1)[1]}`" for k in ks[:3] if not k.split(':', 1)[1].startswith("data/raw/"))
        lines.append(f"| {c} | {len(ks)} | {w} | {ex or '`data/raw/…`'} |")
    lines += ["", "Source-level transformations of included files are listed per file in `RELEASE_MANIFEST.json` (`status: public_derivative`)."]
    md.write_text("\n".join(lines) + "\n")
