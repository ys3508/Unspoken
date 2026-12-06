#!/usr/bin/env python3
"""Phase 1, Step 1 + Step 2: answers to docs/open-questions.md (counts) and exposure/quarantine.

Rules: record-level contents are emitted only for DEV participants; everything else is
aggregate. No model is trained. No API is called here.

Usage: python3 -I scripts/phase1_open_questions.py <repo_root>
Outputs:
  data/splits/quarantine_v0.csv
  data/phase1/open_questions_results.json
  data/phase1/dev_error_examples.txt
"""
import collections
import csv
import json
import math
import os
import random
import re
import statistics
import sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
EX = f"{ROOT}/data/extracted"
CE_ROOT = f"{EX}/zenodo_15716889/cognitive_errors/cognitive_errors"
CE_RAW = f"{CE_ROOT}/RawData"
CE_IND = f"{CE_ROOT}/Data_IndividualActivities"
CA_ROOT = f"{EX}/zenodo_15717153/cognitive_assessment/cognitive_assessment"
OUT = f"{ROOT}/data/phase1"
SEED = 20261202

FOLDER = {1: "sweep", 2: "meds", 3: "card", 4: "dvd", 5: "plants", 6: "phone", 7: "cook", 8: "outfit"}
TASK_NAMES = {1: "Sweep & dust", 2: "Fill medication dispenser", 3: "Birthday card + check",
              4: "Find DVD, watch news clip", 5: "Water plants", 6: "Answer phone (questions on clip)",
              7: "Prepare cup of soup (microwave)", 8: "Pick interview outfit"}
DIAG = {1: "dementia", 2: "MCI", 3: "middle age 45-59", 4: "young-old 60-74", 5: "old-old 75+",
        6: "other medical", 7: "watch/at risk", 8: "younger adult", 9: "younger adult, ESL",
        10: "diagnosis not available"}
AMBIENT_PREFIX = ("M", "MA", "D", "I", "SS", "A", "P", "T", "LS", "L", "LL", "F", "R")
ACT = re.compile(r"^(\d+)-(start|end|incomplete)$", re.I)
STEP = re.compile(r"^(\d+)\.(\d+)$")
ERR = re.compile(r"error[- ]?(\d+)\s*\((time|sensors?)\)", re.I)

R = {}

# ----------------------------------------------------------------------------- Step 2 exposure
# Exact displays made before split_v0 existed (Phase 0 transcript), reconstructed verbatim:
#  (a) activityscores.txt rows printed by a `grep -vnE` that showed non-matching lines
#      (rows containing '?'): IDs below. Non-blank = at least one value other than '?'.
#  (b) Data_IndividualActivities directory listings: every P???-Test* filename in
#      card/cook/dvd/meds/outfit/plants/sweep and the first 3 files of each normal/ and
#      abnormal/ folder (folder membership = a task-level label).
#  (c) two rows of cook/trainData.csv for P050 (normal-class feature rows).
SCORE_ROWS_SHOWN = [2, 3, 16, 19, 23, 36, 44, 48, 49, 55, 57, 58, 61, 62, 64, 65, 68, 75, 78,
                    86, 94, 102, 109, 116, 125, 135, 166, 168, 183, 198, 203, 204, 207]
HEAD3 = {"card": (["P002", "P003", "P004"], ["P138", "P154"]), "cook": (["P002", "P006", "P011"], ["P001", "P003", "P004"]),
         "dvd": (["P002", "P005", "P008"], ["P007", "P015", "P016"]), "meds": (["P002", "P005", "P006"], ["P001", "P004", "P011"]),
         "outfit": (["P002", "P003", "P005"], ["P004", "P015", "P037"]), "phone": (["P002", "P003", "P005"], []),
         "plants": (["P002", "P004", "P005"], ["P001", "P003", "P022"]), "sweep": (["P002", "P003", "P005"], ["P001", "P004", "P006"])}


