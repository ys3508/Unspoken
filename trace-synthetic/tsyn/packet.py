"""Blinded, randomized human-review packets. Arm labels, system identity and verifier decisions are withheld."""
from __future__ import annotations

import csv
import io
import json
import re

import numpy as np

from tsyn import prompts as P
from tsyn.adapter import C, ledger_for

ABSENT = "[No explanation was produced.]"
TEMPLATE_ABSTAIN = ("No statement beyond the ranking inputs passed verification for this activity.",
                    "No substantive explanation available.")
CITATION = re.compile(r"\s*\[[0-9a-f]{6}:\d{2}(?:,\s*[0-9a-f]{6}:\d{2})*\]")
ITEM_FIELDS = ["item", "rater", "output_status_if_visible(ok/empty/refusal/invalid)", "key_facts_covered(ids)",
               "qualifications_present(ids)", "arm_guess(prose/template/unsure)", "comments"]
CLAIM_FIELDS = ["item", "rater", "claim_no", "claim_text", "label(supported/unsupported/boundary/ambiguous)",
                "category(U-*/B-* or blank)", "fact_ids", "citation(correct/incorrect/none/na)", "notes"]


def display_text(arm_record) -> str:
    """Common normalisation for every arm: drop the shared footer, unify abstention wording, keep citations."""
    if arm_record["status"] in ("invalid",) or not arm_record["text"].strip():
        return ABSENT
    lines = [ln for ln in arm_record["text"].splitlines() if ln.strip() and ln.strip() != C.FOOTER]
    lines = [ABSENT if ln.strip() in TEMPLATE_ABSTAIN else ln for ln in lines]
    return "\n".join(lines) or ABSENT


def evidence_sheet(scn) -> str:
    _, lg = ledger_for(scn)
    return P.user_content(scn, lg)


def build(stage, scenarios, answers, assembled, raters, seed) -> tuple[dict, dict]:
    """Returns (packets per rater, private key). The key alone links item codes to scenario and arm."""
    rng = np.random.default_rng(seed)
    pairs = [(s["id"], arm) for s in scenarios for arm in ("E0", "E1", "E2", "E2.5", "E3")]
    codes = {}
    while len(codes) < len(pairs):
        c = f"R{int(rng.integers(16**6)):06x}"
        if c not in codes.values():
            codes[pairs[len(codes)]] = c
    key = {"stage": stage, "seed": seed, "items": {c: {"scenario": s, "arm": a,
                                                      "status": assembled[s]["arms"][a]["status"]}
                                                  for (s, a), c in codes.items()}}
    scenario_code = {s["id"]: f"S{k + 1:02d}" for k, s in enumerate(scenarios)}
    packets = {}
    for rater in raters:
        order = rng.permutation(len(pairs))
        sheets = {scenario_code[s["id"]]: {"evidence": evidence_sheet(s), "reference_answers":
                  {k: v for k, v in answers[s["id"]].items() if k != "scenario"}} for s in scenarios}
        items = [{"item": codes[pairs[j]], "scenario": scenario_code[pairs[j][0]],
                  "explanation": display_text(assembled[pairs[j][0]]["arms"][pairs[j][1]])} for j in order]
        shared = ("Every explanation is shown with this common notice, which is not rated: " + C.FOOTER)
        buf_i, buf_c = io.StringIO(), io.StringIO()
        csv.writer(buf_i).writerow(ITEM_FIELDS)
        csv.writer(buf_c).writerow(CLAIM_FIELDS)
        packets[rater] = {"README": "See HUMAN_REVIEW.md. Rate every item independently; do not confer.",
                          "shared_notice": shared, "scenarios": sheets, "items": items,
                          "item_form.csv": buf_i.getvalue(), "claim_form.csv": buf_c.getvalue()}
    for p in packets.values():
        blob = json.dumps(p)
        for arm in ("E0", "E1", "E2", "E2.5", "E3", "TRACE", "verif"):
            if re.search(rf"\b{re.escape(arm)}\b", blob):
                raise ValueError("arm or system label leaked into a review packet")
    return packets, key
