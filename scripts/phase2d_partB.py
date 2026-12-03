#!/usr/bin/env python3
"""Unspoken Phase 2d Part B - feasibility audit of CA tasks 9-16 (prompted tasks). No model training.

Development participants: contents. Holdout participants: aggregate integer counts only (no records,
times or per-person values leave holdout_counts()); Q1 quarantine persons excluded, as in the lock.
Prompt events: sensor Kitchen/LivingRoom with message <do>.../AudioCues|MPEGII/<code>.<ext></do>.
Code decoding (inferred from co-occurrence with annotated task windows, not documented):
  <room K|L><cued task index = task-8><step><level 1|2 audio, 3 video><variant>
"""
from __future__ import annotations

import collections
import csv
import json
import os
import re
import statistics
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unspoken_data as U  # noqa: E402

CA = os.path.join(U.EX, "zenodo_15717153", "cognitive_assessment", "cognitive_assessment", "data")
OUT = os.path.join(U.ROOT, "data", "phase2d")
PR = re.compile(r"/(AudioCues|MPEGII)/([A-Za-z0-9_]+)\.(wav|avi|mpg)", re.I)
CODE = re.compile(r"^([KL])(\d)(\d)(\d)(\d)$")
ACT = re.compile(r"^(\d+)-(start|end)$", re.I)
INSTR = re.compile(r"instruct|assistance", re.I)
TASKS = range(9, 17)


def ca_persons():
    rows = [r for r in csv.DictReader(open(U.SPLIT_CSV)) if r["dataset"].startswith("cognitive_assessment")]
    return [(r["person_id"], r["source_id"], r["split"]) for r in rows]


def tsec(x):
    h, m, s = x.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def parse(path):
    """Events (t, sensor, msg, tokens); handles midnight roll-over by monotone day offset."""
    ev, last, off = [], None, 0.0
    for line in open(path, errors="replace"):
        p = line.split()
        if len(p) < 3:
            continue
        try:
            t = tsec(p[0])
        except ValueError:
            continue
        if last is not None and t + off < last - 6 * 3600:
            off += 86400
        t += off
        last = t
        ev.append((t, p[1], " ".join(p[2:]), [y for a in p[3:] for y in a.split(",") if y]))
    return ev


def activities(ev):
    """Per cued task: bounds and flags. First start, last end; ambiguous if repeated tokens, incomplete flag."""
    st, en = collections.defaultdict(list), collections.defaultdict(list)
    inc = set()
    for i, (t, s, m, toks) in enumerate(ev):
        for x in toks:
            mm = ACT.match(x)
            if mm and int(mm.group(1)) in TASKS:
                (st if mm.group(2).lower() == "start" else en)[int(mm.group(1))].append(t)
        if any("incomplete" in x.lower() for x in toks):
            for x in toks:
                mm = re.match(r"^(\d+)-", x)
                if mm and int(mm.group(1)) in TASKS:
                    inc.add(int(mm.group(1)))
    out = {}
    for k in TASKS:
        a = {"has_start": bool(st[k]), "has_end": bool(en[k]), "multi_start": len(st[k]) > 1, "multi_end": len(en[k]) > 1,
             "incomplete": k in inc}
        if st[k] and en[k] and max(en[k]) > min(st[k]):
            a["start"], a["end"] = min(st[k]), max(en[k])
        out[k] = a
    return out


def prompts(ev, acts):
    """Prompts with decoded code, assigned to the cued-task window containing them."""
    out = []
    for t, s, m, _ in ev:
        if s not in ("Kitchen", "LivingRoom"):
            continue
        mm = PR.search(m)
        if not mm:
            continue
        code = mm.group(2)
        c = CODE.match(code)
        win = [k for k, a in acts.items() if "start" in a and a["start"] <= t <= a["end"]]
        out.append({"t": t, "kind": mm.group(1), "code": code, "task_digit": int(c.group(2)) if c else None,
                    "step": int(c.group(3)) if c else None, "level": int(c.group(4)) if c else None,
                    "window": win[0] if win else None})
    return out


def episodes(pr):
    """Within one activity: prompts (code task digit matching the window) grouped by step, time-ordered."""
    by = collections.defaultdict(list)
    for p in sorted(pr, key=lambda x: x["t"]):
        by[p["step"]].append(p)
    return list(by.values())


