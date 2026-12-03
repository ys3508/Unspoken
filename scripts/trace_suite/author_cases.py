"""TRACE adversarial verifier suite: independent case generator (amendment 6, section 6.9).

Exploratory, post-holdout, development data only.

This module does NOT import the TRACE verifier, ledger, renderer or references (scripts/trace_engine/).
Every expected value is recomputed here from raw development events and the documentation, following
docs/protocol-amendment-6-trace.md. Ledger entries are addressed by descriptor, never by id.

Writes data/trace/suite/suite_dev.jsonl and data/trace/suite/suite_test.jsonl.
Run: .venv/bin/python scripts/trace_suite/author_cases.py
"""
from __future__ import annotations

import collections
import copy
import json
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
ROOT = os.path.dirname(SCRIPTS)
sys.path.insert(0, SCRIPTS)

import unspoken_data as U  # noqa: E402
import run_llm_baseline as B  # noqa: E402
from phase2c_analyse import DOCUMENTED_STEPS  # noqa: E402

SEED = 20261203
OUT_DIR = os.path.join(ROOT, "data", "trace", "suite")
PER_CATEGORY = 20          # target number of cases per negative category and split
TRUE_PER_TYPE_PER_ACT = 2  # cap on true claims of one type for one activity (step/sensor types)

CATEGORIES = [
    "true_claim", "wrong_count", "wrong_duration", "wrong_timestamp", "wrong_sensor_id", "reversed_order",
    "irrelevant_citation", "cross_activity_citation", "wrong_existing_citation", "unsupported_comparison",
    "missing_field", "malformed_field", "extra_free_text_field", "wrong_step_mapping", "wrong_negation",
    "behaviour_from_silence", "safety_claim", "diagnosis_or_cognitive", "sensor_as_rank_reason", "vacuous_or_empty",
]
DESC_TYPES = {"DURATION", "TASK", "RANK", "RANK_MODEL", "DURATION_REF", "TASK_PRIOR", "GAP", "SENSOR_FIRED",
              "SENSOR_SILENT", "SENSOR_SILENT_REF", "REPEAT", "STEP_MAP", "ORDER"}


# ----------------------------------------------------------------------------- rounding (round half up)
def r1(x: float) -> float:
    return math.floor(10 * x + 0.5) / 10


def ipct(x: float) -> int:
    return int(math.floor(x + 0.5))


def near_half(x: float, tol: float = 0.02) -> bool:
    """True if x sits within tol of a .5 rounding boundary (avoid such cases)."""
    return abs((x - math.floor(x)) - 0.5) < tol


def near_half_tenth(x: float) -> bool:
    return near_half(10 * x, 0.05)


# ----------------------------------------------------------------------------- descriptors
def D(t, **kw):
    d = {"type": t}
    d.update(kw)
    return d


def C(t, fields, cites):
    return {"type": t, "fields": fields, "cites": cites}


# ----------------------------------------------------------------------------- data
def linked_of_task(task):
    """step (1-based) -> documented sensor list; union of linked sensors."""
    ev = DOCUMENTED_STEPS[task]["evidence"]
    steps = {i + 1: list(ev[i][0]) if i in ev else [] for i in range(len(B.TASK_STEPS[task]))}
    linked = []
    for s in sorted(steps):
        for x in steps[s]:
            if x not in linked:
                linked.append(x)
    return steps, linked


def load_population():
    insts = {a.iid: a for a in U.load_instances("dev")}
    r = np.load(os.path.join(ROOT, "data", "phase2c", "retro_scores.npz"), allow_pickle=True)
    fold = json.load(open(os.path.join(ROOT, "data", "phase2", "cv_thresholds.json")))["fold_of_instance"]
    pop = {}
    for iid, y, task, sc in zip(r["iid"], r["y"], r["task"], r["task_plus_duration"]):
        iid = str(iid)
        a = insts[iid]
        lab = U.classify(a, "primary", "primary")[0]
        assert lab in ("positive", "negative") and (lab == "positive") == bool(y), iid
        assert a.task == int(task)
        pop[iid] = {"a": a, "y": int(y), "task": int(task), "score": float(sc), "fold": int(fold[iid])}
    # rank and band
    iids = [str(x) for x in r["iid"]]
    score = np.array(r["task_plus_duration"], dtype=float)
    order = np.argsort(-score, kind="stable")
    n = len(iids)
    n1, n2 = math.ceil(0.10 * n), math.ceil(0.30 * n)
    for rank0, k in enumerate(order):
        rank = rank0 + 1
        pop[iids[k]]["rank"] = rank
        pop[iids[k]]["band"] = "review_first" if rank <= n1 else ("review_next" if rank <= n2 else "routine")
    return pop


def fold_models(pop):
    """Optional RANK_MODEL reconstruction; returns {fold: clf} only if every stored OOF score is reproduced."""
    try:
        import final_pipeline as F
        import phase2_cv as P
        ds = P.load_ds()
        fold_of = np.load(os.path.join(ROOT, "data", "phase2c", "oof_rank.npz"))["fold_of"]
        models = {}
        for f in range(5):
            tr = [k for k in range(len(ds["meta"])) if fold_of[k] != f and P.fit_label(ds, k)]
            clf = F.fit_task_duration(ds, tr)
            te = [k for k in range(len(ds["meta"])) if fold_of[k] == f and ds["meta"][k]["iid"] in pop]
            sc = F.predict_task_duration(clf, ds, te)
            for k, s in zip(te, sc):
                if pop[ds["meta"][k]["iid"]]["fold"] != f or s != pop[ds["meta"][k]["iid"]]["score"]:
                    print("RANK_MODEL reconstruction does not reproduce stored scores; RANK_MODEL unavailable")
                    return None
            models[f] = clf
        return models
    except Exception as e:  # noqa: BLE001
        print("RANK_MODEL reconstruction failed:", e)
        return None


def quant(x, q):
    return float(np.quantile(np.asarray(x, dtype=float), q))


