"""Provider submission for TRACE-Synthetic. NOT AUTHORIZED: every call below refuses before any import or network
access unless all owner gates pass. There is no token-counting operation in this workspace."""
from __future__ import annotations

import json
import os

from tsyn import ROOT, load_config
from tsyn import requests as Q

GATE_ENV = "TSYN_PROVIDER_AUTHORIZED"
# Test isolation (amendment 2026-12-03): the test suite sets SANDBOX_ENV and points PATHS at a temporary directory.
# With SANDBOX_ENV set, submit/collect refuse before reading any record, writing any marker or importing a client.
SANDBOX_ENV = "TSYN_TEST_SANDBOX"
PATHS = {"locks": ROOT / "locks", "results": ROOT / "results"}
RUNS = ("original", "corrective")
ENDPOINT_BASE = "https://api.anthropic.com"  # POST /v1/messages/batches; GET /v1/messages/batches/{id}[/results]


# 2026-12-03 owner amendment: the USD cap and the budget-confirmation checks
# ("workspace_spend_limit_set_at_or_below_cap", "no_priority_tier_or_fast_mode_billing") were removed by the owner, who
# authorized the pilot's API costs directly. Privacy, scope, digest, request-count, freeze and no-resubmission gates remain.
ACCOUNT_CHECKS = ("workspace_identified", "batch_api_enabled_for_workspace", "model_available_in_workspace",
                  "data_retention_terms_reviewed", "training_use_setting_reviewed", "inference_geo_reviewed",
                  "console_access_limited_to_approved_roles")


class Refused(RuntimeError):
    pass


def _sandbox_guard():
    if os.environ.get(SANDBOX_ENV):
        raise Refused("test sandbox: provider access is disabled in automated tests")


def _results(run: str):
    if run not in RUNS:
        raise Refused(f"unknown run {run!r}")
    return PATHS["results"] if run == "original" else PATHS["results"] / "corrective"


def _auth_path(stage: str, run: str):
    return PATHS["locks"] / (f"authorization_{stage}.json" if run == "original" else f"authorization_{stage}_corrective.json")


def _client():
    _sandbox_guard()
    import anthropic  # noqa: PLC0415  (only after every gate)
    return anthropic.Anthropic(api_key=os.environ["TSYN_ANTHROPIC_KEY"], base_url=ENDPOINT_BASE, max_retries=0)


def check_gates(stage: str, reqs: dict, run: str = "original") -> dict:
    """Local-only checks. Returns the authorization record; raises Refused otherwise."""
    _sandbox_guard()
    if (PATHS["locks"] / "execution_closed.json").exists():
        raise Refused("experimental execution is closed; no further provider requests")
    scope = json.loads((PATHS["locks"] / "scope.json").read_bytes())
    if stage not in scope["authorized_stages"]:
        raise Refused(f"{stage} is outside the authorized scope ({scope['authorized_stages']})")
    if os.environ.get(GATE_ENV) != "owner-approved-synthetic-only":
        raise Refused("provider requests are not authorized (environment gate absent)")
    if run == "corrective":
        # one corrective pilot, only after the first pilot ended and was collected (amendment 2026-12-03)
        if stage != "pilot" or scope.get("corrective_runs", {}).get(stage) != 1:
            raise Refused("no corrective run is authorized for this stage")
        if not (PATHS["results"] / f"{stage}_responses.jsonl").exists():
            raise Refused("the corrective run requires the collected first run")
    auth_path = _auth_path(stage, run)
    if not auth_path.exists():
        raise Refused(f"no owner authorization record for {stage}")
    auth = json.loads(auth_path.read_bytes())
    if auth.get("request_set_sha256") != Q.sha(reqs) or auth.get("model") != load_config()["model"]["model"]:
        raise Refused("authorized digest or model differs from the requests that would be sent")
    if auth.get("synthetic_only") is not True or not auth.get("approved_by_role") or not auth.get("cost_authorized_by_owner"):
        raise Refused("authorization record incomplete")
    checks = auth.get("account_settings_verified", {})
    if set(checks) != set(ACCOUNT_CHECKS) or not all(v in (True, "unverified") for v in checks.values()):
        raise Refused("every account setting must be recorded explicitly as true or \"unverified\"")
    if not all(v is True for v in checks.values()):
        # 2026-12-03 owner amendment: for the entirely synthetic pilot only, settings the owner explicitly records as
        # unverified do not block, provided the owner acknowledges this in the record. Every other stage still needs true.
        if stage != "pilot" or auth.get("unverified_account_settings_accepted_for_synthetic_pilot") is not True:
            raise Refused("owner has not confirmed every workspace, retention, training and access check")
    if len(reqs) != scope["requests"][stage] or auth.get("requests") != len(reqs):
        raise Refused("request count differs from the authorized scope")
    if auth.get("run", "original") != run:
        raise Refused("authorization record is for a different run")
    if (_results(run) / f"{stage}_submitted.json").exists():
        raise Refused(f"{stage} ({run}) was already submitted; no resubmission")
    from tsyn import freeze
    if not (ROOT / "locks" / "design_freeze.json").exists():
        raise Refused("the evaluation design must be frozen before any provider request")
    freeze.verify("design")
    if stage == "evaluation":
        if not (ROOT / "locks" / "final_freeze.json").exists():
            raise Refused("evaluation requires the final freeze")
        freeze.verify("final")
    return auth