def load_split():
    sp, link = {}, {}
    for r in csv.DictReader(open(f"{ROOT}/data/splits/split_v0.csv")):
        sp[(r["dataset"].split("_")[0] + ("_ca" if "assessment" in r["dataset"] else "_ce" if "errors" in r["dataset"] else ""), r["source_id"])] = r
    for r in csv.DictReader(open(f"{ROOT}/data/splits/linkage_cognitive_errors_to_assessment.csv")):
        link[r["ce_id"]] = "CA" + r["ca_id"]
    person_split = {}
    for (ds, sid), r in sp.items():
        person_split[r["person_id"]] = r["split"]
    return person_split, link


def read_diag():
    d = {}
    for line in open(f"{CA_ROOT}/documents/diagnosis.txt"):
        p = line.split()
        if len(p) == 2 and p[0].isdigit() and p[1].isdigit():
            d["CA" + p[0].zfill(3)] = int(p[1])
    return d


def read_scores():
    s = {}
    for line in open(f"{CA_ROOT}/documents/activityscores.txt"):
        p = line.split()
        if len(p) == 12 and p[0].isdigit():
            s["CA" + p[0].zfill(3)] = p[1:]
    return s


def exposure(person_split, link):
    scores = read_scores()
    rows = []
    for i in SCORE_ROWS_SHOWN:
        pid = "CA" + str(i).zfill(3)
        vals = scores.get(pid, [])
        nonblank = [v for v in vals if v != "?"]
        rows.append({"person_id": pid, "split": person_split.get(pid), "source": "activityscores.txt row (pre-split)",
                     "exposure": "non-blank score values" if nonblank else "row shown, all values blank ('?')",
                     "nonblank": bool(nonblank)})
    rows.append({"person_id": link["P050"], "split": person_split.get(link["P050"]),
                 "source": "cook/trainData.csv (pre-split)", "exposure": "2 normal-class feature rows of CE P050 (cook)",
                 "nonblank": True})
    listing = collections.defaultdict(list)
    for act in ("card", "cook", "dvd", "meds", "outfit", "plants", "sweep"):
        for f in os.listdir(f"{CE_IND}/{act}"):
            m = re.match(r"(P\d{3})-Test", f)
            if m:
                listing[m.group(1)].append(f"{act}:TestData filename")
    for act, (norm, abn) in HEAD3.items():
        for p in norm:
            listing[p].append(f"{act}:normal/ filename")
        for p in abn:
            listing[p].append(f"{act}:abnormal/ filename")
    for ce, what in sorted(listing.items()):
        pid = link.get(ce)
        rows.append({"person_id": pid, "split": person_split.get(pid), "source": f"directory listing (pre-split), CE {ce}",
                     "exposure": "; ".join(sorted(set(what))), "nonblank": "listing"})
    return rows


# ----------------------------------------------------------------------------- CE sessions
def parse_ce(path):
    ev = []
    for line in open(path, errors="replace"):
        p = line.split()
        if len(p) < 4:
            continue
        ann_text = " ".join(p[4:])
        toks = [t for a in p[4:] for t in a.split(",") if t]
        numeric = re.fullmatch(r"-?\d+(\.\d+)?", p[3]) is not None
        acts, steps = [], []
        for t in toks:
            m = ACT.match(t)
            if m and 1 <= int(m.group(1)) <= 24:
                acts.append((int(m.group(1)), m.group(2).lower()))
            m = STEP.match(t)
            if m and not numeric and 1 <= int(m.group(1)) <= 24:
                steps.append((int(m.group(1)), int(m.group(2))))
            if t.lower() == "incomplete":
                acts += [(a, "incomplete") for a, k in acts if k == "start"]
        try:
            h, mi, s = p[1].split(":")
            tt = int(h) * 3600 + int(mi) * 60 + float(s)
        except ValueError:  # merged line (missing newline) - skip, counted in Phase 0
            continue
        ev.append({"t": tt, "time": p[1], "sensor": p[2], "msg": p[3],
                   "acts": acts, "steps": steps, "errs": ERR.findall(ann_text) if "rror" in ann_text else [],
                   "raw": line.rstrip("\n")})
    return ev


def is_ambient(sensor):
    m = re.match(r"[A-Za-z]+", sensor)
    return bool(m) and m.group(0) in AMBIENT_PREFIX