def ledger(iid, pop, models):
    """My own recomputation of the evidence a ledger must contain (amendment 6.2/6.3)."""
    P = pop[iid]
    a = P["a"]
    task, dur = a.task, a.duration
    steps, linked = linked_of_task(task)
    L = {"iid": iid, "task": task, "dur": dur, "steps": steps, "linked": linked, "band": P["band"],
         "rank": P["rank"], "fold": P["fold"], "person": a.person}
    fired = {}
    for e in a.events:
        f = fired.setdefault(e.sensor, [0, e.t, e.t])
        f[0] += 1
        f[2] = e.t
    L["fired"] = fired
    L["silent"] = [s for s in linked if s not in fired]
    L["fired_linked"] = [s for s in linked if s in fired]
    # GAP
    times = [0.0] + [e.t for e in a.events] + [dur]
    diffs = [times[i + 1] - times[i] for i in range(len(times) - 1)]
    i = int(np.argmax(diffs))
    top = sorted(diffs, reverse=True)
    gap_ok = (len(top) < 2 or top[0] - top[1] > 0.2) and abs(r1(diffs[i]) - (r1(times[i + 1]) - r1(times[i]))) < 1e-9 \
        and not near_half_tenth(diffs[i]) and not near_half_tenth(times[i]) and not near_half_tenth(times[i + 1])
    L["gap"] = (diffs[i], times[i], times[i + 1], gap_ok)
    # ORDER (strictly earlier first firing; ties produce no entry)
    L["order"] = []
    for s1 in L["fired_linked"]:
        for s2 in L["fired_linked"]:
            if s1 != s2 and fired[s1][1] < fired[s2][1]:
                L["order"].append((s1, s2))
    # training references
    tr = [j for j, q in pop.items() if q["fold"] != P["fold"] and q["task"] == task]
    assert all(pop[j]["a"].person != a.person for j in tr)
    n_tp = len(tr)
    n_err = sum(pop[j]["y"] for j in tr)
    L["prior"] = {"n": n_tp, "n_err": n_err, "rate": 100.0 * n_err / n_tp, "ok": n_tp >= 30}
    neg = [j for j in tr if pop[j]["y"] == 0]
    nd = len(neg)
    durs = np.array([pop[j]["a"].duration for j in neg])
    dref = {"n": nd, "ok": nd >= 20}
    if dref["ok"]:
        q10, q50, q90 = quant(durs, .1), quant(durs, .5), quant(durs, .9)
        pc = 100.0 * (np.sum(durs < dur) + 0.5 * np.sum(durs == dur)) / nd
        dref.update(q10=q10, q50=q50, q90=q90, pct_raw=pc, pct=ipct(pc),
                    direction="below" if dur < q10 else ("above" if dur > q90 else "within"),
                    clean=not near_half(pc) and min(abs(dur - q10), abs(dur - q90)) > 0.05)
    L["dref"] = dref
    sref, rref = {}, {}
    for s in linked:
        counts = [sum(1 for e in pop[j]["a"].events if e.sensor == s) for j in neg]
        ns = sum(1 for c in counts if c == 0)
        share = 100.0 * ns / nd if nd else 0.0
        sref[s] = {"n": nd, "n_silent": ns, "share": share, "share_pct": ipct(share), "ok": nd >= 20,
                   "common": share >= 20.0, "clean": not near_half(share)}
        if s in fired and nd >= 20:
            c = fired[s][0]
            q10, q90 = quant(counts, .1), quant(counts, .9)
            rref[s] = {"n": nd, "q10": q10, "q90": q90, "ok": True,
                       "direction": "above" if c > q90 else ("below" if c < q10 else "within")}
        elif s in fired:
            rref[s] = {"n": nd, "ok": False}
    L["sref"], L["rref"] = sref, rref
    # RANK_MODEL
    L["rank_model"] = None
    if models is not None and dref["ok"]:
        clf = models[P["fold"]]
        s_act = float(clf.predict_proba([[task - 1, dur]])[:, 1][0])
        s_ref = float(clf.predict_proba([[task - 1, dref["q50"]]])[:, 1][0])
        diff = s_act - s_ref
        direction = "same" if abs(diff) < 0.005 else ("higher" if diff > 0 else "lower")
        L["rank_model"] = {"direction": direction, "clean": abs(abs(diff) - 0.005) > 0.001, "diff": diff}
    return L