def submit(stage: str, run: str = "original") -> str:
    _sandbox_guard()
    reqs = Q.build(stage, Q.load_manifest(stage), "original" if run == "original" else "corrective")
    check_gates(stage, reqs, run)
    out = _results(run)
    out.mkdir(exist_ok=True)
    marker = out / f"{stage}_submitted.json"
    with marker.open("x") as f:
        json.dump({"stage": stage, "run": run, "request_set_sha256": Q.sha(reqs), "state": "creating"}, f)
    client = _client()
    batch = client.messages.batches.create(requests=[{"custom_id": k, "params": v["params"]} for k, v in reqs.items()])
    marker.write_text(json.dumps({"stage": stage, "run": run, "request_set_sha256": Q.sha(reqs), "batch_id": batch.id,
                                  "created_at": str(batch.created_at)}))
    return batch.id


def collect(stage: str, run: str = "original") -> str:
    _sandbox_guard()
    out = _results(run) / f"{stage}_responses.jsonl"
    if stage not in json.loads((PATHS["locks"] / "scope.json").read_bytes())["authorized_stages"]:
        raise Refused(f"{stage} is outside the authorized scope")
    if os.environ.get(GATE_ENV) != "owner-approved-synthetic-only" or out.exists():
        raise Refused("collection not authorized or already collected")
    marker = json.loads((_results(run) / f"{stage}_submitted.json").read_bytes())
    client = _client()
    batch = client.messages.batches.retrieve(marker["batch_id"])
    if batch.processing_status != "ended":
        raise Refused("batch still processing; collect later, never resubmit")
    with out.open("x") as f:
        for r in client.messages.batches.results(batch.id):
            row = {"custom_id": r.custom_id, "result": r.result.type, "text": "", "stop_reason": None, "usage": None}
            if r.result.type == "succeeded":
                m = r.result.message
                row.update(text="".join(b.text for b in m.content if b.type == "text"), stop_reason=m.stop_reason,
                           model=m.model, usage={"input": m.usage.input_tokens, "output": m.usage.output_tokens})
                if run == "corrective":  # added for the corrective run: refusal details and full usage
                    sd = getattr(m, "stop_details", None)
                    row["stop_details"] = sd.model_dump() if sd is not None else None
                    row["usage_full"] = m.usage.model_dump()
            elif run == "corrective" and r.result.type == "errored":
                row["error"] = r.result.error.model_dump()
            f.write(json.dumps(row) + "\n")
    if run == "corrective":
        (_results(run) / f"{stage}_batch.json").write_text(json.dumps(
            {"batch_id": batch.id, "processing_status": batch.processing_status, "created_at": str(batch.created_at),
             "ended_at": str(batch.ended_at), "request_counts": batch.request_counts.model_dump()}, indent=1))
    return str(out)