def is_prompt(e):
    return e["sensor"] in ("Kitchen", "LivingRoom")


def instances_for(ev):
    """Per task 1-8: start idx (first start), end idx (last end), error codes and their first event."""
    out = {}
    for i, e in enumerate(ev):
        for a, k in e["acts"]:
            if a > 8:
                continue
            d = out.setdefault(a, {"start": None, "end": None, "incomplete": False})
            if k == "start" and d["start"] is None:
                d["start"] = i
            elif k == "end":
                d["end"] = i
            elif k == "incomplete":
                d["incomplete"] = True
    # assign errors to the enclosing task (latest started task 1-8 at that point)
    codes = collections.defaultdict(dict)   # task -> code -> [event idx]
    outside = 0
    for i, e in enumerate(ev):
        if not e["errs"]:
            continue
        task = None
        for s in e["steps"]:
            if s[0] <= 8:
                task = s[0]
        for a, k in e["acts"]:
            if a <= 8:
                task = a
        if task is None:
            cands = [(d["start"], a) for a, d in out.items() if d["start"] is not None and d["start"] <= i]
            task = max(cands)[1] if cands else None
        if task is None:
            outside += 1
            continue
        for code, mode in e["errs"]:
            codes[task].setdefault((int(code), mode.lower().rstrip("s")), []).append(i)
    return out, codes, outside


def boot_ci(values_by_person, stat, n=2000, seed=SEED):
    rng = random.Random(seed)
    persons = list(values_by_person)
    res = []
    for _ in range(n):
        smp = [values_by_person[rng.choice(persons)] for _ in persons]
        flat = [x for v in smp for x in v]
        if flat:
            res.append(stat(flat))
    res.sort()
    return [round(res[int(0.025 * len(res))], 3), round(res[int(0.975 * len(res)) - 1], 3)]


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(math.ceil(q * len(v))) - 1)]