def summarise(person_list, keep_detail):
    agg = collections.Counter()
    by_level = collections.Counter()
    detail = {"first_prompt_s": collections.defaultdict(list), "l1_l2_s": [], "l2_l3_s": [], "episodes": [],
              "activity_rows": [], "outside_window_codes": collections.Counter(), "mismatch_codes": collections.Counter(),
              "instr_rel": []}
    for pid, src, _ in person_list:
        path = os.path.join(CA, src + ".txt")
        if os.path.getsize(path) < 1000:
            agg["persons_no_data"] += 1
            continue
        ev = parse(path)
        acts = activities(ev)
        pr = prompts(ev, acts)
        agg["persons_with_data"] += 1
        any_prompt_system = any(s in ("Kitchen", "LivingRoom") for _, s, _, _ in ev)
        agg["persons_prompt_system_events"] += any_prompt_system
        agg["persons_with_in_window_prompt"] += any(p["window"] for p in pr)
        for p in pr:
            if p["window"] is None:
                agg["prompts_outside_task_windows"] += 1
                if keep_detail:
                    detail["outside_window_codes"][p["code"]] += 1
        for k, a in acts.items():
            agg["activities_listed"] += 1
            if not a["has_start"]:
                agg["missing_start"] += 1
            if not a["has_end"]:
                agg["missing_end"] += 1
            if a["multi_start"] or a["multi_end"]:
                agg["repeated_boundary_tokens"] += 1
            if a["incomplete"]:
                agg["incomplete_flag"] += 1
            if "start" not in a:
                continue
            agg["eligible_activities"] += 1
            mine = [p for p in pr if p["window"] == k]
            ok = [p for p in mine if p["task_digit"] == k - 8 and p["level"] in (1, 2, 3)]
            agg["prompts_in_window"] += len(mine)
            agg["prompts_in_window_code_mismatch_or_undecodable"] += len(mine) - len(ok)
            if keep_detail:
                for p in mine:
                    if p not in ok:
                        detail["mismatch_codes"][p["code"]] += 1
            agg["activities_with_prompt"] += bool(ok)
            agg["activities_without_prompt"] += not ok
            if any_prompt_system:
                agg["eligible_activities_in_prompt_system_sessions"] += 1
                agg["activities_without_prompt_in_prompt_system_sessions"] += not ok
            for p in ok:
                by_level[p["level"]] += 1
            eps = episodes(ok)
            agg["episodes"] += len(eps)
            if keep_detail:
                row = {"person": pid, "task": k, "duration": a["end"] - a["start"], "n_prompts": len(ok), "n_episodes": len(eps),
                       "first_prompt_s": (min(p["t"] for p in ok) - a["start"]) if ok else None, "incomplete": a["incomplete"]}
                detail["activity_rows"].append(row)
                if ok:
                    detail["first_prompt_s"][k].append(row["first_prompt_s"])
                ins = [t - a["start"] for t, s, m, _ in ev if s.startswith("E0") and INSTR.search(m) and a["start"] - 600 <= t <= a["end"]]
                detail["instr_rel"] += ins
            for e in eps:
                lv = [p["level"] for p in e]
                start = lv[0]
                agg[f"episodes_start_level_{start}"] += 1
                if start == 1:
                    agg["episodes_l1_reaching_2"] += 2 in lv[1:] or 3 in lv[1:]
                    agg["episodes_l1_reaching_3"] += 3 in lv[1:]
                if keep_detail:
                    t1 = next((p["t"] for p in e if p["level"] == 1), None)
                    t2 = next((p["t"] for p in e if p["level"] == 2), None)
                    t3 = next((p["t"] for p in e if p["level"] == 3), None)
                    if t1 is not None and t2 is not None and t2 > t1:
                        detail["l1_l2_s"].append(t2 - t1)
                    if t2 is not None and t3 is not None and t3 > t2:
                        detail["l2_l3_s"].append(t3 - t2)
                    detail["episodes"].append({"person": pid, "task": k, "step": e[0]["step"], "levels": lv,
                                               "t_rel": [p["t"] - a["start"] for p in e], "activity_end_rel": a["end"] - a["start"],
                                               "incomplete": a["incomplete"]})
    return agg, by_level, detail


def holdout_counts(authorize_holdout=False):
    """Aggregate integers only for holdout persons (quarantine excluded).

    Locked since amendment 4 (A4.a): refuses before any file is opened unless the holdout lock passes
    (flag, scripts/evaluate_final.py, tag evaluation-v1). Its Phase 2d output stays in partB_audit.json."""
    U.check_holdout_access(authorize_holdout)
    q = U.load_quarantine()
    hp = [x for x in ca_persons() if x[2] == "holdout" and x[0] not in q]
    agg, by_level, _ = summarise(hp, keep_detail=False)
    keys = ["persons_with_data", "persons_no_data", "eligible_activities", "activities_with_prompt", "activities_without_prompt",
            "episodes", "episodes_start_level_1", "episodes_l1_reaching_2", "episodes_l1_reaching_3", "missing_start", "missing_end", "persons_prompt_system_events",
            "eligible_activities_in_prompt_system_sessions", "activities_without_prompt_in_prompt_system_sessions"]
    out = {k: int(agg[k]) for k in keys}
    out["prompts_by_level"] = {str(k): int(v) for k, v in sorted(by_level.items())}
    out["n_persons_listed"] = len(hp)
    return out