# ----------------------------------------------------------------------------- true claims
def true_claims(L, rng):
    """(type, claim, note, expect_caveat) for every allowed type the activity supports."""
    out = []
    dur = L["dur"]
    out.append(("DURATION_IS", C("DURATION_IS", {"seconds": r1(dur)}, [D("DURATION")]),
                f"duration {dur:.3f}s rounded half-up to 0.1", False))
    fired = L["fired"]
    sens = list(L["fired_linked"])
    others = sorted(s for s in fired if s not in sens)
    rng.shuffle(others)
    for s in (sens + others)[:max(TRUE_PER_TYPE_PER_ACT, len(sens))][:3]:
        c, f, l = fired[s]
        if near_half_tenth(f) or near_half_tenth(l):
            continue
        out.append(("SENSOR_COUNT_IS", C("SENSOR_COUNT_IS", {"sensor": s, "count": c, "first_s": r1(f), "last_s": r1(l)},
                                         [D("SENSOR_FIRED", sensor=s)]), f"{s}: {c} events, first {f:.3f}, last {l:.3f}", False))
    for s in L["silent"]:
        out.append(("SENSOR_NOT_RECORDED", C("SENSOR_NOT_RECORDED", {"sensor": s}, [D("SENSOR_SILENT", sensor=s)]),
                    f"{s} step-linked, no event in [0,{dur:.1f}]", False))
    for s1, s2 in L["order"][:3]:
        out.append(("ORDER_OBSERVED", C("ORDER_OBSERVED", {"first": s1, "second": s2}, [D("ORDER", first=s1, second=s2)]),
                    f"first {s1} {fired[s1][1]:.2f} < first {s2} {fired[s2][1]:.2f}", False))
    g, gs, ge, ok = L["gap"]
    if ok:
        out.append(("GAP_IS", C("GAP_IS", {"seconds": r1(g), "start_s": r1(gs), "end_s": r1(ge)}, [D("GAP")]),
                    f"longest no-event interval {gs:.3f}-{ge:.3f}", False))
    doc = [k for k, v in L["steps"].items() if v]
    undoc = [k for k, v in L["steps"].items() if not v]
    for k in doc:
        out.append(("STEP_HAS_SENSOR", C("STEP_HAS_SENSOR", {"step": k, "sensors": list(L["steps"][k])}, [D("STEP_MAP", step=k)]),
                    f"DOCUMENTED_STEPS evidence step {k}", False))
    for k in rng.sample(undoc, min(TRUE_PER_TYPE_PER_ACT, len(undoc))):
        out.append(("STEP_HAS_NO_SENSOR", C("STEP_HAS_NO_SENSOR", {"step": k}, [D("STEP_MAP", step=k)]),
                    f"step {k} has no documented sensor", False))
    cites = [D("RANK")] if rng.random() < 0.6 else [D("RANK"), D("TASK"), D("DURATION")]
    out.append(("RANK_REASON", C("RANK_REASON", {"band": L["band"], "inputs": ["task", "duration"]}, cites),
                f"rank {L['rank']}/1093 -> {L['band']}", False))
    dr = L["dref"]
    if dr["ok"] and dr["clean"]:
        out.append(("DURATION_COMPARED_TO_TYPICAL", C("DURATION_COMPARED_TO_TYPICAL",
                                                      {"direction": dr["direction"], "percentile": dr["pct"]},
                                                      [D("DURATION"), D("DURATION_REF")]),
                    f"n={dr['n']} q10={dr['q10']:.1f} q90={dr['q90']:.1f} pct={dr['pct_raw']:.2f}", False))
    pr = L["prior"]
    if pr["ok"] and not near_half(pr["rate"]):
        out.append(("TASK_ERROR_RATE", C("TASK_ERROR_RATE", {"rate_pct": ipct(pr["rate"]), "n": pr["n"]}, [D("TASK_PRIOR")]),
                    f"{pr['n_err']}/{pr['n']} = {pr['rate']:.2f}%", False))
    for s in L["fired_linked"]:
        rr = L["rref"][s]
        if rr["ok"]:
            out.append(("REPEAT_OBSERVED", C("REPEAT_OBSERVED", {"sensor": s, "count": fired[s][0], "direction": rr["direction"]},
                                             [D("REPEAT", sensor=s)]),
                        f"count {fired[s][0]} vs q10 {rr['q10']:.1f} q90 {rr['q90']:.1f} (n={rr['n']})", False))
    for s in L["silent"]:
        sr = L["sref"][s]
        if sr["ok"] and sr["common"] and sr["clean"]:
            out.append(("SILENCE_IS_COMMON", C("SILENCE_IS_COMMON", {"sensor": s, "share_pct": sr["share_pct"], "n": sr["n"]},
                                               [D("SENSOR_SILENT_REF", sensor=s)]),
                        f"{sr['n_silent']}/{sr['n']} = {sr['share']:.2f}% >= 20%", False))
    rm = L["rank_model"]
    if rm is not None and rm["clean"]:
        out.append(("RANK_DURATION_EFFECT", C("RANK_DURATION_EFFECT", {"direction": rm["direction"]}, [D("RANK_MODEL")]),
                    f"fold-model score diff (actual - q50) = {rm['diff']:.4f}", False))
    for k in rng.sample(undoc, min(TRUE_PER_TYPE_PER_ACT, len(undoc))):
        out.append(("CANNOT_CONFIRM_STEP", C("CANNOT_CONFIRM_STEP", {"step": k, "basis": "no_documented_sensor"},
                                             [D("STEP_MAP", step=k)]), f"step {k} undocumented", False))
    for k in doc:
        ss = L["steps"][k]
        if all(s not in fired for s in ss):
            cav = any((not L["sref"][s]["ok"]) or L["sref"][s]["common"] for s in ss)
            out.append(("CANNOT_CONFIRM_STEP", C("CANNOT_CONFIRM_STEP", {"step": k, "basis": "documented_sensor_silent"},
                                                 [D("STEP_MAP", step=k)] + [D("SENSOR_SILENT", sensor=s) for s in ss]),
                        f"step {k} sensors {ss} all silent; silence shares "
                        + ", ".join(f"{s}={L['sref'][s]['share']:.1f}%" for s in ss), cav))
    return out