def main():
    os.makedirs(OUT, exist_ok=True)
    person_split, link = load_split()
    diag = read_diag()

    # ---- Step 2: exposure
    exp = exposure(person_split, link)
    quarantine = sorted({r["person_id"] for r in exp if r["split"] == "holdout" and r["nonblank"] is True})
    listing_holdout = sorted({r["person_id"] for r in exp if r["split"] == "holdout" and r["nonblank"] == "listing"})
    blank_holdout = sorted({r["person_id"] for r in exp if r["split"] == "holdout" and r["nonblank"] is False})
    with open(f"{ROOT}/data/splits/quarantine_v0.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["person_id", "split", "tier", "source", "exposure"])
        for r in exp:
            if r["split"] != "holdout":
                continue
            tier = "Q1_quarantined" if r["nonblank"] is True else ("Q2_listing_only" if r["nonblank"] == "listing" else "Q0_blank_row")
            w.writerow([r["person_id"], r["split"], tier, r["source"], r["exposure"]])

    # ---- sessions (dedupe CE duplicates: keep the lower CE id per CA person)
    ce_files = sorted(f[:-4] for f in os.listdir(CE_RAW) if re.fullmatch(r"P\d+\.txt", f))
    by_person = collections.defaultdict(list)
    for c in ce_files:
        by_person[link[c]].append(c)
    dup_check = {}
    sessions = {}
    for pid, cs in by_person.items():
        parsed = {c: parse_ce(f"{CE_RAW}/{c}.txt") for c in cs}
        if len(cs) > 1:
            codesets = {c: sorted((t, k) for t, d in instances_for(parsed[c])[1].items() for k in d) for c in cs}
            dup_check[pid] = {"ce_ids": cs, "identical_error_codes": len({json.dumps(v) for v in codesets.values()}) == 1}
        sessions[pid] = (cs[0], parsed[cs[0]])
    R["duplicates"] = dup_check

    folders = {t: {"normal": {f[:-4] for f in os.listdir(f"{CE_IND}/{FOLDER[t]}/normal") if f.startswith("P")},
                   "abnormal": {f[:-4] for f in os.listdir(f"{CE_IND}/{FOLDER[t]}/abnormal") if f.startswith("P")}}
               for t in FOLDER}

    inst = []
    code_sessions = collections.defaultdict(set)
    multi_event_codes = 0
    consecutive_runs = collections.Counter()
    gaps_between_repeats = []
    outside_total = 0
    for pid, (ce, ev) in sessions.items():
        acts, codes, outside = instances_for(ev)
        outside_total += outside
        for t in range(1, 9):
            a = acts.get(t, {"start": None, "end": None, "incomplete": False})
            cs = codes.get(t, {})
            onsets = []
            for (code, mode), idxs in cs.items():
                code_sessions[(t, code)].add(pid)
                if len(idxs) > 1:
                    multi_event_codes += 1
                    gaps_between_repeats += [idxs[k + 1] - idxs[k] for k in range(len(idxs) - 1)]
                    consecutive_runs["adjacent" if any(idxs[k + 1] - idxs[k] == 1 for k in range(len(idxs) - 1)) else "non_adjacent"] += 1
                onsets.append({"code": code, "mode": mode, "first_idx": min(idxs), "n_marked_events": len(idxs)})
            ce_folder = "normal" if ce in folders[t]["normal"] else "abnormal" if ce in folders[t]["abnormal"] else "neither"
            inst.append({"person": pid, "ce": ce, "task": t, "split": person_split[pid], "diag": diag.get(pid, 10),
                         "start": a["start"], "end": a["end"], "has_bounds": a["start"] is not None and a["end"] is not None and a["end"] > a["start"],
                         "errors": sorted(onsets, key=lambda o: o["first_idx"]), "folder": ce_folder, "ev": ev})
    R["error_outside_tasks"] = outside_total

    qset = set(quarantine)
    lset = set(listing_holdout)

    def grp(i):
        if i["split"] == "dev":
            return "dev"
        return "quarantine" if i["person"] in qset else "holdout"

    # eligibility
    for i in inst:
        i["pos"] = bool(i["errors"])
        i["eligible_pos"] = i["pos"] and i["has_bounds"]
        # error-free only if: bounds present, no code, AND listed in the activity's normal/ folder
        i["eligible_neg"] = (not i["pos"]) and i["has_bounds"] and i["folder"] == "normal"
    # --- Q1 counts
    q1 = {"persons": collections.Counter(), "sessions": collections.Counter(), "instances": collections.Counter(),
          "instances_with_bounds": collections.Counter(), "error_positive": collections.Counter(),
          "eligible_error_positive": collections.Counter(), "eligible_error_free": collections.Counter(),
          "error_instances_code_session": collections.Counter()}
    seen = set()
    for i in inst:
        g = grp(i)
        if i["person"] not in seen:
            seen.add(i["person"])
            q1["persons"][g] += 1
            q1["sessions"][g] += 1
        q1["instances"][g] += 1
        q1["instances_with_bounds"][g] += i["has_bounds"]
        q1["error_positive"][g] += i["pos"]
        q1["eligible_error_positive"][g] += i["eligible_pos"]
        q1["eligible_error_free"][g] += i["eligible_neg"]
        q1["error_instances_code_session"][g] += len(i["errors"])
    by_diag = collections.defaultdict(lambda: collections.Counter())
    seen = set()
    for i in inst:
        k = (grp(i), DIAG[i["diag"]])
        if i["person"] not in seen:
            seen.add(i["person"])
            by_diag[k]["persons"] += 1
        by_diag[k]["instances"] += 1
        by_diag[k]["eligible_pos"] += i["eligible_pos"]
        by_diag[k]["eligible_neg"] += i["eligible_neg"]
    q1["by_split_and_diagnosis"] = {f"{a} | {b}": dict(v) for (a, b), v in sorted(by_diag.items())}
    # CA persons
    ca_nonempty = [f for f in os.listdir(f"{CA_ROOT}/data") if os.path.getsize(f"{CA_ROOT}/data/{f}") > 0]
    scores = read_scores()
    q1["CA"] = {"ids_in_diagnosis": len(diag), "nonempty_sessions": len(ca_nonempty),
                "with_dot_scores": sum(1 for v in scores.values() if v[9] != "?"),
                "with_dot_scores_and_nonempty": sum(1 for k, v in scores.items() if v[9] != "?" and os.path.getsize(f"{CA_ROOT}/data/{k[2:]}.txt") > 0),
                "with_all_task1_8_scores": sum(1 for v in scores.values() if all(x != "?" for x in v[:8]))}
    # task-level eligibility by task
    q1["by_task"] = {}
    for t in range(1, 9):
        ii = [i for i in inst if i["task"] == t]
        q1["by_task"][t] = {"instances": len(ii), "with_bounds": sum(i["has_bounds"] for i in ii),
                            "error_positive": sum(i["pos"] for i in ii),
                            "eligible_error_free": sum(i["eligible_neg"] for i in ii),
                            "no_code_but_not_in_normal_folder": sum(1 for i in ii if not i["pos"] and i["has_bounds"] and i["folder"] != "normal"),
                            "code_but_in_normal_folder": sum(1 for i in ii if i["pos"] and i["folder"] == "normal"),
                            "folder_counts": dict(collections.Counter(i["folder"] for i in ii)),
                            "positives_by_group": dict(collections.Counter(grp(i) for i in ii if i["eligible_pos"])),
                            "negatives_by_group": dict(collections.Counter(grp(i) for i in ii if i["eligible_neg"]))}
    R["Q1"] = {k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in q1.items()}

    # --- Step 2 threshold check
    hold_pos = [i for i in inst if i["split"] == "holdout" and i["eligible_pos"]]
    R["Step2"] = {"quarantined_persons_Q1": quarantine,
                  "blank_row_only_holdout_persons": blank_holdout,
                  "listing_only_holdout_persons_count": len(listing_holdout),
                  "holdout_eligible_error_positive_instances_all": len(hold_pos),
                  "after_excluding_Q1": sum(1 for i in hold_pos if i["person"] not in qset),
                  "after_excluding_Q1_and_blank_rows": sum(1 for i in hold_pos if i["person"] not in qset and i["person"] not in set(blank_holdout)),
                  "after_excluding_Q1_and_listing_persons": sum(1 for i in hold_pos if i["person"] not in qset and i["person"] not in lset),
                  "holdout_eligible_error_free_after_Q1": sum(1 for i in inst if i["split"] == "holdout" and i["eligible_neg"] and i["person"] not in qset),
                  "holdout_persons_after_Q1": len({i["person"] for i in inst if i["split"] == "holdout" and i["person"] not in qset})}

    # --- Q3 codes
    R["Q3"] = {"distinct_task_code_pairs": len(code_sessions),
               "codes_used_in_>1_session": sum(1 for v in code_sessions.values() if len(v) > 1),
               "max_sessions_per_code": max(len(v) for v in code_sessions.values()),
               "same_code_number_in_different_tasks": sorted({c for (t, c) in code_sessions if sum(1 for (t2, c2) in code_sessions if c2 == c) > 1}),
               "code_session_pairs_marked_on_>1_event": multi_event_codes,
               "of_which_on_adjacent_events": consecutive_runs["adjacent"],
               "median_event_gap_between_repeats": statistics.median(gaps_between_repeats) if gaps_between_repeats else None,
               "instances_code_per_session_total": sum(len(i["errors"]) for i in inst),
               "mode_counts_instances": dict(collections.Counter(o["mode"] for i in inst for o in i["errors"])),
               "code_ranges_by_task": {t: [min(c for (tt, c) in code_sessions if tt == t), max(c for (tt, c) in code_sessions if tt == t)] for t in range(1, 9)}}

    # --- Q4 ErrorTypes vs raw
    et = list(csv.DictReader(open(f"{CE_ROOT}/ErrorTypes_AllActivities.csv", encoding="utf-8-sig")))
    etc = collections.Counter(r["activity"] for r in et)
    raw_inst = collections.Counter(FOLDER[i["task"]] for i in inst for _ in i["errors"])
    raw_marks = collections.Counter(FOLDER[i["task"]] for i in inst for o in i["errors"] for _ in range(o["n_marked_events"]))
    raw_pos = collections.Counter(FOLDER[i["task"]] for i in inst if i["pos"])
    abn = {FOLDER[t]: len(folders[t]["abnormal"]) for t in FOLDER}
    testq = {}
    for t in FOLDER:
        d = f"{CE_IND}/{FOLDER[t]}"
        testq[FOLDER[t]] = sum(1 for f in os.listdir(d) if f.endswith("-TestData.csv")
                               for row in csv.reader(open(f"{d}/{f}", errors="replace")) if row and row[-1].strip() == "?")
    R["Q4"] = {a: {"ErrorTypes_rows": etc.get(a, 0), "raw_code_session_instances": raw_inst.get(a, 0),
                   "raw_marked_events": raw_marks.get(a, 0), "raw_error_positive_activity_instances": raw_pos.get(a, 0),
                   "abnormal_folder_files": abn[a], "TestData_rows_labelled_?": testq[a]} for a in FOLDER.values()}

    # --- Q5 recoverable info + 5 dev examples
    rng = random.Random(SEED)
    dev_err = [(i, o) for i in inst if i["split"] == "dev" and i["eligible_pos"] for o in i["errors"]]
    recover = collections.Counter()
    for i, o in dev_err:
        e = i["ev"][o["first_idx"]]
        recover["has_step_label_on_onset_event"] += bool([s for s in e["steps"] if s[0] == i["task"]])
        recover["onset_sensor_ambient"] += is_ambient(e["sensor"])
        recover["total"] += 1
    R["Q5"] = dict(recover)
    pick = rng.sample(dev_err, 5)
    lines = ["Five DEV error instances (seed %d). Onset event marked >>>; 4 events of context each side." % SEED, ""]
    for i, o in pick:
        ev = i["ev"]
        k = o["first_idx"]
        e = ev[k]
        lines.append(f"## {i['person']} (CE {i['ce']}), task {i['task']} {TASK_NAMES[i['task']]}, code error-{o['code']}({o['mode']}), "
                     f"diag code {i['diag']}, onset {round(e['t'] - ev[i['start']]['t'], 1)} s after task start, step label {e['steps'] or 'none'}, sensor {e['sensor']} {e['msg']}")
        for j in range(max(0, k - 4), min(len(ev), k + 5)):
            lines.append(("  >>> " if j == k else "      ") + ev[j]["raw"].replace("\t", " | "))
        lines.append("")
    open(f"{OUT}/dev_error_examples.txt", "w").write("\n".join(lines))

    # --- Q6 observability (dev, exploratory)
    obs = collections.defaultdict(list)
    silence = collections.defaultdict(list)
    for i, o in dev_err:
        ev = i["ev"]
        k = o["first_idx"]
        t0 = ev[k]["t"]
        win = [e for e in ev[i["start"]:i["end"] + 1] if abs(e["t"] - t0) <= 10 and is_ambient(e["sensor"])
               and not re.fullmatch(r"-?\d+(\.\d+)?", e["msg"])]
        obs[i["person"]].append(1 if win else 0)
        prev = [e for e in ev[i["start"]:k] if is_ambient(e["sensor"]) and not re.fullmatch(r"-?\d+(\.\d+)?", e["msg"])]
        if o["mode"] == "time" and prev:
            silence[i["person"]].append(t0 - prev[-1]["t"])
    flat = [x for v in obs.values() for x in v]
    sil = [x for v in silence.values() for x in v]
    R["Q6"] = {"dev_error_instances": len(flat),
               "share_with_discrete_ambient_event_within_10s_of_onset": round(sum(flat) / len(flat), 3),
               "ci95_participant_bootstrap": boot_ci(obs, lambda v: sum(v) / len(v)),
               "time_mode_instances": len(sil),
               "time_mode_seconds_since_previous_discrete_ambient_event": {"median": round(statistics.median(sil), 1),
                                                                         "p90": round(pct(sil, 0.9), 1)} if sil else None}

    # --- Q7 prompts (all data aggregate) + Q8 timing (dev)
    pr = {"events": 0, "sessions": 0, "per_session": [], "by_enclosing_task": collections.Counter(),
          "files": collections.Counter(), "msg_kinds": collections.Counter(), "episodes": 0,
          "episodes_by_task": collections.Counter(), "events_per_episode": [], "near_E002_START": 0,
          "first_digit": collections.Counter(), "code_by_task": collections.defaultdict(collections.Counter)}
    # use CA sessions for prompts (full population)
    for fn in sorted(os.listdir(f"{CA_ROOT}/data")):
        lines = open(f"{CA_ROOT}/data/{fn}", errors="replace").read().splitlines()
        ev = []
        cur, open_tasks = None, set()
        for l in lines:
            p = l.split()
            if len(p) < 3 or not re.match(r"\d", p[0]):
                continue
            toks = [t for a in p[3:] for t in a.split(",") if t]
            for t in toks:
                m = ACT.match(t)
                if m:
                    a = int(m.group(1))
                    if m.group(2).lower() == "start":
                        open_tasks.add(a)
                        cur = a
                    elif m.group(2).lower() == "end":
                        open_tasks.discard(a)
            try:
                h, mi, s = p[0].split(":")
                tt = int(h) * 3600 + int(mi) * 60 + float(s)
            except ValueError:
                continue
            ev.append((tt, p[1], " ".join(p[2:]), max(open_tasks) if open_tasks else None))
        ps = [e for e in ev if e[1] in ("Kitchen", "LivingRoom")]
        if not ps:
            continue
        pr["sessions"] += 1
        pr["events"] += len(ps)
        pr["per_session"].append(len(ps))
        last_t, last_task = None, None
        cur_ep = 0
        for e in ps:
            pr["by_enclosing_task"][e[3]] += 1
            m = re.search(r"/(AudioCues|MPEGII)/([A-Za-z]+)(\d+)\.(\w+)", e[2])
            if m:
                pr["files"][f"{m.group(1)}/{m.group(2)}{m.group(3)}.{m.group(4)}"] += 1
                pr["msg_kinds"][m.group(1)] += 1
                pr["code_by_task"][e[3]][m.group(2) + m.group(3)[:2]] += 1
            else:
                pr["msg_kinds"][re.sub(r"\d+", "N", e[2])[:40]] += 1
            if last_t is None or e[0] - last_t > 60 or e[3] != last_task:
                if cur_ep:
                    pr["events_per_episode"].append(cur_ep)
                pr["episodes"] += 1
                pr["episodes_by_task"][e[3]] += 1
                cur_ep = 0
            cur_ep += 1
            last_t, last_task = e[0], e[3]
            if any(x[1].startswith("E002") and "START" in x[2].upper() and 0 <= e[0] - x[0] <= 30 for x in ev):
                pr["near_E002_START"] += 1
        pr["events_per_episode"].append(cur_ep)
    ps_ = pr["per_session"]
    R["Q7"] = {"events": pr["events"], "sessions_with_prompts": pr["sessions"],
               "per_session": {"mean": round(statistics.mean(ps_), 2), "median": statistics.median(ps_), "p90": pct(ps_, 0.9), "max": max(ps_)},
               "by_enclosing_task": {str(k): v for k, v in sorted(pr["by_enclosing_task"].items(), key=lambda kv: (kv[0] is None, kv[0] or 0))},
               "message_kinds": dict(pr["msg_kinds"]), "distinct_media_files": len(pr["files"]),
               "top_files": pr["files"].most_common(25),
               "episodes_gap60s": pr["episodes"],
               "episodes_by_task": {str(k): v for k, v in sorted(pr["episodes_by_task"].items(), key=lambda kv: (kv[0] is None, kv[0] or 0))},
               "events_per_episode": dict(collections.Counter(pr["events_per_episode"])),
               "prompt_events_within_30s_after_E002_START": pr["near_E002_START"],
               "file_prefix_by_task": {str(k): dict(v.most_common(8)) for k, v in sorted(pr["code_by_task"].items(), key=lambda kv: (kv[0] is None, kv[0] or 0))}}

    # Q8 dev: error onset vs prompts in the same activity instance
    q8 = {"dev_error_instances": 0, "followed_by_prompt_in_instance": 0, "after_a_prompt_in_instance": 0,
          "secs_onset_to_next_prompt": [], "instances_containing_any_prompt": 0, "dev_instances_tasks1_8": 0}
    for i in inst:
        if i["split"] != "dev" or not i["has_bounds"]:
            continue
        ev = i["ev"]
        seg = range(i["start"], i["end"] + 1)
        pidx = [k for k in seg if is_prompt(ev[k])]
        q8["dev_instances_tasks1_8"] += 1
        q8["instances_containing_any_prompt"] += bool(pidx)
        if not i["errors"]:
            continue
        k0 = i["errors"][0]["first_idx"]
        q8["dev_error_instances"] += 1
        after = [k for k in pidx if k > k0]
        before = [k for k in pidx if k < k0]
        if after:
            q8["followed_by_prompt_in_instance"] += 1
            q8["secs_onset_to_next_prompt"].append(ev[after[0]]["t"] - ev[k0]["t"])
        if before:
            q8["after_a_prompt_in_instance"] += 1
    s = q8.pop("secs_onset_to_next_prompt")
    q8["secs_onset_to_next_prompt"] = {"n": len(s), "median": round(statistics.median(s), 1), "iqr": [round(pct(s, .25), 1), round(pct(s, .75), 1)]} if s else None
    R["Q8"] = q8

    # --- Q9 events per instance + rendering tokens + call schedule (all eligible, aggregate)
    evn, dur, chars = [], [], []
    calls10 = 0
    prefix_tokens_total = 0
    for i in inst:
        if not i["has_bounds"]:
            continue
        seg = [e for e in i["ev"][i["start"]:i["end"] + 1] if is_ambient(e["sensor"])]
        evn.append(len(seg))
        d = i["ev"][i["end"]]["t"] - i["ev"][i["start"]]["t"]
        if d < 0:
            d += 86400
        dur.append(d)
        # rendering: "+12.3s M017 ON\n" per event
        rend = [f"+{round(e['t'] - i['ev'][i['start']]['t'], 1)}s {e['sensor']} {e['msg']}\n" for e in seg]
        c = sum(len(x) for x in rend)
        chars.append(c)
        n_calls = int(d // 10) + 1
        calls10 += n_calls
        # tokens per call ~ prefix chars at that time / 3.0 (rough, numeric-heavy text)
        cum, k = 0, 0
        for j in range(n_calls):
            tcut = j * 10
            while k < len(seg) and seg[k]["t"] - i["ev"][i["start"]]["t"] <= tcut:
                cum += len(rend[k])
                k += 1
            prefix_tokens_total += cum / 3.0
    R["Q9"] = {"instances_with_bounds": len(evn),
               "ambient_events_per_instance": {"median": statistics.median(evn), "p95": pct(evn, .95), "max": max(evn)},
               "duration_s": {"median": round(statistics.median(dur), 1), "p95": round(pct(dur, .95), 1)},
               "rendering_chars_full_instance": {"median": statistics.median(chars), "p95": pct(chars, .95)},
               "approx_tokens_full_instance_chars_div_3": {"median": round(statistics.median(chars) / 3), "p95": round(pct(chars, .95) / 3)},
               "calls_at_10s_schedule_all_bounded_instances": calls10,
               "approx_prefix_input_tokens_all_calls": round(prefix_tokens_total),
               "by_group_calls": None}
    by_g = collections.Counter()
    for i in inst:
        if i["has_bounds"]:
            d = i["ev"][i["end"]]["t"] - i["ev"][i["start"]]["t"]
            by_g[grp(i)] += int((d + 86400 if d < 0 else d) // 10) + 1
    R["Q9"]["by_group_calls"] = dict(by_g)

    json.dump(R, open(f"{OUT}/open_questions_results.json", "w"), indent=1, default=str)
    print(json.dumps({k: R[k] for k in ("Step2",)}, indent=1))
    print("wrote", f"{OUT}/open_questions_results.json")


if __name__ == "__main__":
    main()