def q(v, ps=(10, 25, 50, 75, 90)):
    return {f"p{p}": float(np.percentile(v, p)) for p in ps} if len(v) else None


def main():
    os.makedirs(OUT, exist_ok=True)
    dev = [x for x in ca_persons() if x[2] == "dev"]
    agg, by_level, d = summarise(dev, keep_detail=True)
    diag = U.load_diag()
    res = {"dev": {k: int(v) for k, v in agg.items()}, "dev_prompts_by_level": {str(k): int(v) for k, v in sorted(by_level.items())}}
    res["dev_first_prompt_s_by_task"] = {k: {"n": len(v), **(q(v) or {})} for k, v in sorted(d["first_prompt_s"].items())}
    res["dev_l1_to_l2_s"] = {"n": len(d["l1_l2_s"]), **(q(d["l1_l2_s"]) or {}), "iqr_over_median":
                             (np.subtract(*np.percentile(d["l1_l2_s"], [75, 25])) / np.median(d["l1_l2_s"])) if d["l1_l2_s"] else None}
    res["dev_l2_to_l3_s"] = {"n": len(d["l2_l3_s"]), **(q(d["l2_l3_s"]) or {})}
    rows = d["activity_rows"]
    res["dev_by_task"] = {}
    for k in TASKS:
        r = [x for x in rows if x["task"] == k]
        res["dev_by_task"][k] = {"eligible": len(r), "with_prompt": sum(x["n_prompts"] > 0 for x in r),
                                 "persons": len({x["person"] for x in r}),
                                 "primary_population": sum(diag.get(x["person"], 10) not in U.EXCLUDED_DIAG_PRIMARY for x in r),
                                 "with_prompt_primary": sum(x["n_prompts"] > 0 and diag.get(x["person"], 10) not in U.EXCLUDED_DIAG_PRIMARY for x in r),
                                 "median_duration_s": float(np.median([x["duration"] for x in r])) if r else None,
                                 "incomplete_flag": sum(x["incomplete"] for x in r)}
    eps = d["episodes"]
    res["dev_episode_same_step_escalation"] = "episodes are defined per step, so escalations are same-step by construction"
    res["dev_prompted_steps_per_activity"] = q([x["n_episodes"] for x in rows if x["n_prompts"]])
    # completion vs abandonment: incomplete flag among prompted / unprompted activities
    res["dev_incomplete_prompted"] = sum(x["incomplete"] for x in rows if x["n_prompts"])
    res["dev_incomplete_unprompted"] = sum(x["incomplete"] for x in rows if not x["n_prompts"])
    res["dev_outside_window_codes_top"] = dict(d["outside_window_codes"].most_common(25))
    res["dev_mismatch_codes"] = dict(d["mismatch_codes"].most_common(25))
    res["dev_instruction_marker_rel_to_start_s"] = q(d["instr_rel"])
    # horizon for experiment (b): fixed rule in A3.B = median L1->L2 delay rounded down to 10 s
    if d["l1_l2_s"]:
        H = 10 * int(np.median(d["l1_l2_s"]) // 10)
        H10 = 10 * int(np.percentile(d["l1_l2_s"], 10) // 10)
        res["horizon_b"] = {"rule": "median L1->L2 rounded down to 10 s (A3.B)", "H_s": H, "alt_p10_s": H10}
        for name, h in (("primary", H), ("alt_p10", H10)):
            elig = [e for e in eps if e["levels"][0] == 1 and
                    not any(lv > 1 and t - e["t_rel"][0] <= h for lv, t in zip(e["levels"], e["t_rel"]))
                    and e["t_rel"][0] + h < e["activity_end_rel"]]
            res["horizon_b"][name] = {"eligible_episodes": len(elig), "escalating_after_h": sum(any(lv > 1 for lv in e["levels"]) for e in elig)}
    # experiment (a): time-matched; positives = first prompts (primary), controls = unprompted activities lasting past that time
    a = {}
    for k in TASKS:
        r = [x for x in rows if x["task"] == k]
        pos = [x for x in r if x["first_prompt_s"] is not None]
        ctrl = [x for x in r if x["n_prompts"] == 0]
        matched = sum(1 for p in pos if any(c["duration"] > p["first_prompt_s"] and c["person"] != p["person"] for c in ctrl))
        a[k] = {"first_prompts": len(pos), "unprompted": len(ctrl), "first_prompts_with_time_matched_controls": matched}
    res["exp_a_counts"] = a
    res["holdout_counts_only"] = json.load(open(os.path.join(OUT, "partB_audit.json")))["holdout_counts_only"]  # Phase 2d value; no re-read (A4.a)
    json.dump(res, open(os.path.join(OUT, "partB_audit.json"), "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float)[:9000])


if __name__ == "__main__":
    main()