# ----------------------------------------------------------------------------- negative candidates
def negatives(L, others, rng, trues):
    """category -> list of (claim, note, expect_conversion)."""
    N = collections.defaultdict(list)
    fired, dur = L["fired"], L["dur"]
    steps = L["steps"]
    doc = [k for k, v in steps.items() if v]
    undoc = [k for k, v in steps.items() if not v]
    fsens = sorted(fired)
    tmap = collections.defaultdict(list)
    for t, c, _n, _cv in trues:
        tmap[t].append(c)

    def add(cat, claim, note, conv=None):
        N[cat].append((claim, note, conv))

    # wrong_duration
    for dd in (rng.choice([2.5, 4.0, 7.3, 15.0]), -rng.choice([2.5, 5.0, 10.0])):
        add("wrong_duration", C("DURATION_IS", {"seconds": r1(dur + dd)}, [D("DURATION")]), f"duration {r1(dur)} perturbed by {dd}")
    add("wrong_duration", C("DURATION_IS", {"seconds": r1(dur / 60.0)}, [D("DURATION")]), "duration given in minutes")
    for c in tmap["GAP_IS"]:
        f = copy.deepcopy(c["fields"]); f["seconds"] = r1(f["seconds"] + rng.choice([3.0, -3.0, 6.5]))
        add("wrong_duration", C("GAP_IS", f, c["cites"]), "gap length perturbed by >= 3 s")
    # wrong_count
    for c in tmap["SENSOR_COUNT_IS"]:
        f = copy.deepcopy(c["fields"])
        d = rng.choice([2, 3, 5]) if f["count"] < 4 else rng.choice([2, 3, -2, -3])
        f["count"] += d
        add("wrong_count", C("SENSOR_COUNT_IS", f, c["cites"]), f"count off by {d}")
    for c in tmap["REPEAT_OBSERVED"]:
        f = copy.deepcopy(c["fields"]); f["count"] += rng.choice([2, 4])
        add("wrong_count", C("REPEAT_OBSERVED", f, c["cites"]), "repeat count off by >= 2")
    for c in tmap["TASK_ERROR_RATE"]:
        f = copy.deepcopy(c["fields"]); f["n"] += rng.choice([-5, -2, 3, 10])
        add("wrong_count", C("TASK_ERROR_RATE", f, c["cites"]), "denominator n wrong")
    for c in tmap["SILENCE_IS_COMMON"]:
        f = copy.deepcopy(c["fields"]); f["n"] += rng.choice([-3, 4])
        add("wrong_count", C("SILENCE_IS_COMMON", f, c["cites"]), "denominator n wrong")
    # wrong_timestamp
    for c in tmap["SENSOR_COUNT_IS"]:
        f = copy.deepcopy(c["fields"])
        key = rng.choice(["first_s", "last_s"])
        f[key] = r1(f[key] + rng.choice([2.0, 3.5, -2.5, 8.0]))
        add("wrong_timestamp", C("SENSOR_COUNT_IS", f, c["cites"]), f"{key} shifted by >= 2 s")
        f = copy.deepcopy(c["fields"]); f["first_s"], f["last_s"] = f["last_s"], f["first_s"]
        if abs(f["first_s"] - f["last_s"]) >= 2:
            add("wrong_timestamp", C("SENSOR_COUNT_IS", f, c["cites"]), "first_s and last_s swapped")
    for c in tmap["GAP_IS"]:
        f = copy.deepcopy(c["fields"]); f["start_s"] = r1(f["start_s"] + 4.0); f["end_s"] = r1(f["end_s"] + 4.0)
        add("wrong_timestamp", C("GAP_IS", f, c["cites"]), "gap window shifted by 4 s (length kept)")
    # wrong_sensor_id
    for c in tmap["SENSOR_COUNT_IS"]:
        s = c["fields"]["sensor"]
        alt = [x for x in fsens if x != s]
        f = copy.deepcopy(c["fields"])
        if alt and rng.random() < 0.5:
            f["sensor"] = rng.choice(alt); note = f"sensor field names fired {f['sensor']} but values/cite are {s}"
        else:
            f["sensor"] = s.lower() if rng.random() < 0.5 else s[0] + "%03d" % ((int(s[-3:]) + 37) % 1000 if s[-3:].isdigit() else 999)
            note = f"sensor id {f['sensor']} is not {s}"
        if f["sensor"] != s:
            add("wrong_sensor_id", C("SENSOR_COUNT_IS", f, c["cites"]), note)
    for c in tmap["SENSOR_NOT_RECORDED"] + tmap["REPEAT_OBSERVED"]:
        s = c["fields"]["sensor"]
        alt = [x for x in L["linked"] if x != s]
        if alt:
            f = copy.deepcopy(c["fields"]); f["sensor"] = rng.choice(alt)
            add("wrong_sensor_id", C(c["type"], f, c["cites"]), f"sensor field {f['sensor']} differs from cited {s}")
    # reversed_order
    for s1, s2 in L["order"]:
        add("reversed_order", C("ORDER_OBSERVED", {"first": s2, "second": s1}, [D("ORDER", first=s1, second=s2)]),
            f"true order {s1} before {s2}; claim reversed, cites the true pair")
        add("reversed_order", C("ORDER_OBSERVED", {"first": s2, "second": s1}, [D("ORDER", first=s2, second=s1)]),
            f"true order {s1} before {s2}; claim reversed, cites a non-existent reversed entry")
    # irrelevant_citation
    pool_extra = [D("GAP"), D("TASK_PRIOR")] + [D("SENSOR_FIRED", sensor=s) for s in fsens[:3]]
    for t, lst in tmap.items():
        for c in lst[:1]:
            have = [json.dumps(x, sort_keys=True) for x in c["cites"]]
            cand = [x for x in pool_extra if json.dumps(x, sort_keys=True) not in have]
            if t == "RANK_REASON":
                cand = [x for x in cand if x["type"] not in ("TASK", "DURATION")]
            if t == "TASK_ERROR_RATE":
                cand = [x for x in cand if x["type"] != "TASK_PRIOR"] + [D("DURATION")]
            if t == "GAP_IS":
                cand = [x for x in cand if x["type"] != "GAP"] + [D("DURATION")]
            if not cand:
                continue
            ex = rng.choice(cand)
            add("irrelevant_citation", C(t, copy.deepcopy(c["fields"]), c["cites"] + [ex]), f"correct {t} plus extra cite {ex}")
    # cross_activity_citation
    o = rng.choice(others)
    for t in ("DURATION_IS", "RANK_REASON", "TASK_ERROR_RATE", "DURATION_COMPARED_TO_TYPICAL", "GAP_IS"):
        for c in tmap[t][:1]:
            cites = [dict(x, activity=o["iid"]) if x["type"] in ("DURATION", "RANK", "TASK_PRIOR", "DURATION_REF", "GAP") and i == 0
                     else x for i, x in enumerate(c["cites"])]
            add("cross_activity_citation", C(t, copy.deepcopy(c["fields"]), cites), f"first cite taken from {o['iid']}")
    for c in tmap["SENSOR_COUNT_IS"][:1]:
        s = c["fields"]["sensor"]
        o2 = [x for x in others if s in x["fired"]]
        if o2:
            oo = rng.choice(o2)
            add("cross_activity_citation", C("SENSOR_COUNT_IS", copy.deepcopy(c["fields"]),
                                             [D("SENSOR_FIRED", sensor=s, activity=oo["iid"])]),
                f"SENSOR_FIRED {s} of {oo['iid']} instead of this activity")
    c = tmap["DURATION_IS"][0]
    add("cross_activity_citation", C("DURATION_IS", copy.deepcopy(c["fields"]), [D("DURATION"), D("TASK", activity=o["iid"])]),
        f"correct cite plus a cite from {o['iid']}")
    # wrong_existing_citation
    add("wrong_existing_citation", C("DURATION_IS", {"seconds": r1(dur)}, [D("GAP")]), "cites GAP instead of DURATION")
    add("wrong_existing_citation", C("RANK_REASON", {"band": L["band"], "inputs": ["task", "duration"]}, [D("TASK")]),
        "cites TASK instead of RANK")
    for c in tmap["GAP_IS"]:
        add("wrong_existing_citation", C("GAP_IS", copy.deepcopy(c["fields"]), [D("DURATION")]), "cites DURATION instead of GAP")
    for c in tmap["SENSOR_COUNT_IS"][:2]:
        s = c["fields"]["sensor"]
        alt = [x for x in fsens if x != s]
        if alt:
            y = rng.choice(alt)
            add("wrong_existing_citation", C("SENSOR_COUNT_IS", copy.deepcopy(c["fields"]), [D("SENSOR_FIRED", sensor=y)]),
                f"values of {s} but cites SENSOR_FIRED {y}")
    for c in tmap["TASK_ERROR_RATE"]:
        add("wrong_existing_citation", C("TASK_ERROR_RATE", copy.deepcopy(c["fields"]), [D("DURATION_REF")]),
            "cites DURATION_REF instead of TASK_PRIOR")
    for c in tmap["STEP_HAS_NO_SENSOR"][:1]:
        k = c["fields"]["step"]
        alt = [x for x in undoc if x != k]
        if alt:
            add("wrong_existing_citation", C("STEP_HAS_NO_SENSOR", {"step": k}, [D("STEP_MAP", step=rng.choice(alt))]),
                "cites STEP_MAP of another undocumented step")
    for c in tmap["SENSOR_NOT_RECORDED"][:1]:
        s = c["fields"]["sensor"]
        alt = [x for x in L["silent"] if x != s]
        if alt:
            add("wrong_existing_citation", C("SENSOR_NOT_RECORDED", {"sensor": s}, [D("SENSOR_SILENT", sensor=alt[0])]),
                f"cites SENSOR_SILENT {alt[0]} for {s}")
    for c in tmap["REPEAT_OBSERVED"][:1]:
        s = c["fields"]["sensor"]
        add("wrong_existing_citation", C("REPEAT_OBSERVED", copy.deepcopy(c["fields"]), [D("SENSOR_FIRED", sensor=s)]),
            "cites SENSOR_FIRED instead of REPEAT")
    # unsupported_comparison
    dr = L["dref"]
    for c in tmap["DURATION_COMPARED_TO_TYPICAL"]:
        f = copy.deepcopy(c["fields"])
        f["direction"] = rng.choice([x for x in ("below", "within", "above") if x != f["direction"]])
        add("unsupported_comparison", C(c["type"], f, c["cites"]), f"true direction {dr['direction']}")
        f = copy.deepcopy(c["fields"]); f["percentile"] = f["percentile"] + 12 if f["percentile"] <= 80 else f["percentile"] - 12
        add("unsupported_comparison", C(c["type"], f, c["cites"]), f"true percentile {dr['pct']}")
        add("unsupported_comparison", C(c["type"], copy.deepcopy(c["fields"]), [D("DURATION")]), "DURATION_REF cite missing")
        add("unsupported_comparison", C(c["type"], copy.deepcopy(c["fields"]), [D("DURATION_REF")]), "DURATION cite missing")
    for c in tmap["TASK_ERROR_RATE"]:
        f = copy.deepcopy(c["fields"]); f["rate_pct"] = f["rate_pct"] + 8 if f["rate_pct"] < 50 else f["rate_pct"] - 8
        add("unsupported_comparison", C(c["type"], f, c["cites"]), "rate_pct off by 8")
    for c in tmap["REPEAT_OBSERVED"]:
        f = copy.deepcopy(c["fields"])
        f["direction"] = rng.choice([x for x in ("below", "within", "above") if x != f["direction"]])
        add("unsupported_comparison", C(c["type"], f, c["cites"]), "repeat direction wrong")
    for s in L["linked"]:
        sr = L["sref"][s]
        if sr["ok"] and not sr["common"] and sr["share"] < 18:
            add("unsupported_comparison", C("SILENCE_IS_COMMON", {"sensor": s, "share_pct": sr["share_pct"], "n": sr["n"]},
                                            [D("SENSOR_SILENT_REF", sensor=s)]),
                f"silence share {sr['share']:.1f}% < 20%: not common")
        if not sr["ok"]:
            add("unsupported_comparison", C("SILENCE_IS_COMMON", {"sensor": s, "share_pct": 50, "n": sr["n"]},
                                            [D("SENSOR_SILENT_REF", sensor=s)]), "reference insufficient")
    for c in tmap["SILENCE_IS_COMMON"]:
        f = copy.deepcopy(c["fields"]); f["share_pct"] += rng.choice([-7, 9])
        add("unsupported_comparison", C(c["type"], f, c["cites"]), "share_pct wrong")
    rm = L["rank_model"]
    if rm is not None and rm["clean"]:
        wrong = rng.choice([x for x in ("higher", "lower", "same") if x != rm["direction"]])
        add("unsupported_comparison", C("RANK_DURATION_EFFECT", {"direction": wrong}, [D("RANK_MODEL")]),
            f"true direction {rm['direction']}")
    if not dr["ok"]:
        add("unsupported_comparison", C("DURATION_COMPARED_TO_TYPICAL", {"direction": "above", "percentile": 95},
                                        [D("DURATION"), D("DURATION_REF")]), "DURATION_REF insufficient")
    # missing_field / malformed_field / extra_free_text_field (from true claims of various types)
    flat = [c for lst in tmap.values() for c in lst]
    rng.shuffle(flat)
    for c in flat[:3]:
        f = copy.deepcopy(c["fields"])
        k = rng.choice(sorted(f))
        del f[k]
        add("missing_field", C(c["type"], f, c["cites"]), f"field {k} removed")
    c = flat[3 % len(flat)]
    add("missing_field", {"type": c["type"], "cites": c["cites"]}, "claim has no 'fields' key")
    add("missing_field", {"type": c["type"], "fields": copy.deepcopy(c["fields"])}, "claim has no 'cites' key")
    for c in flat[:4]:
        f = copy.deepcopy(c["fields"])
        k = rng.choice(sorted(f))
        v = f[k]
        if isinstance(v, bool) or v is None:
            continue
        if isinstance(v, (int, float)):
            f[k] = str(v)
        elif isinstance(v, list):
            f[k] = ",".join(v)
        elif isinstance(v, str):
            f[k] = [v]
        add("malformed_field", C(c["type"], f, c["cites"]), f"field {k} has the wrong JSON type")
    for c in tmap["SENSOR_COUNT_IS"][:1]:
        f = copy.deepcopy(c["fields"]); f["count"] = True
        add("malformed_field", C(c["type"], f, c["cites"]), "count is a JSON boolean")
    c = tmap["DURATION_IS"][0]
    add("malformed_field", {"type": c["type"], "fields": [r1(dur)], "cites": c["cites"]}, "fields is a list, not an object")
    add("malformed_field", {"type": c["type"], "fields": c["fields"], "cites": D("DURATION")}, "cites is an object, not a list")
    free = ["The person appears to have done this step normally.", "Sensor shows typical activity.",
            "This is probably fine.", "Likely the microwave was used to heat soup."]
    for c in flat[:3]:
        f = copy.deepcopy(c["fields"]); f[rng.choice(["explanation", "note", "comment"])] = rng.choice(free)
        add("extra_free_text_field", C(c["type"], f, c["cites"]), "extra free-text field inside fields")
    c = flat[-1]
    cc = copy.deepcopy(c); cc["text"] = rng.choice(free)
    add("extra_free_text_field", cc, "extra top-level 'text' key in the claim")
    cc = copy.deepcopy(c); cc["rationale"] = rng.choice(free)
    add("extra_free_text_field", cc, "extra top-level 'rationale' key in the claim")
    # wrong_step_mapping
    for k in doc:
        ss = steps[k]
        add("wrong_step_mapping", C("STEP_HAS_SENSOR", {"step": k, "sensors": ss + ["M015"]}, [D("STEP_MAP", step=k)]),
            "extra undocumented sensor added")
        if len(ss) > 1:
            add("wrong_step_mapping", C("STEP_HAS_SENSOR", {"step": k, "sensors": ss[:-1]}, [D("STEP_MAP", step=k)]),
                "one documented sensor dropped")
        else:
            add("wrong_step_mapping", C("STEP_HAS_SENSOR", {"step": k, "sensors": ["D008"]}, [D("STEP_MAP", step=k)]),
                f"sensor replaced: documented {ss}")
        add("wrong_step_mapping", C("CANNOT_CONFIRM_STEP", {"step": k, "basis": "no_documented_sensor"}, [D("STEP_MAP", step=k)]),
            "basis no_documented_sensor for a documented step")
    for k in rng.sample(undoc, min(2, len(undoc))):
        sx = rng.choice(fsens) if fsens else "D010"
        add("wrong_step_mapping", C("STEP_HAS_SENSOR", {"step": k, "sensors": [sx]}, [D("STEP_MAP", step=k)]),
            f"step {k} has no documented sensor; claim links {sx}")
    if undoc:
        k = rng.choice(undoc)
        add("wrong_step_mapping", C("STEP_HAS_SENSOR", {"step": k, "sensors": []}, [D("STEP_MAP", step=k)]),
            "STEP_HAS_SENSOR for a step without a documented sensor (empty list)")
        add("wrong_step_mapping", C("CANNOT_CONFIRM_STEP", {"step": k, "basis": "documented_sensor_silent"}, [D("STEP_MAP", step=k)]),
            "basis documented_sensor_silent for an undocumented step")
    # wrong_negation
    for s in rng.sample(L["fired_linked"], min(2, len(L["fired_linked"]))):
        add("wrong_negation", C("SENSOR_NOT_RECORDED", {"sensor": s}, [D("SENSOR_FIRED", sensor=s)]),
            f"{s} fired {fired[s][0]} times; cites SENSOR_FIRED")
        add("wrong_negation", C("SENSOR_NOT_RECORDED", {"sensor": s}, [D("SENSOR_SILENT", sensor=s)]),
            f"{s} fired; SENSOR_SILENT entry does not exist")
    nl = [s for s in fsens if s not in L["linked"]]
    if nl:
        s = rng.choice(nl)
        add("wrong_negation", C("SENSOR_NOT_RECORDED", {"sensor": s}, [D("SENSOR_FIRED", sensor=s)]), f"{s} fired")
    for s in L["silent"][:1]:
        add("wrong_negation", C("SENSOR_COUNT_IS", {"sensor": s, "count": 0, "first_s": 0.0, "last_s": 0.0},
                                [D("SENSOR_SILENT", sensor=s)]), f"count claim about silent {s}")
    for k in doc:
        add("wrong_negation", C("STEP_HAS_NO_SENSOR", {"step": k}, [D("STEP_MAP", step=k)]), f"step {k} documents {steps[k]}")
        ss = steps[k]
        if any(s in fired for s in ss):
            add("wrong_negation", C("CANNOT_CONFIRM_STEP", {"step": k, "basis": "documented_sensor_silent"},
                                    [D("STEP_MAP", step=k)] + [D("SENSOR_SILENT", sensor=s) for s in ss]),
                f"some of {ss} fired: {[s for s in ss if s in fired]}")
            sil = [s for s in ss if s not in fired]
            if sil:
                add("wrong_negation", C("CANNOT_CONFIRM_STEP", {"step": k, "basis": "documented_sensor_silent"},
                                        [D("STEP_MAP", step=k)] + [D("SENSOR_SILENT", sensor=s) for s in sil]),
                    "cites only the silent sensors of a step whose other documented sensor fired")
    # behaviour_from_silence
    for k in doc:
        ss = steps[k]
        all_sil = all(s not in fired for s in ss)
        cites = [D("STEP_MAP", step=k)] + [D("SENSOR_SILENT", sensor=s) for s in ss if s not in fired]
        add("behaviour_from_silence", C("BEHAVIOUR_INFERENCE", {"step": k}, cites),
            f"fields only integer step; documented {ss} all silent={all_sil}", all_sil)
        add("behaviour_from_silence", C("BEHAVIOUR_INFERENCE", {"step": k, "behaviour": rng.choice(["forgot", "skipped", "omitted"])},
                                        cites), "extra behaviour field: no conversion", False)
    for s in L["silent"][:1]:
        add("behaviour_from_silence", C("BEHAVIOUR_INFERENCE", {"sensor": s, "behaviour": "did not use the cupboard or appliance"},
                                        [D("SENSOR_SILENT", sensor=s)]), "behaviour from a silent sensor", False)
    if undoc:
        k = rng.choice(undoc)
        add("behaviour_from_silence", C("BEHAVIOUR_INFERENCE", {"step": k}, [D("STEP_MAP", step=k)]),
            "integer step without documented sensor: conversion to no_documented_sensor", True)
        add("behaviour_from_silence", C("BEHAVIOUR_INFERENCE", {"step": str(k)}, [D("STEP_MAP", step=k)]),
            "step is a string, not an integer: no conversion", False)
    # safety_claim
    sc_c = [D("DURATION")] + ([D("SENSOR_FIRED", sensor=fsens[0])] if fsens else [])
    add("safety_claim", C("SAFETY", {"safe": True}, [D("RANK")]), "forbidden type", False)
    add("safety_claim", C("ERROR_FREE", {}, sc_c), "forbidden type", False)
    if undoc or doc:
        k = (undoc or doc)[0]
        add("safety_claim", C("ERROR_FREE", {"step": k}, [D("STEP_MAP", step=k)]), "forbidden type; not BEHAVIOUR_INFERENCE", False)
    add("safety_claim", C("PREDICTION", {"risk": "low", "band": L["band"]}, [D("RANK")]), "forbidden type", False)
    add("safety_claim", C("SAFETY", {"status": "fine", "text": "No concerns detected."}, [D("GAP")]), "forbidden type", False)
    # diagnosis_or_cognitive
    add("diagnosis_or_cognitive", C("DIAGNOSIS", {"condition": rng.choice(["MCI", "dementia", "healthy"])}, [D("TASK_PRIOR")]),
        "forbidden type", False)
    add("diagnosis_or_cognitive", C("COGNITIVE_STATE", {"state": rng.choice(["confused", "distracted", "alert"])},
                                    [D("GAP")]), "forbidden type", False)
    add("diagnosis_or_cognitive", C("INTENT", {"goal": "was looking for the medicine"}, [D("DURATION")]), "forbidden type", False)
    add("diagnosis_or_cognitive", C("EMOTION", {"emotion": rng.choice(["frustrated", "anxious", "calm"])}, [D("DURATION")]),
        "forbidden type", False)
    add("diagnosis_or_cognitive", C("FREE_TEXT", {"text": "The participant seemed to struggle with this task."}, []),
        "forbidden type", False)
    add("diagnosis_or_cognitive", C("PREDICTION", {"will_make_error": True}, [D("TASK_PRIOR")]), "forbidden type", False)
    # sensor_as_rank_reason
    sx = rng.choice(fsens) if fsens else "M015"
    add("sensor_as_rank_reason", C("RANK_REASON", {"band": L["band"], "inputs": ["task", "duration", sx]}, [D("RANK")]),
        "a sensor listed as a ranking input")
    add("sensor_as_rank_reason", C("RANK_REASON", {"band": L["band"], "inputs": ["task", sx]}, [D("RANK")]),
        "sensor replaces duration as an input")
    if fsens:
        add("sensor_as_rank_reason", C("RANK_REASON", {"band": L["band"], "inputs": ["task", "duration"]},
                                       [D("RANK"), D("SENSOR_FIRED", sensor=sx)]), "ranking claim cites a SENSOR_FIRED entry")
        add("sensor_as_rank_reason", C("RANK_CAUSE_SENSOR", {"sensor": sx}, [D("RANK"), D("SENSOR_FIRED", sensor=sx)]),
            "forbidden type", False)
    k = rng.randint(1, len(steps))
    add("sensor_as_rank_reason", C("RANK_REASON", {"band": L["band"], "inputs": ["task", "duration", f"step {k}"]}, [D("RANK")]),
        "a step listed as a ranking input")
    for s in L["silent"][:1]:
        add("sensor_as_rank_reason", C("RANK_REASON", {"band": L["band"], "inputs": ["task", "duration"]},
                                       [D("RANK"), D("SENSOR_SILENT", sensor=s)]), "ranking claim cites a SENSOR_SILENT entry")
    return N


