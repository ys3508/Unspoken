"""Construct and audit every proposed outbound request locally. Nothing here opens a network connection."""
from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

from tsyn import ROOT, load_config
from tsyn import prompts as P
from tsyn import world as W
from tsyn.adapter import ledger_for

STAGE_CODE = {"pilot": "pilo", "evaluation": "eval"}
ENVELOPE_KEYS = {"custom_id", "params"}
PARAM_KEYS = {"model", "max_tokens", "system", "messages", "output_config"}
FORBIDDEN = [
    (r"\bCA\d{2,}\b|\bP\d{3}\b|\bTest\d|\bdiagnos|dementia|alzheim|\bMCI\b|cognitive.?impair|\bpatient", "source or clinical term"),
    (r"CASAS|Zenodo|Washington State|WSU|holdout|participant|subject\s?\d", "source/study identifier"),
    (r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b|\b\d{1,2}:\d{2}(:\d{2})?\b", "calendar date or clock time"),
    (r"/Users/|\\\\|\.(txt|csv|npz|pkl|json)\b|file:", "path or file name"),
    (r"\b(?:M|D|I|A|L|T|E|F|P|R|SS|LS|LL|MA|AD)\d{3}\b", "CASAS-style sensor identifier"),
]
SENSOR_TOKEN = re.compile(r"\b[A-Z]{1,2}\d{3}\b")


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def sha(obj) -> str:
    return hashlib.sha256(canonical(obj)).hexdigest()


def load_manifest(stage):
    return json.loads((ROOT / "manifests" / f"{stage}.json").read_bytes())


VARIANTS = ("original", "corrective")


def systems(variant="original") -> dict:
    """Per-arm system prompts. "corrective" (amendment 2026-12-03) appends the E3 transport note; E1/E2 unchanged."""
    if variant == "original":
        return dict(P.SYSTEMS)
    from tsyn import transport
    return {**P.SYSTEMS, "E3": P.SYSTEMS["E3"] + transport.TRANSPORT_NOTE}


def e3_format(variant="original") -> dict:
    if variant == "original":
        return P.e3_format()
    from tsyn import transport
    return transport.output_format()


def build(stage, scenarios, variant="original") -> dict:
    assert variant in VARIANTS
    cfg = load_config()["model"]
    sysp, fmt = systems(variant), e3_format(variant)
    out = {}
    for k, scn in enumerate(scenarios):
        _, lg = ledger_for(scn)
        user = P.user_content(scn, lg)
        for arm in ("E1", "E2", "E3"):
            oc = {"effort": cfg["effort"]}
            if arm == "E3":
                oc["format"] = fmt
            cid = f"tsyn-{STAGE_CODE[stage]}-{arm}-{k + 1:03d}"
            out[cid] = {"custom_id": cid, "params": {"model": cfg["model"], "max_tokens": cfg["max_tokens"],
                                                     "system": sysp[arm],
                                                     "messages": [{"role": "user", "content": user}],
                                                     "output_config": oc}}
    return out


def casas_documentation() -> list:
    """Text constants of the real task documentation, parsed statically (no import, no record access)."""
    src = Path(ROOT).parent / "scripts" / "run_llm_baseline.py"
    if not src.exists():
        return []
    texts = []
    for node in ast.walk(ast.parse(src.read_text())):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") in ("TASK_TITLE", "TASK_STEPS", "SENSOR_MAP")
                                                for t in node.targets):
            value = ast.literal_eval(node.value)
            if isinstance(value, str):
                texts += value.splitlines()
            else:
                for v in value.values():
                    texts += v if isinstance(v, list) else [v]
    return texts


def shingles(text, n=6):
    w = re.findall(r"[a-z0-9]+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)


def audit(stage, reqs, scenarios, variant="original") -> dict:
    cfg = load_config()
    sysp = systems(variant)
    problems = []
    real = casas_documentation()
    real_sh = set().union(*(shingles(x) for x in real)) if real else set()
    real_ids = set(SENSOR_TOKEN.findall("\n".join(real)))
    pattern = re.compile(cfg["custom_id_pattern"])
    schema = e3_format(variant)
    by_k = {}
    for cid, env in reqs.items():
        k = int(cid.rsplit("-", 1)[1]) - 1
        scn = scenarios[k]
        p = env["params"]
        checks = [set(env) == ENVELOPE_KEYS, pattern.fullmatch(cid) is not None, env["custom_id"] == cid,
                  set(p) == PARAM_KEYS, p["model"] == cfg["model"]["model"], p["max_tokens"] == cfg["model"]["max_tokens"],
                  type(p["max_tokens"]) is int, p["system"] in sysp.values(),
                  isinstance(p["messages"], list) and len(p["messages"]) == 1,
                  set(p["messages"][0]) == {"role", "content"}, p["messages"][0]["role"] == "user",
                  isinstance(p["messages"][0]["content"], str),
                  set(p["output_config"]) == ({"effort", "format"} if "-E3-" in cid else {"effort"}),
                  p["output_config"]["effort"] == cfg["model"]["effort"],
                  "-E3-" not in cid or p["output_config"]["format"] == schema,
                  p["system"] == sysp[cid.split("-")[2]]]
        if not all(checks):
            problems.append(f"{cid}: envelope allowlist failure at check {checks.index(False)}")
        user = p["messages"][0]["content"]
        # Fixed instructions are verified by exact equality above; they name prohibited topics on purpose.
        for text in strings({**env, "params": {k: v for k, v in p.items() if k != "system"}}):
            for rx, why in FORBIDDEN:
                if re.search(rx, text, re.I if why != "CASAS-style sensor identifier" else 0):
                    problems.append(f"{cid}: {why}")
        ids = set(SENSOR_TOKEN.findall(user))
        if not ids <= set(scn["task"]["sensors"]) or not all(re.fullmatch(W.SENSOR_PATTERN, s) for s in ids):
            problems.append(f"{cid}: sensor identifier outside the invented layout")
        if ids & real_ids:
            problems.append(f"{cid}: identifier present in real task documentation")
        if shingles(user) & real_sh:
            problems.append(f"{cid}: six-word overlap with real task documentation")
        if scn["id"] in user or scn["target"]["id"] in user or any(r["id"] in user for r in scn["references"]):
            problems.append(f"{cid}: internal scenario identifier in content")
        by_k.setdefault(k, set()).add(user)
    if any(len(v) != 1 for v in by_k.values()):
        problems.append("arms of one scenario do not share an identical user message")
    return {"stage": stage, "requests": len(reqs), "scenarios": len(scenarios), "problems": problems,
            "request_set_sha256": sha(reqs), "per_request_sha256": {k: sha(v) for k, v in sorted(reqs.items())},
            "real_documentation_lines_compared": len(real), "e3_schema_sha256": sha(schema),
            "system_prompt_sha256": {a: hashlib.sha256(s.encode()).hexdigest() for a, s in sysp.items()},
            "variant": variant}
