#!/usr/bin/env python3
"""Phase 2d Part A step 1 - oracle validity audit of the step annotations (tasks 1-8, development only).

Reads raw CE files of development persons only (split checked per person), recomputes activity bounds
exactly as unspoken_data, and records every step token "<task>.<step>" attached to an event.
"""
from __future__ import annotations

import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unspoken_data as U  # noqa: E402

STEPTOK = re.compile(r"^(\d+)\.(\d+)$")
OUT = os.path.join(U.ROOT, "data", "phase2d")
DOC_STEPS = {1: 10, 2: 3, 3: 8, 4: 8, 5: 6, 6: 6, 7: 9, 8: 3}


def parse_steps(path):
    """Per raw line: (t, sensor, msg, [(task, step)], tokens)."""
    out = []
    for line in open(path, errors="replace"):
        p = line.split()
        if len(p) < 4:
            continue
        try:
            h, mi, s = p[1].split(":")
            t = int(h) * 3600 + int(mi) * 60 + float(s)
        except ValueError:
            continue
        toks = [x for a in p[4:] for x in a.split(",") if x]
        numeric = U.NUM.match(p[3]) is not None
        st = []
        if not numeric:
            for x in toks:
                m = STEPTOK.match(x)
                if m:
                    st.append((int(m.group(1)), int(m.group(2))))
        out.append((t, p[2], p[3], st, toks))
    return out


def dev_step_records():
    """iid -> list of (t_rel, sensor, msg, task, step) for step tokens inside the activity bounds."""
    split, _ = U.load_split()
    pf = U.person_files()
    insts = {a.iid: a for a in U.load_instances("dev")}
    rec = {}
    for person, ce in sorted(pf.items()):
        if split.get(person) != "dev":
            continue
        lines = parse_steps(os.path.join(U.CE_RAW, ce + ".txt"))
        # activity bounds identical to unspoken_data (first start, last end)
        bounds = {}
        for i, (t, sensor, msg, st, toks) in enumerate(lines):
            for x in toks:
                m = U.ACT.match(x)
                if m and 1 <= int(m.group(1)) <= 8:
                    b = bounds.setdefault(int(m.group(1)), [None, None])
                    if m.group(2).lower() == "start" and b[0] is None:
                        b[0] = i
                    elif m.group(2).lower() == "end":
                        b[1] = i
        for task in range(1, 9):
            iid = f"{person}-t{task}"
            if iid not in insts or task not in bounds:
                continue
            b0, b1 = bounds[task]
            t0 = lines[b0][0]
            rows = []
            for i in range(len(lines)):
                t, sensor, msg, st, _ = lines[i]
                for tk, sp in st:
                    rows.append((t - t0, sensor, msg, tk, sp, b0 <= i <= b1))
            rec[iid] = rows
    return insts, rec


def main():
    os.makedirs(OUT, exist_ok=True)
    insts, rec = dev_step_records()
    res = {"n_instances": len(insts)}
    by = collections.defaultdict(lambda: collections.Counter())
    cov = collections.Counter()
    labelled_share, off_label, nonamb_label, other_task, outside = [], 0, 0, collections.Counter(), collections.Counter()
    step_presence = collections.defaultdict(lambda: {"negative": collections.Counter(), "positive": collections.Counter()})
    n_lab = collections.Counter()
    gap_after_end = []
    for iid, a in insts.items():
        lab, _, _ = U.classify(a, "primary", "primary")
        rows = [r for r in rec.get(iid, []) if r[5] and r[3] == a.task]
        allin = [r for r in rec.get(iid, []) if r[5]]
        if lab in ("positive", "negative"):
            n_lab[lab] += 1
            for sp in {r[4] for r in rows}:
                step_presence[a.task][lab][sp] += 1
        cov["with_any_own_step"] += bool(rows)
        for r in allin:
            if r[3] != a.task:
                other_task[(a.task, r[3])] += 1
            if not U.is_ambient(r[1]):
                nonamb_label += 1
            if r[2] in ("OFF", "CLOSE", "PRESENT"):
                off_label += 1
        for r in rows:
            by[a.task][r[4]] += 1
    res["coverage_instances_with_own_task_step"] = cov["with_any_own_step"] / len(insts)
    res["labels_on_non_ambient_events"] = nonamb_label
    res["labels_on_OFF_CLOSE_PRESENT_events"] = off_label
    res["labels_of_other_task_inside_bounds"] = {f"{a}<-{b}": n for (a, b), n in other_task.most_common(20)}
    res["step_ids_per_task"] = {tk: dict(sorted(c.items())) for tk, c in by.items()}
    res["undocumented_step_ids"] = {tk: [s for s in c if s > DOC_STEPS[tk] or s < 1] for tk, c in by.items()}
    # outcome leakage screen: share of error-free vs error-positive activities containing each step id
    leak = {}
    for tk in range(1, 9):
        nneg = sum(1 for iid, a in insts.items() if a.task == tk and U.classify(a, "primary", "primary")[0] == "negative")
        npos = sum(1 for iid, a in insts.items() if a.task == tk and U.classify(a, "primary", "primary")[0] == "positive")
        rows = {}
        for sp in sorted(set(step_presence[tk]["negative"]) | set(step_presence[tk]["positive"])):
            rows[sp] = {"error_free_share": step_presence[tk]["negative"][sp] / max(nneg, 1),
                        "error_positive_share": step_presence[tk]["positive"][sp] / max(npos, 1)}
        leak[tk] = {"n_error_free": nneg, "n_error_positive": npos, "steps": rows}
    res["step_presence_by_label"] = leak
    json.dump(res, open(os.path.join(OUT, "oracle_audit.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "step_presence_by_label"}, indent=1)[:4000])
    for tk, v in leak.items():
        print(tk, v["n_error_free"], v["n_error_positive"], {s: (round(x["error_free_share"], 2), round(x["error_positive_share"], 2)) for s, x in v["steps"].items()})


if __name__ == "__main__":
    main()
