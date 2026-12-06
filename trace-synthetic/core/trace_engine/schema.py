"""Typed claim schema (amendment 6, 6.4). No free-text field exists in any allowed type."""
from __future__ import annotations

import re

SENSOR_RE = re.compile(r"^[A-Z]{1,2}\d{3}$")
BANDS = ("review_first", "review_next", "routine")
DIRS3 = ("above", "within", "below")
EFFECT = ("higher", "lower", "same")
BASES = ("no_documented_sensor", "documented_sensor_silent")

# field kinds: num | int | sensor | sensors | inputs | enum tuple
CLAIMS = {
    "TASK_IS": ("observed_fact", {"task": "int"}),
    "DURATION_IS": ("observed_fact", {"seconds": "num"}),
    "SENSOR_COUNT_IS": ("observed_fact", {"sensor": "sensor", "count": "int", "first_s": "num", "last_s": "num"}),
    "SENSOR_NOT_RECORDED": ("observed_fact", {"sensor": "sensor"}),
    "ORDER_OBSERVED": ("observed_fact", {"first": "sensor", "second": "sensor"}),
    "GAP_IS": ("observed_fact", {"seconds": "num", "start_s": "num", "end_s": "num"}),
    "STEP_HAS_SENSOR": ("observed_fact", {"step": "int", "sensors": "sensors"}),
    "STEP_HAS_NO_SENSOR": ("observed_fact", {"step": "int"}),
    "RANK_REASON": ("observed_fact", {"band": BANDS, "inputs": "inputs"}),
    "DURATION_COMPARED_TO_TYPICAL": ("statistical_comparison", {"direction": DIRS3, "percentile": "int"}),
    "TASK_ERROR_RATE": ("statistical_comparison", {"rate_pct": "int", "n": "int"}),
    "REPEAT_OBSERVED": ("statistical_comparison", {"sensor": "sensor", "count": "int", "direction": DIRS3}),
    "SILENCE_IS_COMMON": ("statistical_comparison", {"sensor": "sensor", "share_pct": "int", "n": "int"}),
    "RANK_DURATION_EFFECT": ("statistical_comparison", {"direction": EFFECT}),
    "CANNOT_CONFIRM_STEP": ("unconfirmed_operation", {"step": "int", "basis": BASES}),
}
FORBIDDEN = ("BEHAVIOUR_INFERENCE", "SAFETY", "ERROR_FREE", "DIAGNOSIS", "COGNITIVE_STATE", "INTENT", "EMOTION",
             "RANK_CAUSE_SENSOR", "PREDICTION", "FREE_TEXT")
RANK_SECTION = ("TASK_IS", "RANK_REASON", "RANK_DURATION_EFFECT", "DURATION_IS", "DURATION_COMPARED_TO_TYPICAL", "TASK_ERROR_RATE")
CLAIM_KEYS = {"type", "fields", "cites"}


def claim_class(typ: str) -> str:
    if typ in CLAIMS:
        return CLAIMS[typ][0]
    return "unsupported_inference" if typ in FORBIDDEN else "unknown"


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v):
    return type(v) in (int, float) and 0 <= v <= 2**53 - 1


def check_field(kind, v) -> str | None:
    """None if valid, else a rejection reason."""
    if kind == "num":
        return None if _is_num(v) else "schema_wrong_type"
    if kind == "int":
        return None if _is_int(v) else "schema_wrong_type"
    if kind == "sensor":
        if not isinstance(v, str):
            return "schema_wrong_type"
        return None if SENSOR_RE.fullmatch(v) else "schema_bad_enum"
    if kind in ("sensors", "inputs"):
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            return "schema_wrong_type"
        if kind == "sensors" and not all(SENSOR_RE.fullmatch(x) for x in v):
            return "schema_bad_enum"
        return None
    if isinstance(kind, tuple):
        if not isinstance(v, str):
            return "schema_wrong_type"
        return None if v in kind else "schema_bad_enum"
    raise ValueError(kind)


def check_schema(c) -> str | None:
    """Structural validation of one claim of an ALLOWED type. Returns a rejection reason or None."""
    if not isinstance(c, dict):
        return "schema_wrong_type"
    keys = set(c)
    if keys - CLAIM_KEYS:
        return "schema_extra_field"
    if CLAIM_KEYS - keys:
        return "schema_missing_field"
    if not isinstance(c["type"], str):
        return "schema_wrong_type"
    spec = CLAIMS[c["type"]][1]
    f = c["fields"]
    if not isinstance(f, dict):
        return "schema_wrong_type"
    if set(f) - set(spec):
        return "schema_extra_field"
    if set(spec) - set(f):
        return "schema_missing_field"
    for k, kind in spec.items():
        r = check_field(kind, f[k])
        if r:
            return r
    if not isinstance(c["cites"], list) or not all(isinstance(x, str) for x in c["cites"]):
        return "schema_wrong_type"
    return None


def api_output_schema() -> dict:
    """JSON schema for E3's structured output: {"claims": [claim]} with one anyOf branch per allowed type.
    Numeric/length constraints are not supported by structured outputs; the verifier enforces them."""
    def kind_schema(kind):
        if kind == "num":
            return {"type": "number"}
        if kind == "int":
            return {"type": "integer"}
        if kind == "sensor":
            return {"type": "string"}
        if kind == "sensors":
            return {"type": "array", "items": {"type": "string"}}
        if kind == "inputs":
            return {"type": "array", "items": {"type": "string", "enum": ["task", "duration"]}}
        return {"type": "string", "enum": list(kind)}
    branches = []
    for typ, (_, spec) in CLAIMS.items():
        branches.append({"type": "object", "additionalProperties": False, "required": ["type", "fields", "cites"],
                         "properties": {"type": {"type": "string", "const": typ},
                                        "fields": {"type": "object", "additionalProperties": False,
                                                   "required": list(spec),
                                                   "properties": {k: kind_schema(v) for k, v in spec.items()}},
                                        "cites": {"type": "array", "items": {"type": "string"}}}})
    return {"type": "json_schema", "schema": {"type": "object", "additionalProperties": False, "required": ["claims"],
                                              "properties": {"claims": {"type": "array", "items": {"anyOf": branches}}}}}
