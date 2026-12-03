#!/usr/bin/env python3
"""Unspoken Phase 2c step 4 - offline LLM knowledge-grounding comparison (docs/protocol-amendment-2.md, A2.c).

Development data only. Three conditions on ONE common seeded development subset, same model, same
scoring format:
  A  task identity + full duration
  B  task identity + raw ambient sensor-event sequence
  C  documented task instructions + documented sensor-map entries + the same ambient sequence
No annotations, step/error tokens, experimenter markers, diagnosis, participant IDs or labels are sent.

  python scripts/run_llm_baseline.py              # dry run: GET /v1/models, token count, cost estimate; no scored call
  python scripts/run_llm_baseline.py --confirm    # submit one Message Batch, poll, save results
  python scripts/run_llm_baseline.py --offline    # no network at all: subset + character counts only

The API key is read from the environment variable UNSPOKEN_ANTHROPIC_KEY or, if unset, from the
git-ignored .env file in the repository root. It is never printed or logged.
Prompts below are FROZEN (A2.c): do not edit them after the first scored call.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unspoken_data as U  # noqa: E402

SEED = 20261202
MODEL = "claude-opus-5-5"
MAX_TOKENS = 1024
EFFORT = "low"
CAP_USD = 8.0                    # development cap (A2.c); total project LLM budget is USD 20
PRICE_IN, PRICE_OUT = 2.0, 10.0  # USD per million tokens, Opus 5.5 Message Batches (verified 2026-12-02)
PILOT = 24                       # activities whose prompts are token-counted exactly to fit the tokens/char ratio
MARGIN = 1.10
OUT = os.path.join(U.ROOT, "data", "phase2c")
RESULTS = os.path.join(OUT, "llm_results.jsonl")
STATE = os.path.join(OUT, "llm_batch.json")

# ----------------------------------------------------------------------------- frozen prompt material
TASK_TITLE = {
    1: "Sweep the kitchen and dust the living room.",
    2: "Obtain a set of medicines and a weekly medicine dispenser, fill as per directions.",
    3: "Write a birthday card, enclose a check and address an envelope.",
    4: "Find the appropriate DVD and watch the corresponding news clip.",
    5: "Obtain a watering can and water all plants in the living space.",
    6: "Answer the phone and respond to questions pertaining to the video from task 4.",
    7: "Prepare a cup of soup using the microwave.",
    8: "Pick a complete outfit for an interview from a selection of clothing.",
}
TASK_STEPS = {  # documents/activitylist.txt (CASAS cognitive_assessment)
    1: ["retrieves broom from supply closet", "retrieves duster from supply closet", "retrieves dust pan and brush from closet",
        "sweeps kitchen floor", "uses dust pan and brush", "dusts living room", "dusts dining room",
        "returns broom to supply closet", "returns duster to supply closet", "returns dust pan and brush to supply closet"],
    2: ["retrieves materials from cupboard \"A\"", "reads instructions", "fills dispenser with medication"],
    3: ["sits at dining room table", "retrieves birthday card", "writes birthday wish inside the card", "retrieves check",
        "writes check for birthday card", "puts birthday card and check in envelope", "addresses the envelope",
        "places envelope in the mail organizer"],
    4: ["moves to the living room", "selects correct DVD", "reads instructions next to the T.V.", "uses remote to turn on TV",
        "selects correct channel", "watches news clip", "turns off T.V.", "returns DVD to pile"],
    5: ["retrieves watering can from supply closet", "fills watering can", "waters plants (windowsill)",
        "waters plants (coffee table)", "empties extra water into sink", "returns watering can to supply closet"],
    6: ["answers the phone", "answers questions over the phone", "sits down during conversation", "stands in one place",
        "walks around during phone call", "hangs up the phone"],
    7: ["retrieves materials from cupboard \"A\"", "fills measuring cup with water", "boils water in microwave",
        "pours water into cup of noodles", "retrieves pitcher of water from refrigerator", "pours glass of water",
        "returns pitcher of water", "waits for water to simmer in cup of noodles", "brings all items to dining room table"],
    8: ["moves to hallway closet", "chooses correct outfit from closet (shirt, pants, shoes, coat, tie)",
        "lays out clothes on living room couch"],
}
SENSOR_MAP = """Documented sensor map (from the apartment floor plan; only these entries are documented):
- D007: cupboard door
- I006: cupboard, middle shelf, left; I004: cupboard, middle shelf, right
- I001: cupboard, bottom shelf, left; I002: cupboard, bottom shelf, right; I007: counter
- D008: freezer; D009: fridge; D010: microwave
- I005: TV shelf, left; I003: TV shelf, right
- A001: burner; A002: hot water; A003: cold water (the floor plan labels these AD1-A, AD1-B, AD1-C; matching them to A001-A003 is an inference from naming)
- L003: kitchen light; L004: living-room light
All other sensor IDs are undocumented: do not assume what they measure or where they are."""
SYSTEM = """You review recordings of one person performing one scripted household task in a smart-home test apartment.
Estimate how likely it is that the person made at least one error while performing the task. Errors in this study include omitting a step, substituting a wrong object or action, doing an irrelevant action, or doing a step inefficiently.
Use only the information given in the message. Do not assume information that is not there.
Answer with:
- review_score: an integer from 0 to 100 (0 = certainly no error, 100 = certainly at least one error);
- evidence: one sentence naming the information your score rests on."""
SYSTEM_C_EXTRA = """
- unconfirmed_steps: the documented task steps (copied from the list) that you cannot confirm from the sensor events, either because no documented sensor covers them or because the expected documented sensor did not fire. An unconfirmed step is not by itself an error."""


def schema(cond):
    props = {"review_score": {"type": "integer"}, "evidence": {"type": "string"}}
    req = ["review_score", "evidence"]
    if cond == "C":
        props["unconfirmed_steps"] = {"type": "array", "items": {"type": "string"}}
        req.append("unconfirmed_steps")
    return {"type": "json_schema", "schema": {"type": "object", "properties": props, "required": req, "additionalProperties": False}}


def seq_text(a):
    return "\n".join(f"{e.t:.1f} {e.sensor} {e.msg}" for e in a.events)


def build_request(cond, a):
    if cond == "A":
        user = f"Task: {TASK_TITLE[a.task]}\nFull duration of the activity: {a.duration:.0f} seconds."
        system = SYSTEM
    elif cond == "B":
        user = (f"Task: {TASK_TITLE[a.task]}\nAmbient sensor events during the activity ({len(a.events)} events; "
                f"columns: seconds from task start, sensor ID, message):\n{seq_text(a)}")
        system = SYSTEM
    else:
        steps = "\n".join(f"{j + 1}) {s}" for j, s in enumerate(TASK_STEPS[a.task]))
        user = (f"Task: {TASK_TITLE[a.task]}\nDocumented task steps:\n{steps}\n\n{SENSOR_MAP}\n\n"
                f"Ambient sensor events during the activity ({len(a.events)} events; columns: seconds from task start, "
                f"sensor ID, message):\n{seq_text(a)}")
        system = SYSTEM + SYSTEM_C_EXTRA
    return {"model": MODEL, "max_tokens": MAX_TOKENS, "system": system,
            "messages": [{"role": "user", "content": user}],
            "output_config": {"effort": EFFORT, "format": schema(cond)}}


def prompt_hash():
    h = hashlib.sha256(json.dumps([SYSTEM, SYSTEM_C_EXTRA, SENSOR_MAP, TASK_TITLE, TASK_STEPS, MODEL, MAX_TOKENS, EFFORT,
                                   schema("A"), schema("C")], sort_keys=True, default=str).encode()).hexdigest()
    return h


# ----------------------------------------------------------------------------- common subset
def ordered_dev_pool():
    """Primary-eligible development activities in a seeded, stratified (task x label) order: any prefix is
    approximately proportionally stratified. Labels are used only to order the pool, never sent."""
    insts = U.load_instances("dev")
    assert all(a.split == "dev" for a in insts), "development only"
    strata = {}
    for a in insts:
        lab, _, _ = U.classify(a, "primary", "primary")
        if lab in ("positive", "negative"):
            strata.setdefault((a.task, lab), []).append(a)
    rng = np.random.default_rng(SEED)
    keyed = []
    for key in sorted(strata):
        lst = sorted(strata[key], key=lambda a: a.iid)
        perm = rng.permutation(len(lst))
        for rank, j in enumerate(perm):
            keyed.append(((rank + 0.5) / len(lst), key, lst[j]))
    keyed.sort(key=lambda x: (x[0], x[1]))
    return [a for _, _, a in keyed]


# ----------------------------------------------------------------------------- API helpers
def api_key():
    k = os.environ.get("UNSPOKEN_ANTHROPIC_KEY")
    if k:
        return k
    path = os.path.join(U.ROOT, ".env")
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line.startswith("export "):
                line = line[7:]
            if line.startswith("UNSPOKEN_ANTHROPIC_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("UNSPOKEN_ANTHROPIC_KEY not found in the environment or .env")


def client():
    import anthropic
    return anthropic.Anthropic(api_key=api_key())


def check_model(cl):
    ids = [m.id for m in cl.models.list(limit=100)]
    m = cl.models.retrieve(MODEL)
    print(f"GET /v1/models: {len(ids)} models listed; {MODEL!r} -> id {m.id!r} ({getattr(m, 'display_name', '')})")
    return m.id


def count(cl, req):
    return cl.messages.count_tokens(model=req["model"], system=req["system"], messages=req["messages"],
                                    output_config=req["output_config"]).input_tokens


def estimate(pool, ratio):
    """Worst-case cost per prefix size n (input tokens from the char ratio, output = MAX_TOKENS)."""
    cum, out = 0.0, []
    for a in pool:
        for c in "ABC":
            r = build_request(c, a)
            chars = len(r["system"]) + len(r["messages"][0]["content"])
            cum += math.ceil(chars * ratio) * PRICE_IN / 1e6 + MAX_TOKENS * PRICE_OUT / 1e6
        out.append(cum)
    return out


def plan(cl=None, cap=CAP_USD):
    pool = ordered_dev_pool()
    if cl is None:
        ratio = 1 / 2.0  # offline placeholder (no token counting); not used for a submission
        print("offline: tokens/char ratio placeholder 0.5 (no API call)")
    else:
        pilot = pool[:PILOT]
        tok = chars = 0
        worst = 0.0
        for a in pilot:
            for c in "ABC":
                r = build_request(c, a)
                n = count(cl, r)
                ch = len(r["system"]) + len(r["messages"][0]["content"])
                tok += n
                chars += ch
                worst = max(worst, n / ch)
        ratio = worst * MARGIN
        print(f"token count pilot: {PILOT} activities x 3 conditions, {tok} input tokens, mean {tok / chars:.3f} tokens/char, "
              f"worst {worst:.3f}; using {ratio:.3f} (x{MARGIN})")
    cost = estimate(pool, ratio)
    n = max([i + 1 for i, c in enumerate(cost) if c <= cap] or [0])
    sub = pool[:n]
    per = {c: {"calls": n, "input_tokens": 0} for c in "ABC"}
    for a in sub:
        for c in "ABC":
            r = build_request(c, a)
            per[c]["input_tokens"] += math.ceil((len(r["system"]) + len(r["messages"][0]["content"])) * ratio)
    for c in "ABC":
        per[c]["max_output_tokens"] = n * MAX_TOKENS
        per[c]["worst_case_usd"] = per[c]["input_tokens"] * PRICE_IN / 1e6 + per[c]["max_output_tokens"] * PRICE_OUT / 1e6
    total = sum(v["worst_case_usd"] for v in per.values())
    npos = sum(U.classify(a, "primary", "primary")[0] == "positive" for a in sub)
    print(f"common subset: {n} of {len(pool)} primary development activities ({npos} error-positive), "
          f"{len({a.person for a in sub})} persons, tasks {sorted({a.task for a in sub})}")
    for c in "ABC":
        v = per[c]
        print(f"  condition {c}: {v['calls']} calls, ~{v['input_tokens']} input tokens, <= {v['max_output_tokens']} output tokens, "
              f"worst case USD {v['worst_case_usd']:.2f}")
    print(f"  total worst case USD {total:.2f} (cap {cap:.2f}; batch prices in/out {PRICE_IN}/{PRICE_OUT} per MTok)")
    print(f"prompt hash {prompt_hash()}")
    if total > cap + 1e-9:
        sys.exit("ABORT: estimate exceeds cap")
    return sub, per, total


# ----------------------------------------------------------------------------- batch submit / poll / save
def submit(cl, sub, model_id, per, total):
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request
    reqs = []
    for a in sub:
        for c in "ABC":
            r = build_request(c, a)
            r["model"] = model_id
            reqs.append(Request(custom_id=f"{c}__{a.iid}", params=MessageCreateParamsNonStreaming(**r)))
    b = cl.messages.batches.create(requests=reqs)
    json.dump({"batch_id": b.id, "submitted_at": time.time(), "model_id": model_id, "n_requests": len(reqs),
               "subset": [a.iid for a in sub], "prompt_hash": prompt_hash(), "estimate": per, "estimate_total_usd": total},
              open(STATE, "w"), indent=1)
    print(f"submitted batch {b.id} with {len(reqs)} requests")
    return b.id


def poll_and_save(cl):
    st = json.load(open(STATE))
    while True:
        b = cl.messages.batches.retrieve(st["batch_id"])
        print(f"{time.strftime('%H:%M:%S')} batch {b.processing_status} {b.request_counts}", flush=True)
        if b.processing_status == "ended":
            break
        time.sleep(60)
    lat = (b.ended_at - b.created_at).total_seconds() if b.ended_at and b.created_at else None
    n_in = n_out = 0
    with open(RESULTS, "w") as fh:
        for r in cl.messages.batches.results(st["batch_id"]):
            cond, iid = r.custom_id.split("__", 1)
            row = {"custom_id": r.custom_id, "condition": cond, "iid": iid, "result_type": r.result.type,
                   "batch_id": st["batch_id"], "batch_latency_s": lat, "prompt_hash": st["prompt_hash"]}
            if r.result.type == "succeeded":
                msg = r.result.message
                row["model"] = msg.model
                row["stop_reason"] = msg.stop_reason
                row["usage"] = {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens}
                n_in += msg.usage.input_tokens
                n_out += msg.usage.output_tokens
                text = "".join(blk.text for blk in msg.content if blk.type == "text")
                row["text"] = text
                try:
                    row["parsed"] = json.loads(text)
                except json.JSONDecodeError:
                    row["parsed"] = None
            fh.write(json.dumps(row) + "\n")
    cost = n_in * PRICE_IN / 1e6 + n_out * PRICE_OUT / 1e6
    st.update({"ended_at": time.time(), "batch_latency_s": lat, "input_tokens": n_in, "output_tokens": n_out, "cost_usd": cost})
    json.dump(st, open(STATE, "w"), indent=1)
    print(f"saved {RESULTS}: input {n_in} output {n_out} tokens, cost USD {cost:.2f}, batch latency {lat} s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirm", action="store_true", help="submit the batch (otherwise dry run)")
    ap.add_argument("--offline", action="store_true", help="no network: subset and character counts only")
    ap.add_argument("--cap", type=float, default=CAP_USD)
    args = ap.parse_args()
    if args.cap > CAP_USD:
        sys.exit(f"cap above the development limit USD {CAP_USD}")
    os.makedirs(OUT, exist_ok=True)
    if args.offline:
        plan(None, args.cap)
        return
    cl = client()
    if os.path.exists(STATE) and "ended_at" not in json.load(open(STATE)):
        print("an earlier batch is pending; resuming polling (no new submission)")
        poll_and_save(cl)
        return
    if os.path.exists(RESULTS):
        sys.exit(f"{RESULTS} already exists; refusing to submit again")
    model_id = check_model(cl)
    sub, per, total = plan(cl, args.cap)
    if not args.confirm:
        print("dry run only: no scored call made. Re-run with --confirm to submit.")
        return
    submit(cl, sub, model_id, per, total)
    poll_and_save(cl)


if __name__ == "__main__":
    main()
