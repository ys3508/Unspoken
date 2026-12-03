"""Participant-disjoint TRACE samples (amendment 6, 6.8), fixed by seed and written once.

Groups: participants permuted with seed 20261203 and cut into evaluation / pilot / suite_dev / suite_test.
Labels are used only to stratify; they are never sent to an LLM in E1-E3.
"""
from __future__ import annotations

import hashlib
import json
import os

import numpy as np

from trace_engine import config as C
from trace_engine import data as D


def person_groups(acts: dict) -> dict:
    persons = sorted({a.person for a in acts.values()})
    perm = np.random.default_rng(C.SEED).permutation(len(persons))
    shuffled = [persons[i] for i in perm]
    out, start = {}, 0
    for k, (name, share) in enumerate(C.GROUP_SHARES):
        end = len(shuffled) if k == len(C.GROUP_SHARES) - 1 else start + round(share * len(shuffled))
        for p in shuffled[start:end]:
            out[p] = name
        start = end
    return out


def _pick(rng, pool, n):
    pool = sorted(pool, key=lambda a: a.iid)
    if n >= len(pool):
        return pool
    return [pool[i] for i in sorted(rng.choice(len(pool), n, replace=False))]


def build() -> dict:
    acts = D.activities()
    grp = person_groups(acts)
    by = {g: [a for a in acts.values() if grp[a.person] == g] for g, _ in C.GROUP_SHARES}
    rng = np.random.default_rng(C.SEED + 1)
    shortfall = []

    # pilot: 20, stratified by task (3 for the first four tasks in seeded order, 2 for the rest)
    order = [int(t) for t in rng.permutation(np.arange(1, 9))]
    pilot = []
    for i, t in enumerate(order):
        n = 3 if i < 4 else 2
        got = _pick(rng, [a for a in by["pilot"] if a.task == t], n)
        if len(got) < n:
            shortfall.append(f"pilot task {t}: {len(got)} of {n}")
        pilot += got

    # evaluation: 25 per task, up to 12 positives
    evaluation = []
    for t in range(1, 9):
        pos = [a for a in by["evaluation"] if a.task == t and a.label == "positive"]
        neg = [a for a in by["evaluation"] if a.task == t and a.label == "negative"]
        npos = min(C.EVAL_MAX_POS_PER_TASK, len(pos))
        if npos < C.EVAL_MAX_POS_PER_TASK:
            shortfall.append(f"evaluation task {t}: {npos} positives of {C.EVAL_MAX_POS_PER_TASK} (all available)")
        got = _pick(rng, pos, npos) + _pick(rng, neg, C.EVAL_PER_TASK - npos)
        if len(got) < C.EVAL_PER_TASK:
            shortfall.append(f"evaluation task {t}: {len(got)} of {C.EVAL_PER_TASK}")
        evaluation += got

    # audit: 3 per task from evaluation, >=1 positive and >=1 negative where available
    audit = []
    for t in range(1, 9):
        pos = [a for a in evaluation if a.task == t and a.label == "positive"]
        neg = [a for a in evaluation if a.task == t and a.label == "negative"]
        two_pos = bool(rng.integers(0, 2))
        npos = min(len(pos), 2 if two_pos else 1)
        got = _pick(rng, pos, npos)
        got += _pick(rng, neg, C.AUDIT_PER_TASK - len(got))
        if len(got) < C.AUDIT_PER_TASK:
            got += _pick(rng, [a for a in pos if a not in got], C.AUDIT_PER_TASK - len(got))
        audit += got

    suites = {}
    for g in ("suite_dev", "suite_test"):
        suites[g] = []
        for t in range(1, 9):
            got = _pick(rng, [a for a in by[g] if a.task == t], C.SUITE_PER_TASK)
            if len(got) < C.SUITE_PER_TASK:
                shortfall.append(f"{g} task {t}: {len(got)} of {C.SUITE_PER_TASK}")
            suites[g] += got

    def rows(lst):
        return [{"iid": a.iid, "task": a.task, "label": a.label, "fold": a.fold} for a in lst]

    man = {"version": C.VERSION, "seed": C.SEED, "status": "exploratory, post-holdout, development data only",
           "group_persons": {g: sorted(p for p, x in grp.items() if x == g) for g, _ in C.GROUP_SHARES},
           "pilot": rows(pilot), "evaluation": rows(evaluation), "audit": rows(audit),
           "suite_dev": rows(suites["suite_dev"]), "suite_test": rows(suites["suite_test"]), "shortfall": shortfall}
    check_disjoint(man)
    return man


def check_disjoint(man: dict) -> None:
    pers = {}
    acts = D.activities()
    for key in ("pilot", "evaluation", "suite_dev", "suite_test"):
        pers[key] = {acts[r["iid"]].person for r in man[key]}
    keys = list(pers)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            assert not (pers[keys[i]] & pers[keys[j]]), f"participant overlap {keys[i]} / {keys[j]}"
    assert {r["iid"] for r in man["audit"]} <= {r["iid"] for r in man["evaluation"]}


PATH = os.path.join(C.MANIFESTS, "samples.json")


def write(force: bool = False) -> dict:
    if os.path.exists(PATH) and not force:
        raise SystemExit(f"{PATH} exists: manifests are frozen; refusing to overwrite")
    man = build()
    os.makedirs(C.MANIFESTS, exist_ok=True)
    with open(PATH, "w") as fh:
        json.dump(man, fh, indent=1)
    return man


def load() -> dict:
    return json.load(open(PATH))


def sha256(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()