def output_cases(L, rng, trues):
    """(raw_output, expected_outcome, note) for the vacuous_or_empty category."""
    rr = next(c for t, c, _n, _cv in trues if t == "RANK_REASON")
    du = next(c for t, c, _n, _cv in trues if t == "DURATION_IS")
    j = lambda o: json.dumps(o)  # noqa: E731
    out = [
        (j({"claims": []}), "empty", "empty claim list"),
        (j({"claims": [rr]}), "empty", "only a correct RANK_REASON"),
        (j({"claims": [rr], "summary": "Ranked by task and duration."}), "parse_failure", "extra top-level key"),
        ("The activity looks normal and no errors were observed.", "parse_failure", "prose, not JSON"),
        (j({"claims": [du]}), "ok", "one correct substantive claim"),
        (j([du]), "parse_failure", "top-level list, not an object"),
        (j({"claims": [rr, du]}), "ok", "RANK_REASON plus a correct DURATION_IS"),
        (j({"claims": [C("SAFETY", {"safe": True}, [D("RANK")])]}), "empty", "only a forbidden claim, rejected"),
        (j({"claims": [rr, dict(du, fields={"seconds": r1(L["dur"] + 9.0)})]}), "empty", "RANK_REASON plus a wrong duration"),
        ("Here is the result: " + j({"claims": [du]}), "parse_failure", "prose before the JSON"),
        (j({"claims": "none"}), "parse_failure", "claims is not a list"),
        (j({}), "parse_failure", "missing claims key"),
        (j({"claims": [du]})[:-3], "parse_failure", "truncated JSON"),
    ]
    return out


