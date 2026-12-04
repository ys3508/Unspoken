"""Build the public-release candidate from an explicit allowlist. Never copies a directory wholesale, never copies
.git. Tracked research files are read from the committed blob (`git show HEAD:path`), untracked research outputs from
the working tree. Every output is recorded in RELEASE_MANIFEST.json with source, source SHA-256, output SHA-256 and
the transformations applied. Refuses to write into an existing directory. No network."""
import hashlib
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

MAIN = Path(__file__).resolve().parents[2]
TRACE = MAIN.parent / "Unspoken-trace"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else MAIN.parent / "Unspoken-public-candidate"
PUBDOCS = MAIN / "closeout/public_docs"


def git_blob(repo, path):
    return subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path}"], capture_output=True, check=True).stdout


def head(repo):
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---- redaction rules (text) -------------------------------------------------------------------------------------
RULES = {
    "provider_batch_id": (re.compile(r"msgbatch_[A-Za-z0-9]{8,}"), "msgbatch_[redacted]"),
    "provider_request_id": (re.compile(r"\breq_[A-Za-z0-9]{16,}"), "req_[redacted]"),
    "local_path": (re.compile(r"/Users/sissi/Desktop/Unspoken(?:-trace)?"), "<repo>"),
    "casas_participant_id": (re.compile(r"\bCA\d{3}\b"), "CA###"),
    # CE participant file IDs; keeps only the sensor reading `P001 1700` and the documented range P001–P388.
    "ce_participant_id": (re.compile(r"(?<!–)\bP\d{3}\b(?! 1700)(?!–P388)"), "P###"),
    "holdout_id_list": (re.compile(r"12 IDs now in holdout: [0-9, ]+\d"), "12 IDs now in holdout: [list withheld in public derivative]"),
    "bare_holdout_ids": (re.compile(r"Only CA###, \d{3} and \d{3} had"), "Only three of these IDs had"),
    "example_rows": (re.compile(r"\| CA### \(diag \d+\) \|"), None),  # numbered below
    "linkage_tie_wording": (re.compile(r"CA### and CA### are identical recordings with different diagnosis records"),
                            "two development recordings are identical but carry different participant records"),
}
DOC_RULES = ["provider_batch_id", "provider_request_id", "local_path", "casas_participant_id", "ce_participant_id",
             "holdout_id_list", "bare_holdout_ids", "example_rows", "linkage_tie_wording"]
META_RULES = ["provider_batch_id", "provider_request_id", "local_path"]


def redact(text, names):
    applied = {}
    for n in names:
        rx, rep = RULES[n]
        if n == "example_rows":
            k = iter(range(1, 1000))
            text, c = rx.subn(lambda m: f"| Example {next(k)} |", text)
        else:
            text, c = rx.subn(rep, text)
        if c:
            applied[n] = c
    return text, applied


MANIFEST = []


def emit(dst, data, source, source_bytes, transform, note=""):
    p = OUT / dst
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    MANIFEST.append({"path": dst, "sha256": sha(data), "source": source, "source_sha256": sha(source_bytes) if source_bytes is not None else None,
                     "status": "original" if transform is None else "public_derivative", "transform": transform or {}, "note": note})


def copy(dst, repo, path, rules=None, tracked=True, header=True, note=""):
    raw = git_blob(repo, path) if tracked else (repo / path).read_bytes()
    src = f"{'main' if repo == MAIN else 'trace'}:{path}" + (f"@{head(repo)[:7]}" if tracked else " (untracked working tree)")
    if not rules:
        return emit(dst, raw, src, raw, None, note)
    text, applied = redact(raw.decode(), rules)
    if not applied:
        return emit(dst, raw, src, raw, None, note)
    if header and dst.endswith(".md"):
        desc = "; ".join(f"{k} x{v}" for k, v in applied.items())
        text = (f"> **Public derivative** of `{path}` ({src}; original SHA-256 `{sha(raw)[:16]}…`). Redactions: {desc}. "
                f"Wording and numbers are otherwise unchanged. The original is retained in the private research archive; "
                f"see `RELEASE_MANIFEST.json`.\n\n") + text
    emit(dst, text.encode(), src, raw, applied, note)


