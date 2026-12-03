#!/usr/bin/env python3
"""Phase 0: provisional participant-level split (created BEFORE any raw record is printed).

Unit of splitting = a person. Two ID spaces are linked first:
  * cognitive_assessment (Zenodo 15717153, IDs 001-400)  -> canonical person ID "CA###"
  * cognitive_errors     (Zenodo 15716889, IDs P001-P388) -> linked to a CA ID by exact
    (time, sensor, message) event matching, because the two releases re-use the same
    recording sessions under different IDs (see docs/data-audit.md).
  * adl (Zenodo 15712834, p01-p59) has no event overlap with either and is its own ID
    space; persons there cannot be linked, so they are split independently.

Assignment: fixed seed, stratified shuffle. CA persons stratified by diagnosis code
(diagnosis.txt); ADL persons stratified by which sub-dataset they appear in
(adl_noerror vs adl_error, which have disjoint participants). 70% dev / 30% holdout.

Output:
  data/splits/linkage_cognitive_errors_to_assessment.csv
  data/splits/split_v0.csv   (dataset, source_id, person_id, split)

Usage: python3 -I scripts/make_split.py <repo_root>
"""
import collections
import csv
import os
import random
import re
import sys

SEED = 20261202
DEV_FRAC = 0.70

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
EX = os.path.join(ROOT, "data", "extracted")
CE = os.path.join(EX, "zenodo_15716889/cognitive_errors/cognitive_errors/RawData")
CA = os.path.join(EX, "zenodo_15717153/cognitive_assessment/cognitive_assessment/data")
CA_DIAG = os.path.join(EX, "zenodo_15717153/cognitive_assessment/cognitive_assessment/documents/diagnosis.txt")
ADL = {"adl_noerror": os.path.join(EX, "zenodo_15712834/adl_noerror/adl_noerror"),
       "adl_error": os.path.join(EX, "zenodo_15712834/adl_error/adl_error")}
OUT = os.path.join(ROOT, "data", "splits")

EVENT = re.compile(r"(\d{1,2}:\d{2}:\d{2}(?:\.\d+)?)[\s,]+([A-Za-z]+\d+[A-Za-z0-9_-]*)[\s,]+(\S+)")


def event_keys(path):
    keys = set()
    with open(path, errors="replace") as f:
        for line in f:
            for m in EVENT.finditer(line):
                keys.add(m.groups())
    return keys


def link_ce_to_ca():
    ca = {f[:-4]: event_keys(os.path.join(CA, f)) for f in sorted(os.listdir(CA)) if f.endswith(".txt")}
    index = collections.defaultdict(set)
    for k, s in ca.items():
        for h in s:
            index[h].add(k)
    rows = []
    for f in sorted(os.listdir(CE)):
        if not re.fullmatch(r"P\d+\.txt", f):
            continue
        k = f[:-4]
        s = event_keys(os.path.join(CE, f))
        c = collections.Counter(x for h in s for x in index.get(h, ())).most_common(2)
        best, n = c[0] if c else (None, 0)
        frac = n / len(s) if s else 0.0
        second = c[1][1] / len(s) if len(c) > 1 and s else 0.0
        cov = len(s & ca[best]) / len(ca[best]) if best and ca[best] else 0.0
        rows.append({"ce_id": k, "ca_id": best if frac > 0.5 else "",
                     "ce_events_in_ca": round(frac, 4), "ca_events_in_ce": round(cov, 4),
                     "second_best_frac": round(second, 4)})
    return rows


def read_diagnosis():
    diag = {}
    with open(CA_DIAG) as f:
        for line in f:
            p = line.split()
            if len(p) == 2 and p[0].isdigit() and p[1].isdigit():
                diag[p[0].zfill(3)] = int(p[1])
    return diag


def stratified(ids_by_stratum, rng):
    out = {}
    for stratum in sorted(ids_by_stratum):
        ids = sorted(ids_by_stratum[stratum])
        rng.shuffle(ids)
        n_dev = round(len(ids) * DEV_FRAC)
        for i, pid in enumerate(ids):
            out[pid] = "dev" if i < n_dev else "holdout"
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(SEED)

    link = link_ce_to_ca()
    with open(os.path.join(OUT, "linkage_cognitive_errors_to_assessment.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(link[0]))
        w.writeheader()
        w.writerows(link)

    diag = read_diagnosis()
    ca_ids = sorted(f[:-4] for f in os.listdir(CA) if f.endswith(".txt"))
    strata = collections.defaultdict(list)
    for i in ca_ids:
        strata[diag.get(i, -1)].append("CA" + i)
    ca_split = stratified(strata, rng)

    adl_strata = collections.defaultdict(set)
    adl_files = {}
    for name, d in ADL.items():
        for fn in os.listdir(d):
            pid = fn.split(".")[0]
            adl_strata[name].add("ADL" + pid)
            adl_files.setdefault(pid, name)
    adl_split = stratified({k: list(v) for k, v in adl_strata.items()}, rng)

    rows = []
    for i in ca_ids:
        rows.append(("cognitive_assessment_15717153", i, "CA" + i, ca_split["CA" + i]))
    for r in link:
        pid = "CA" + r["ca_id"] if r["ca_id"] else "CE" + r["ce_id"]
        split = ca_split.get(pid, "holdout")  # unlinked -> holdout (conservative)
        rows.append(("cognitive_errors_15716889", r["ce_id"], pid, split))
    for pid in sorted(adl_files):
        rows.append(("adl_15712834", pid, "ADL" + pid, adl_split["ADL" + pid]))

    with open(os.path.join(OUT, "split_v0.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "source_id", "person_id", "split"])
        w.writerows(rows)

    c = collections.Counter((r[0], r[3]) for r in rows)
    print(f"seed={SEED} dev_frac={DEV_FRAC}")
    for k in sorted(c):
        print(k, c[k])
    print("unlinked CE ids:", [r["ce_id"] for r in link if not r["ca_id"]])


if __name__ == "__main__":
    main()