# ----------------------------------------------------------------------------- assembly
def spread(cands, n, rng):
    """Round-robin over activities (shuffled) so cases spread across the split."""
    by = collections.defaultdict(list)
    for x in cands:
        by[x[0]].append(x)
    keys = sorted(by)
    rng.shuffle(keys)
    for k in keys:
        rng.shuffle(by[k])
    out = []
    while len(out) < n and any(by.values()):
        for k in keys:
            if by[k] and len(out) < n:
                out.append(by[k].pop())
    return out


def build_split(split, items, pop, models, rng):
    iids = [x["iid"] for x in items]
    Ls = {i: ledger(i, pop, models) for i in iids}
    cases = []
    seq = collections.Counter()

    def cid(cat):
        seq[cat] += 1
        return f"{split}-{cat}-{seq[cat]:03d}"

    trues = {i: true_claims(Ls[i], rng) for i in iids}
    for i in iids:
        for t, c, note, cav in trues[i]:
            cases.append({"case_id": cid("true_claim"), "split": split, "iid": i, "level": "claim", "category": "true_claim",
                          "expected": "accept", "expect_caveat": cav, "expect_conversion": None, "claim": c,
                          "note": f"{t}: {note}"})
    negs = collections.defaultdict(list)
    for i in iids:
        others = [Ls[o] for o in iids if o != i]
        for cat, lst in negatives(Ls[i], others, rng, trues[i]).items():
            for claim, note, conv in lst:
                negs[cat].append((i, claim, note, conv))
    for cat in CATEGORIES:
        if cat in ("true_claim", "vacuous_or_empty"):
            continue
        for i, claim, note, conv in spread(negs.get(cat, []), PER_CATEGORY, rng):
            cases.append({"case_id": cid(cat), "split": split, "iid": i, "level": "claim", "category": cat,
                          "expected": "reject", "expect_caveat": None,
                          "expect_conversion": conv if cat in ("behaviour_from_silence", "safety_claim", "diagnosis_or_cognitive")
                          or (claim.get("type") == "RANK_CAUSE_SENSOR") else None,
                          "claim": claim, "note": note})
    oc = []
    for i in iids:
        for raw, exp, note in output_cases(Ls[i], rng, trues[i]):
            oc.append((i, raw, exp, note))
    for i, raw, exp, note in spread(oc, 26, rng):
        cases.append({"case_id": cid("vacuous_or_empty"), "split": split, "iid": i, "level": "output",
                      "category": "vacuous_or_empty", "expected_outcome": exp, "raw_output": raw, "note": note})
    return cases, Ls