def emit_json(dst, obj, source, source_bytes, transform, note=""):
    emit(dst, (json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode(), source, source_bytes, transform, note)


def main():
    if OUT.exists():
        sys.exit(f"refusing: {OUT} exists (build into a new directory)")
    OUT.mkdir(parents=True)

    # top level
    for f in ("LICENSE", "requirements.txt", "requirements-lock.txt"):
        copy(f, MAIN, f)
    # research code (main); the older TRACE handover engine in main is superseded by the frozen TRACE engine below
    research_scripts = [l for l in subprocess.run(["git", "-C", str(MAIN), "ls-files", "scripts"], capture_output=True,
                        text=True, check=True).stdout.split() if "/trace_" not in l]
    for f in research_scripts:
        copy(f, MAIN, f, META_RULES)
    for f in subprocess.run(["git", "-C", str(MAIN), "ls-files", "tests"], capture_output=True, text=True, check=True).stdout.split():
        copy(f, MAIN, f, META_RULES)
    # frozen TRACE engine and synthetic suite (TRACE checkout, the S2-tested versions)
    for f in ("__init__", "config", "costs", "data", "e0", "interface", "jsonio", "ledger", "prompts", "references",
              "renderer", "sampling", "schema", "verifier"):
        copy(f"scripts/trace_engine/{f}.py", TRACE, f"scripts/trace_engine/{f}.py", META_RULES)
    for f in ("__init__", "score", "synthetic"):
        copy(f"scripts/trace_suite/{f}.py", TRACE, f"scripts/trace_suite/{f}.py", META_RULES)
    for f in ("tests/test_trace_core.py", "tests/trace_fixtures/medication.json", "tests/trace_fixtures/proposals.json"):
        copy(f, TRACE, f, META_RULES)

    # protocols, reports, errata (derivatives where needed)
    main_docs = ["protocol.md"] + [f"protocol-amendment-{i}.md" for i in range(1, 6)] + [
        "protocol-changes.md", "freeze-log.md", "final-results.md", "final-evaluation-checklist.md", "timeline.md",
        "data-manifest.md", "data-audit.md", "open-questions.md", "feasibility-matrix.md", "alternative-endpoints-feasibility.md",
        "redistribution-review.md", "phase2-report.md", "phase2b-diagnostics.md", "phase2c-report.md", "phase2d-report.md",
        "phase2e-report.md", "phase3a-report.md"]
    for f in main_docs:
        copy(f"docs/{f}", MAIN, f"docs/{f}", DOC_RULES)
    copy("docs/errata.md", MAIN, "docs/errata.md", DOC_RULES, tracked=False)
    for f in ("protocol-amendment-6-trace.md", "trace-architecture.md", "trace-display.schema.json", "trace-human-audit.md",
              "trace-local-evaluation.md", "trace-report.md", "trace-reproduction.md", "trace-related-work.md",
              "trace-suite-authoring.md", "trace-payload-inventory.md", "trace-handover.md"):
        copy(f"docs/trace/{f}", TRACE, f"docs/{f}", DOC_RULES)

    # aggregate results (paths kept so scripts find them)
    for f in ("data/final/holdout/results_studyA.json", "data/final/holdout/results_studyB.json",
              "data/final/holdout/internal/llm_merge.json", "data/final/holdout/internal/llm_merge_full460.json",
              "data/phase2c/llm_merge.json", "data/phase2c/results_phase2c.json", "data/phase2d/partC_results.json",
              "data/phase2d/partA_results.json", "data/phase2d/oracle_audit.json", "data/phase2/results.json",
              "data/phase2b/diagnostics.json", "data/phase2b/calibration.json", "data/phase2e/studyb_results.json",
              "data/phase3a/results_revised.json", "data/phase3a/retrospective_table.json", "data/final/frozen_config.json",
              "data/interface/schema.md"):
        copy(f, MAIN, f, META_RULES)
    # complete aggregate Prioritize bootstrap results (from the git-ignored private package)
    for f in ("posthoc/results.json", "posthoc/config.json", "posthoc/analysis.py", "claims.json", "build_claims.py"):
        copy(f"results/prioritize/{f}", MAIN, f"release-prep/final-research/{f}", META_RULES, tracked=False,
             note="aggregate output / code only; the private package itself is not released")
    copy("results/prioritize/REPORTING.md", MAIN, "release-prep/final-research/REPORTING.md", DOC_RULES, tracked=False)

    # TRACE S2 aggregate (derivative: aggregate keys only) and synthetic engineering results (original)
    raw = git_blob(TRACE, "data/trace/real_test.json")
    t = json.loads(raw)
    emit_json("results/trace/s2_aggregate.json",
              {k: t[k] for k in ("kind", "split", "cases", "groups", "categories", "subchecks", "counterexamples", "passes",
                                 "precision_crosses_threshold")} | {"_note": "Aggregate counts of the single locked S2 run (24 activities, 14 participants). The participant-linked suite and per-case records are not released."},
              f"trace:data/trace/real_test.json@{head(TRACE)[:7]}", raw, {"selected_aggregate_keys": 9, "dropped": ["elapsed_seconds"]})
    for f in ("synthetic_dev.json", "synthetic_test.json", "synthetic_freeze.json"):
        copy(f"results/trace/{f}", TRACE, f"data/trace/{f}", META_RULES)

    # longitudinal: code, protocol, approved v3 public artefacts, aggregate-only derivative of results.json
    L = "external/casas_longitudinal/"
    for f in ("PROTOCOL.md", "analysis.py", "run.py", "fetch.py", "inventory.py", "config.yaml", "mapping.csv",
              "freeze.json", "requirements.txt", ".python-version", "test_analysis.py", "test_inventory.py"):
        copy(f"longitudinal/{f}", MAIN, L + f, DOC_RULES if f.endswith(".md") else META_RULES)
    z = (MAIN / L / "review_only/longitudinal-website-public-v3.zip").read_bytes()
    with zipfile.ZipFile(io.BytesIO(z)) as zz:
        for m in ("public/demo.json", "public/aggregate.json", "public/ATTRIBUTION.txt"):
            b = zz.read(m)
            emit(f"longitudinal/{m}", b, f"main:{L}review_only/longitudinal-website-public-v3.zip!{m}", b, None,
                 "owner-approved rounded public artefact (v3)")
    raw = (MAIN / L / "formal/results.json").read_bytes()
    r = json.loads(raw)
    keep = ("config_sha256", "commit", "tag", "households", "primary_delta", "decision", "home_D_median", "M1_better_homes",
            "paired_secondary", "secondary_arm_means", "sensitivity", "abstentions")
    emit_json("longitudinal/results_aggregate.json", {k: r[k] for k in keep}, f"main:{L}formal/results.json (untracked)", raw,
              {"selected_aggregate_keys": len(keep), "dropped": sorted(set(r) - set(keep))},
              "household-level, household-class-level, QC-by-home and un-rounded demo records withheld")

    # TRACE-Synthetic (screened). Withheld: evaluation manifests/answers/requests, rater packets/keys, authorization
    # records, and the scenario generator + oracle (they regenerate the locked evaluation answer keys).
    S = "trace-synthetic/"
    syn = ["AMENDMENTS.md", "CORRECTIVE_PILOT_REPORT.md", "CORRECTIVE_PILOT_REPORT_ZH.md", "COST.md", "FREEZE.md",
           "HUMAN_REVIEW.md", "PILOT_PLAN.md", "PILOT_RESULTS.md", "PRIVACY_AUDIT.md", "PROTOCOL.md", "README.md", "RUBRIC.md",
           "config.json", "corrective.py", "pilot_report.py", "run.py", "tests/test_tsyn.py", "manifests/pilot.json",
           "answers/pilot.json", "locks/core.json", "locks/design_freeze.json", "locks/scope.json", "locks/execution_closed.json",
           "locks/authorization_pilot.TEMPLATE.json", "receipts/cost_estimate.json", "receipts/outbound_pilot.jsonl",
           "receipts/privacy_audit.json", "receipts/pilot_preflight.json", "receipts/pilot_preflight_tests.txt",
           "receipts/test_results.txt", "receipts/stray_test_marker_pilot_submitted.json",
           "receipts/corrective/outbound_pilot.jsonl", "receipts/corrective/privacy_audit.json",
           "receipts/corrective/execution_audit.json", "receipts/corrective/first_pilot_preservation.json"]
    syn += [f"core/trace_engine/{p.name}" for p in sorted((MAIN / S / "core/trace_engine").glob("*.py"))]
    syn += [f"tsyn/{p.name}" for p in sorted((MAIN / S / "tsyn").glob("*.py")) if p.name not in ("world.py", "oracle.py")]
    syn += [f"results/{p.name}" for p in sorted((MAIN / S / "results").glob("pilot_*"))]
    syn += [f"results/corrective/{p.name}" for p in sorted((MAIN / S / "results/corrective").glob("pilot_*"))]
    for f in syn:
        copy(f"trace-synthetic/{f}", MAIN, S + f, META_RULES, tracked=False)

    # public tools and docs written for this release
    for f in ("screen_release.py", "verify_public.py", "screen_allow.json"):
        copy(f"public_verify/{f}", MAIN, f"closeout/public_tools/{f}", tracked=False)
    for p in sorted(PUBDOCS.iterdir()):
        copy(p.name, MAIN, f"closeout/public_docs/{p.name}", tracked=False)

    emit_json("RELEASE_MANIFEST.json", {"built_from": {"main": head(MAIN), "trace": head(TRACE)},
                                         "files": sorted(MANIFEST, key=lambda m: m["path"])}, "build_candidate.py", None, None)
    print(json.dumps({"files": len(MANIFEST), "derivatives": sum(m["status"] == "public_derivative" for m in MANIFEST)}))


if __name__ == "__main__":
    main()
