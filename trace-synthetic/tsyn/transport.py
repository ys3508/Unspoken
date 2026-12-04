"""E3 provider transport for the corrective pilot (amendment 2026-12-03, "corrective transport").

Why: the first pilot's E3 output schema (frozen `schema.api_output_schema()`: one `anyOf` with 15 strict object
branches, each with a nested strict `fields` object) was rejected by the provider for all 12 E3 requests:
"The compiled grammar is too large ...". The frozen TRACE schema, verifier, renderer, ledger, references and E0 are
NOT changed. Only the provider-facing envelope changes:

  frozen claim     {"type": <one of 15>, "fields": {<typed fields>}, "cites": [<ledger id>]}
  transport claim  {"type": <one of 15>, "fields_json": "<the same fields object, serialized as JSON text>", "cites": [...]}

The transport schema has no union, no optional property and no nested typed object, so the grammar is small. The
generation constraint that is lost is the grammar-level typing of `fields` (keys, value types, enums inside fields);
those are now checked only locally, by the frozen `schema.check_schema` inside the frozen verifier.

Decoding is lossless and never repairs: `fields_json` is parsed with the frozen strict `jsonio.loads`. If it is not
valid JSON, the claim keeps the original string as `fields` (so the frozen schema rejects it as `schema_wrong_type`);
nothing is dropped, coerced or reordered. Every claim reaches the frozen verifier, and E2.5 and E3 receive the same
decoded bytes, derived from one model response. No network code here."""
from __future__ import annotations

import hashlib
import json

from tsyn.adapter import schema as S
from trace_engine import jsonio

TRANSPORT_KEYS = {"type", "fields_json", "cites"}

TRANSPORT_NOTE = """
Transport format (required by the output schema): return {"claims": [...]} where each claim is {"type", "fields_json", "cites"}. "fields_json" is the claim's fields object written as JSON text, with exactly the fields listed for that type and numbers as JSON numbers, e.g. a DURATION_IS claim has "fields_json": "{\\"seconds\\": 229.7}". Everything else above applies unchanged."""


def output_format() -> dict:
    claim = {"type": "object", "additionalProperties": False, "required": ["type", "fields_json", "cites"],
             "properties": {"type": {"type": "string", "enum": list(S.CLAIMS)},
                            "fields_json": {"type": "string"},
                            "cites": {"type": "array", "items": {"type": "string"}}}}
    return {"type": "json_schema", "schema": {"type": "object", "additionalProperties": False, "required": ["claims"],
                                              "properties": {"claims": {"type": "array", "items": claim}}}}


def complexity(fmt: dict) -> dict:
    """Counts against the provider's published explicit limits (24 optional parameters, 16 union parameters)."""
    opt = unions = objects = 0

    def walk(node):
        nonlocal opt, unions, objects
        if isinstance(node, dict):
            if "anyOf" in node or isinstance(node.get("type"), list):
                unions += 1
            if node.get("type") == "object":
                objects += 1
                opt += len(set(node.get("properties", {})) - set(node.get("required", [])))
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(fmt)
    return {"optional_parameters": opt, "union_parameters": unions, "object_nodes": objects,
            "anyof_branches": sum(len(n["anyOf"]) for n in _nodes(fmt) if "anyOf" in n),
            "bytes": len(json.dumps(fmt, separators=(",", ":")))}


def _nodes(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _nodes(v)
    elif isinstance(node, list):
        for v in node:
            yield from _nodes(v)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def decode(raw: str) -> dict:
    """Transport response -> the frozen claim format, recording every transport-level problem.

    Returns {"text": str handed to BOTH E2.5 and E3, "raw_sha256", "decoded_sha256", "top_level": None|reason,
    "transport_failures": [{"index", "reason"}], "claims_received": n}. When the top level is not a transport object,
    the raw text is passed through unchanged so the frozen parser records its own parse failure."""
    out = {"raw_sha256": sha(raw), "top_level": None, "transport_failures": [], "claims_received": 0}
    try:
        obj = jsonio.loads(raw)
    except (ValueError, TypeError, RecursionError):
        obj = None
        out["top_level"] = "not_json"
    if out["top_level"] is None and not (isinstance(obj, dict) and set(obj) == {"claims"}
                                         and isinstance(obj["claims"], list)):
        out["top_level"] = "wrong_top_level_shape"
    if out["top_level"]:
        out.update(text=raw, decoded_sha256=sha(raw))
        return out
    rebuilt = []
    for k, c in enumerate(obj["claims"]):
        if not (isinstance(c, dict) and set(c) == TRANSPORT_KEYS and isinstance(c["fields_json"], str)):
            out["transport_failures"].append({"index": k, "reason": "transport_claim_shape"})
            rebuilt.append(c)  # passed through unchanged; the frozen verifier rejects it
            continue
        try:
            fields = jsonio.loads(c["fields_json"])
        except (ValueError, TypeError, RecursionError):
            out["transport_failures"].append({"index": k, "reason": "fields_json_not_json"})
            fields = c["fields_json"]  # kept verbatim; frozen schema rejects a non-object
        else:
            if not isinstance(fields, dict):
                out["transport_failures"].append({"index": k, "reason": "fields_json_not_object"})
        rebuilt.append({"type": c["type"], "fields": fields, "cites": c["cites"]})
    out["claims_received"] = len(rebuilt)
    text = json.dumps({"claims": rebuilt}, ensure_ascii=False, allow_nan=False)
    out.update(text=text, decoded_sha256=sha(text))
    return out


def original_schema_failures(decoded_text: str) -> list:
    """Frozen `schema.check_schema` on each decoded claim of an allowed type (reported separately from transport
    failures; the frozen verifier applies the same check and rejects these claims)."""
    try:
        claims = jsonio.loads(decoded_text)["claims"]
    except (ValueError, TypeError, KeyError, RecursionError):
        return []
    res = []
    for k, c in enumerate(claims):
        typ = c.get("type") if isinstance(c, dict) else None
        if typ in S.CLAIMS:
            why = S.check_schema(c)
            if why:
                res.append({"index": k, "type": typ, "reason": why})
        else:
            res.append({"index": k, "type": typ, "reason": "type_not_allowed_or_missing"})
    return res