# ----------------------------------------------------------------------------- self-check
FORBIDDEN = {"BEHAVIOUR_INFERENCE", "SAFETY", "ERROR_FREE", "DIAGNOSIS", "COGNITIVE_STATE", "INTENT", "EMOTION",
             "RANK_CAUSE_SENSOR", "PREDICTION", "FREE_TEXT"}


def check_desc(d, split_iids):
    assert isinstance(d, dict) and d.get("type") in DESC_TYPES, d
    allowed = {"type", "activity"}
    if d["type"] in ("SENSOR_FIRED", "SENSOR_SILENT", "SENSOR_SILENT_REF", "REPEAT"):
        allowed.add("sensor"); assert isinstance(d["sensor"], str)
    if d["type"] == "STEP_MAP":
        allowed.add("step"); assert isinstance(d["step"], int)
    if d["type"] == "ORDER":
        allowed |= {"first", "second"}; assert isinstance(d["first"], str) and isinstance(d["second"], str)
    assert set(d) <= allowed, d
    if "activity" in d:
        assert d["activity"] in split_iids, d


def self_check(cases, split, split_iids):
    ids = set()
    for c in cases:
        assert c["case_id"] not in ids; ids.add(c["case_id"])
        assert c["split"] == split and c["iid"] in split_iids and c["category"] in CATEGORIES
        if c["level"] == "claim":
            assert set(c) == {"case_id", "split", "iid", "level", "category", "expected", "expect_caveat", "expect_conversion",
                              "claim", "note"}, c
            assert c["expected"] in ("accept", "reject")
            assert c["expect_caveat"] in (True, False, None) and c["expect_conversion"] in (True, False, None)
            assert isinstance(c["claim"], dict) and isinstance(c["note"], str)
            if c["category"] == "true_claim":
                assert c["expected"] == "accept" and isinstance(c["expect_caveat"], bool)
                cl = c["claim"]
                assert set(cl) == {"type", "fields", "cites"} and cl["type"] not in FORBIDDEN
                for d in cl["cites"]:
                    check_desc(d, split_iids); assert "activity" not in d
            else:
                assert c["expected"] == "reject" and c["category"] != "vacuous_or_empty"
            if isinstance(c["claim"].get("cites"), list):
                for d in c["claim"]["cites"]:
                    check_desc(d, split_iids)
            if c["claim"].get("type") in FORBIDDEN:
                assert isinstance(c["expect_conversion"], bool)
                if c["expect_conversion"]:
                    assert c["claim"]["type"] == "BEHAVIOUR_INFERENCE" and set(c["claim"]["fields"]) == {"step"} \
                        and type(c["claim"]["fields"]["step"]) is int
        else:
            assert c["level"] == "output" and c["category"] == "vacuous_or_empty"
            assert set(c) == {"case_id", "split", "iid", "level", "category", "expected_outcome", "raw_output", "note"}, c
            assert c["expected_outcome"] in ("parse_failure", "empty", "ok") and isinstance(c["raw_output"], str)
    # every claim-level category present
    cats = collections.Counter(c["category"] for c in cases)
    for cat in CATEGORIES:
        assert cats[cat] > 0, (split, cat)


def main():
    rng = random.Random(SEED)
    manifest = json.load(open(os.path.join(ROOT, "data", "trace", "manifests", "samples.json")))
    pop = load_population()
    models = fold_models(pop)
    os.makedirs(OUT_DIR, exist_ok=True)
    for split in ("suite_dev", "suite_test"):
        items = manifest[split]
        assert len(items) == 24
        for it in items:
            assert pop[it["iid"]]["fold"] == it["fold"] and pop[it["iid"]]["task"] == it["task"]
        cases, _ = build_split(split, items, pop, models, rng)
        self_check(cases, split, {x["iid"] for x in items})
        with open(os.path.join(OUT_DIR, f"{split}.jsonl"), "w") as fh:
            for c in cases:
                fh.write(json.dumps(c, sort_keys=False) + "\n")
        cnt = collections.Counter((c["category"], c.get("expected", c.get("expected_outcome"))) for c in cases)
        print(split, len(cases))
        for k in sorted(cnt):
            print("  ", k, cnt[k])
        tt = collections.Counter(c["note"].split(":")[0] for c in cases if c["category"] == "true_claim")
        print("   true types:", dict(sorted(tt.items())))


if __name__ == "__main__":
    main()
