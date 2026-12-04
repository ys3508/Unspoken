"""Pilot-only local preflight. Rebuilds and re-audits the 36 pilot envelopes; no network, no token counting."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import re
import sys
from pathlib import Path

from tsyn import ROOT, freeze, load_config, oracle as O
from tsyn import cost as K, provider, requests as Q
from tsyn.adapter import LG, ledger_for

CITE = re.compile(r"\b([0-9a-f]{6}):(\d{2})\b")


def leaves(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from leaves(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, obj


def classify(path: str) -> str:
    if path == "custom_id":
        return "generic: stage, arm, ordinal"
    if path in ("params.model", "params.max_tokens", "params.output_config.effort"):
        return "generic: configuration"
    if path == "params.system":
        return "generic: fixed instruction (exact match)"
    if path.startswith("params.output_config.format"):
        return "generic: frozen E3 JSON schema (exact match)"
    if path == "params.messages[0].role":
        return "generic: role"
    if path == "params.messages[0].content":
        return "synthetic: invented scenario message"
    return "UNEXPECTED"


def run() -> dict:
    cfg = load_config()
    scope = json.loads((ROOT / "locks/scope.json").read_bytes())
    freeze.verify("design")
    scenarios = Q.load_manifest("pilot")
    reqs = Q.build("pilot", scenarios)
    saved = [json.loads(x) for x in (ROOT / "receipts/outbound_pilot.jsonl").read_text().splitlines()]
    same_as_saved = [Q.canonical(r) for r in saved] == [Q.canonical(r) for r in reqs.values()]
    audit = Q.audit("pilot", reqs, scenarios)
    inventory, unexpected = {}, []
    for env in reqs.values():
        for path, _ in leaves(env):
            key = re.sub(r"format\..*", "format.<schema>", path)
            inventory[key] = classify(path)
            if classify(path) == "UNEXPECTED":
                unexpected.append(path)
    cites, refs = [], []
    for k, scn in enumerate(scenarios):
        _, lg = ledger_for(scn)
        scope_token = hashlib.sha256(f"trace-scope-v1|{scn['target']['id']}".encode()).hexdigest()[:6]
        user = reqs[f"tsyn-pilo-E1-{k + 1:03d}"]["params"]["messages"][0]["content"]
        found = CITE.findall(user)
        cites.append(bool(found) and all(t == scope_token == lg["scope"] and 1 <= int(n) <= len(lg["entries"])
                                         for t, n in found))
        t = O.truth(scn)
        dr, pr = LG.find(lg, "DURATION_REF")["value"], LG.find(lg, "TASK_PRIOR")["value"]
        refs.append((("status" in dr) == bool(t["dur_ref"].get("insufficient"))) and
                    ("status" in dr or all(dr[x] == t["dur_ref"][x] for x in ("n", "q10", "q50", "q90", "percentile")))
                    and (("status" in pr) == bool(t["prior"].get("insufficient"))) and
                    ("status" in pr or pr["rate_pct"] == t["prior"]["rate_pct"]))
    m = cfg["model"]
    try:
        sdk = importlib.metadata.version("anthropic")
    except importlib.metadata.PackageNotFoundError:
        sdk = None
    gate = {}
    for stage in ("pilot", "evaluation"):
        try:
            provider.check_gates(stage, reqs if stage == "pilot" else {})
            gate[stage] = "WOULD PROCEED"
        except provider.Refused as e:
            gate[stage] = f"refused: {e}"
    bound_batch, bound_std = K.strict_bound(reqs), K.strict_bound(reqs, batch=False)
    return {
        "label": "TRACE-Synthetic pilot-only local preflight; no provider request, token count or spend",
        "scope": scope, "design_lock_verified": True,
        "endpoint": {"submit": f"POST {provider.ENDPOINT_BASE}/v1/messages/batches",
                     "poll": f"GET {provider.ENDPOINT_BASE}/v1/messages/batches/{{batch_id}}",
                     "results": f"GET {provider.ENDPOINT_BASE}/v1/messages/batches/{{batch_id}}/results",
                     "api_key_source": "environment variable TSYN_ANTHROPIC_KEY at run time (not read here)",
                     "sdk": {"package": "anthropic", "version_in_this_interpreter": sdk, "interpreter": sys.executable,
                             "locked_version": "2.16.0 (requirements-lock.txt; present in the repository .venv)",
                             "client": "max_retries=0, explicit base_url"}},
        "model": {"id": m["model"], "max_tokens": m["max_tokens"], "effort": m["effort"],
                  "unset_parameters": ["temperature", "top_p", "top_k", "stop_sequences", "tools", "metadata",
                                       "speed (default standard; no fast mode)", "service_tier",
                                       "inference_geo (workspace default applies)", "thinking (controlled by effort)"]},
        "requests": {"count": len(reqs), "per_arm": {a: sum(f"-{a}-" in k for k in reqs) for a in ("E1", "E2", "E3")},
                     "request_set_sha256": Q.sha(reqs),
                     "outbound_file_sha256": hashlib.sha256((ROOT / "receipts/outbound_pilot.jsonl").read_bytes()).hexdigest(),
                     "identical_to_saved_envelopes": same_as_saved, "per_request_sha256": audit["per_request_sha256"]},
        "privacy": {"problems": audit["problems"], "field_inventory": inventory, "unexpected_fields": unexpected,
                    "evidence_ids_scoped_to_invented_target": all(cites),
                    "reference_values_recomputed_from_invented_rows": all(refs),
                    "real_documentation_lines_compared": audit["real_documentation_lines_compared"],
                    "e3_schema_sha256": audit["e3_schema_sha256"], "system_prompt_sha256": audit["system_prompt_sha256"],
                    "sdk_added_transport_metadata": "API key, anthropic-version, content-type, user-agent and SDK "
                                                    "platform headers (OS, architecture, runtime and SDK versions); "
                                                    "no scenario content"},
        "cost": {"batch_upper_usd": bound_batch, "standard_upper_usd_if_batch_discount_not_applied": bound_std,
                 "previous_ratio_estimate_usd": round(K.worst_case_usd(reqs), 4), "cap_usd": scope["hard_cap_usd"],
                 "fits_cap_batch": bound_batch["usd_upper"] <= scope["hard_cap_usd"]},
        "gates_now": gate,
        "environment_gate_set": os.environ.get(provider.GATE_ENV) is not None,
        "authorization_record_present": (ROOT / "locks/authorization_pilot.json").exists(),
    }
