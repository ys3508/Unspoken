#!/usr/bin/env python3
"""Unspoken - Phase 0 data feasibility audit.

Reproduces every count reported in docs/data-audit.md, docs/data-manifest.md and
docs/feasibility-matrix.md.

Prerequisites (see docs/data-manifest.md for exact URLs):
  data/raw/zenodo_<record>/<file>          original Zenodo downloads
  data/extracted/zenodo_<record>/<zipstem>/  unzipped archives
  data/splits/split_v0.csv                 produced by scripts/make_split.py (run it first)

Rules enforced here:
  * Representative raw records are printed ONLY for participants on the `dev` side of
    split_v0.csv. Aggregate counts cover all data.
  * Nothing here trains a model or creates labels; missing information is reported as missing.

Usage:
  python3 -I scripts/audit_datasets.py <repo_root> [--remote-zip]   # --remote-zip lists
        the free-living zips (Zenodo 15708568 / 16343844) via HTTP range requests,
        downloading only the zip central directories.
Outputs: data/audit/audit_results.json and data/audit/dev_examples.txt
"""
import collections
import csv
import hashlib
import json
import os
import re
import statistics
import struct
import sys
import urllib.request
import zipfile
from datetime import datetime

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ".")
REMOTE = "--remote-zip" in sys.argv
RAW = os.path.join(ROOT, "data", "raw")
EX = os.path.join(ROOT, "data", "extracted")
OUT = os.path.join(ROOT, "data", "audit")
ADL_DIR = {"adl_noerror": f"{EX}/zenodo_15712834/adl_noerror/adl_noerror",
           "adl_error": f"{EX}/zenodo_15712834/adl_error/adl_error"}
CE_ROOT = f"{EX}/zenodo_15716889/cognitive_errors/cognitive_errors"
CE_RAW = f"{CE_ROOT}/RawData"
CE_IND = f"{CE_ROOT}/Data_IndividualActivities"
CA_ROOT = f"{EX}/zenodo_15717153/cognitive_assessment/cognitive_assessment"
CA_DATA = f"{CA_ROOT}/data"
CA_DOCS = f"{CA_ROOT}/documents"

# Activity numbering of the 24-task protocol (documents/activitylist.txt). The 8
# cognitive_errors folder names map onto uncued tasks 1-8.
CE_FOLDER_TO_TASK = {"sweep": 1, "meds": 2, "card": 3, "dvd": 4, "plants": 5,
                     "phone": 6, "cook": 7, "outfit": 8}
TASK_NAMES = {1: "Sweep & dust", 2: "Fill medication dispenser", 3: "Birthday card + check",
              4: "Find DVD, watch news clip", 5: "Water plants", 6: "Answer phone (questions on clip)",
              7: "Prepare cup of soup (microwave)", 8: "Pick interview outfit",
              9: "Replace light bulb", 10: "Wash hands", 11: "Wash countertops",
              12: "Phone call, write recipe", 13: "Sort & fold laundry", 14: "Cook oatmeal (stovetop)",
              15: "File bills", 16: "Set up card game + phone", 17: "DOT: bus schedule",
              18: "DOT: microwave heat pack", 19: "DOT: select magazine", 20: "DOT: count bus fare",
              21: "DOT: take motion-sickness med", 22: "DOT: recipe/picnic ingredients",
              23: "DOT: fill picnic basket", 24: "DOT: take basket to exit"}
DIAG = {1: "dementia", 2: "MCI", 3: "middle age 45-59", 4: "young-old 60-74", 5: "old-old 75+",
        6: "other medical", 7: "watch/at risk", 8: "younger adult", 9: "younger adult, ESL",
        10: "diagnosis not available"}

R = {}  # results
EXAMPLES = []


def ex(title, lines):
    EXAMPLES.append(f"### {title}")
    EXAMPLES.extend(lines)
    EXAMPLES.append("")


# ----------------------------------------------------------------------------- split
SPLIT = {}
for row in csv.DictReader(open(os.path.join(ROOT, "data/splits/split_v0.csv"))):
    SPLIT[(row["dataset"].split("_")[0], row["source_id"])] = (row["person_id"], row["split"])


def is_dev(ds, sid):
    return SPLIT.get((ds, sid), (None, "holdout"))[1] == "dev"


LINK = {r["ce_id"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data/splits/linkage_cognitive_errors_to_assessment.csv")))}


# ----------------------------------------------------------------------------- manifest
def file_hashes(path):
    md5, sha = hashlib.md5(), hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            md5.update(chunk)
            sha.update(chunk)
    return md5.hexdigest(), sha.hexdigest()


def manifest():
    meta_dir = os.path.join(RAW, "zenodo_meta")
    zen = {}
    for fn in os.listdir(meta_dir):
        if fn.endswith("_latest.json"):
            d = json.load(open(os.path.join(meta_dir, fn)))
            zen[str(d["id"])] = d
    rows = []
    for rec in sorted(os.listdir(RAW)):
        if not rec.startswith("zenodo_") or rec == "zenodo_meta":
            continue
        rid = rec.split("_")[1]
        d = zen.get(rid, {})
        expected = {f["key"]: f["checksum"].split(":")[1] for f in d.get("files", [])}
        for fn in sorted(os.listdir(os.path.join(RAW, rec))):
            p = os.path.join(RAW, rec, fn)
            md5, sha = file_hashes(p)
            rows.append({"record": rid, "doi": d.get("doi"), "conceptdoi": d.get("conceptdoi"),
                         "published": d.get("metadata", {}).get("publication_date"),
                         "license": d.get("metadata", {}).get("license", {}).get("id"),
                         "file": fn, "bytes": os.path.getsize(p), "md5": md5,
                         "md5_zenodo": expected.get(fn), "md5_ok": expected.get(fn) == md5, "sha256": sha})
    R["manifest"] = rows
    # zip member listing summary
    zips = {}
    for r in rows:
        if r["file"].endswith(".zip"):
            z = zipfile.ZipFile(os.path.join(RAW, "zenodo_" + r["record"], r["file"]))
            members = [i for i in z.infolist() if not i.is_dir()]
            ext = collections.Counter(os.path.splitext(i.filename)[1].lower() or "(none)" for i in members)
            zips[r["file"]] = {"members": len(members), "uncompressed_bytes": sum(i.file_size for i in members),
                               "by_extension": dict(ext),
                               "junk_files": [i.filename for i in members if os.path.basename(i.filename).startswith(".")]}
    R["zip_contents"] = zips


# ----------------------------------------------------------------------------- parsing
TS = re.compile(r"^﻿?(\d{4}-\d{2}-\d{2})?[ ,\t]*(\d{1,2}:\d{2}:\d{2}(?:\.\d+)?)")


def parse_line(line, kind):
    """Return dict(date,time,sensor,msg,ann list) or None. kind in adl|ce|ca."""
    line = line.rstrip("\r\n")
    if kind == "adl":
        p = line.split(",")
        if len(p) < 4 or p[0] == "date":
            return None
        return {"date": p[0], "time": p[1], "sensor": p[2], "msg": p[3], "ann": []}
    p = line.split()
    if kind == "ce":
        if len(p) < 4:
            return None
        return {"date": p[0].lstrip("﻿"), "time": p[1], "sensor": p[2], "msg": p[3], "ann": p[4:]}
    if len(p) < 3:
        return None
    return {"date": None, "time": p[0], "sensor": p[1], "msg": p[2], "ann": p[3:]}


def sensor_type(s):
    m = re.match(r"[A-Za-z]+", s)
    return m.group(0) if m else s


def tsec(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


# ----------------------------------------------------------------------------- ADL 15712834
def audit_adl():
    out = {"files": 0, "events": 0, "by_task": {}, "participants": {}, "sensors": collections.Counter(),
           "dates": [], "duration_s": collections.defaultdict(list), "malformed_rows": 0, "header_rows": 0}
    for cond, d in ADL_DIR.items():
        pids = set()
        for fn in sorted(os.listdir(d)):
            pid, task = fn.split(".")[0], fn.split(".")[1]
            pids.add(pid)
            ev = []
            for line in open(os.path.join(d, fn), errors="replace"):
                if line.startswith("date,"):
                    out["header_rows"] += 1
                    continue
                e = parse_line(line, "adl")
                if e is None:
                    out["malformed_rows"] += 1
                    continue
                ev.append(e)
            out["files"] += 1
            out["events"] += len(ev)
            key = f"{cond}/{task}"
            b = out["by_task"].setdefault(key, {"files": 0, "events": 0})
            b["files"] += 1
            b["events"] += len(ev)
            for e in ev:
                out["sensors"][e["sensor"]] += 1
            if ev:
                out["dates"].append(ev[0]["date"])
                out["duration_s"][key].append(round(tsec(ev[-1]["time"]) - tsec(ev[0]["time"]), 1))
            if is_dev("adl", pid) and task == "t3" and not any(cond + " " in t for t in EXAMPLES):
                ex(f"ADL {cond} {fn} (dev participant {pid}) - first 12 rows",
                   [open(os.path.join(d, fn), errors="replace").read().splitlines()[i] for i in range(0, min(13, len(ev) + 1))])
        out["participants"][cond] = sorted(pids)
    out["sensors"] = dict(out["sensors"].most_common())
    out["sensor_types"] = dict(collections.Counter({sensor_type(k): v for k, v in out["sensors"].items()}))
    st = collections.Counter()
    for k, v in out["sensors"].items():
        st[sensor_type(k)] += v
    out["sensor_types"] = dict(st)
    out["distinct_sensors"] = len(out["sensors"])
    out["date_range"] = [min(out["dates"]), max(out["dates"])]
    out["participant_overlap_noerror_error"] = sorted(set(out["participants"]["adl_noerror"]) & set(out["participants"]["adl_error"]))
    out["duration_s"] = {k: {"median": statistics.median(v), "min": min(v), "max": max(v)} for k, v in out["duration_s"].items()}
    del out["dates"]
    R["adl_15712834"] = out


# ----------------------------------------------------------------------------- CA 15717153
ACT_TOK = re.compile(r"^(\d+)-(start|end|incomplete)$", re.I)
STEP_TOK = re.compile(r"^(\d+)\.(\d+)$")


def is_numeric(x):
    try:
        float(x)
        return True
    except ValueError:
        return False


def ann_tokens(ann, msg=None):
    """Annotation tokens. Events whose message is numeric (analog/power sensors) carry
    extra numeric readings in the trailing columns, so only boundary tokens are kept there."""
    toks = []
    for a in ann:
        toks.extend(t for t in a.split(",") if t)
    if msg is not None and is_numeric(msg):
        toks = [t for t in toks if ACT_TOK.match(t) or t.lower() == "incomplete" or "rror" in t]
    return [t for t in toks if not (STEP_TOK.match(t) or ACT_TOK.match(t))
            or 1 <= int(re.match(r"\d+", t).group(0)) <= 24]


def scan_activity_annotations(events):
    """Activity boundary + step annotations for one session."""
    acts = collections.defaultdict(lambda: {"start": [], "end": [], "incomplete": False, "steps": collections.Counter()})
    for i, e in enumerate(events):
        toks = ann_tokens(e["ann"], e["msg"])
        for t in toks:
            m = ACT_TOK.match(t)
            if m:
                a = int(m.group(1))
                kind = m.group(2).lower()
                if kind == "incomplete":
                    acts[a]["incomplete"] = True
                else:
                    acts[a][kind].append(i)
            elif t.lower() == "incomplete":
                for t2 in toks:  # '22-start,incomplete'
                    m2 = ACT_TOK.match(t2)
                    if m2:
                        acts[int(m2.group(1))]["incomplete"] = True
            m = STEP_TOK.match(t)
            if m:
                acts[int(m.group(1))]["steps"][int(m.group(2))] += 1
    return acts


def read_diag():
    diag = {}
    for line in open(f"{CA_DOCS}/diagnosis.txt"):
        p = line.split()
        if len(p) == 2 and p[0].isdigit() and p[1].isdigit():
            diag[p[0].zfill(3)] = int(p[1])
    return diag


def read_scores():
    scores = {}
    for line in open(f"{CA_DOCS}/activityscores.txt"):
        p = line.split()
        if len(p) == 12 and p[0].isdigit():
            scores[p[0].zfill(3)] = p[1:]
    return scores


def audit_ca():
    diag, scores = read_diag(), read_scores()
    out = {"ids_in_diagnosis": len(diag), "data_files": 0, "empty_files": 0, "nonempty_files": 0,
           "events": 0, "sensors": collections.Counter(), "unparsed_lines": 0,
           "diagnosis_counts_all_ids": collections.Counter(), "diagnosis_counts_nonempty": collections.Counter(),
           "diagnosis_counts_with_any_activity_label": collections.Counter(),
           "activity_presence": collections.Counter(), "activity_start_end": collections.Counter(),
           "activity_incomplete": collections.Counter(), "activity_incomplete_by_diag": collections.Counter(),
           "steps_seen": collections.defaultdict(collections.Counter), "error_like_tokens": 0,
           "self_correction_tokens": 0, "non_annotation_tokens": collections.Counter(),
           "experimenter_events": collections.Counter(), "prompt_events_total": 0,
           "prompt_events_by_last_task": collections.Counter(), "sessions_with_prompt": set(),
           "prompted_sessions_by_diag": {}}
    per_session_acts = {}
    for fn in sorted(os.listdir(CA_DATA)):
        pid = fn[:-4]
        out["data_files"] += 1
        lines = open(os.path.join(CA_DATA, fn), errors="replace").read().splitlines()
        ev = []
        for l in lines:
            e = parse_line(l, "ca")
            if e is None or not re.match(r"\d", e["time"]):
                if l.strip():
                    out["unparsed_lines"] += 1
                continue
            ev.append(e)
        dg = diag.get(pid, 10)
        out["diagnosis_counts_all_ids"][DIAG[dg]] += 1
        if not ev:
            out["empty_files"] += 1
            continue
        out["nonempty_files"] += 1
        out["diagnosis_counts_nonempty"][DIAG[dg]] += 1
        out["events"] += len(ev)
        for e in ev:
            out["sensors"][e["sensor"]] += 1
            for t in ann_tokens(e["ann"], e["msg"]):
                if "rror" in t:
                    out["error_like_tokens"] += 1
                if re.search(r"correct|self|fix|redo|retry", t, re.I):
                    out["self_correction_tokens"] += 1
                if not (ACT_TOK.match(t) or STEP_TOK.match(t) or t.lower() == "incomplete"):
                    out["non_annotation_tokens"][re.sub(r"\d+", "N", t)] += 1
        acts = scan_activity_annotations(ev)
        per_session_acts[pid] = acts
        # non-ambient events: experimenter markers (E*) and system-delivered prompts
        cur = None
        for i, e in enumerate(ev):
            for t in ann_tokens(e["ann"], e["msg"]):
                m = ACT_TOK.match(t) or STEP_TOK.match(t)
                if m:
                    cur = int(m.group(1))
            if e["sensor"].startswith("E"):
                out["experimenter_events"][f'{e["sensor"]} {e["msg"]}'] += 1
            if e["sensor"] in ("Kitchen", "LivingRoom"):
                out["prompt_events_total"] += 1
                out["prompt_events_by_last_task"][cur] += 1
                out["sessions_with_prompt"].add(pid)
                out["prompted_sessions_by_diag"][pid] = DIAG[dg]
        if acts:
            out["diagnosis_counts_with_any_activity_label"][DIAG[dg]] += 1
        for a, v in acts.items():
            out["activity_presence"][a] += 1
            if v["start"] and v["end"]:
                out["activity_start_end"][a] += 1
            if v["incomplete"]:
                out["activity_incomplete"][a] += 1
                out["activity_incomplete_by_diag"][DIAG[dg]] += 1
            for s, n in v["steps"].items():
                out["steps_seen"][a][s] += 1
    # scores
    sc = {"rows": len(scores), "by_column_non_missing": [], "value_counts_task1_8": collections.Counter(),
          "complete_scores_1_8_by_diag": collections.Counter(), "any_score_by_diag": collections.Counter(),
          "dot_accuracy_values": collections.Counter(), "dot_sequencing_values": collections.Counter()}
    cols = [f"task{i}" for i in range(1, 9)] + ["sum1_8", "dot_accuracy", "dot_sequencing"]
    for j, c in enumerate(cols):
        sc["by_column_non_missing"].append((c, sum(1 for v in scores.values() if v[j] != "?")))
    for pid, v in scores.items():
        dg = DIAG[diag.get(pid, 10)]
        for x in v[:8]:
            sc["value_counts_task1_8"][x] += 1
        if all(x != "?" for x in v[:8]):
            sc["complete_scores_1_8_by_diag"][dg] += 1
        if any(x != "?" for x in v):
            sc["any_score_by_diag"][dg] += 1
        sc["dot_accuracy_values"][v[9]] += 1
        sc["dot_sequencing_values"][v[10]] += 1
    out["scores"] = {k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in sc.items()}
    # sensors
    st = collections.Counter()
    for k, v in out["sensors"].items():
        st[sensor_type(k)] += v
    out["sensor_types"] = dict(st)
    out["distinct_sensors"] = len(out["sensors"])
    out["sensors"] = dict(out["sensors"].most_common())
    out["steps_seen"] = {a: dict(sorted(v.items())) for a, v in sorted(out["steps_seen"].items())}
    for k in list(out):
        if isinstance(out[k], collections.Counter):
            out[k] = dict(sorted(out[k].items(), key=lambda kv: str(kv[0])))
    out["sessions_with_prompt"] = len(out["sessions_with_prompt"])
    out["prompted_sessions_by_diag"] = dict(collections.Counter(out["prompted_sessions_by_diag"].values()))
    out["non_annotation_tokens"] = dict(collections.Counter(out["non_annotation_tokens"]).most_common(30))
    R["cognitive_assessment_15717153"] = out
    # dev example
    for pid in sorted(per_session_acts):
        if is_dev("cognitive", pid) and diag.get(pid) == 1 and per_session_acts[pid].get(7, {}).get("start"):
            lines = open(os.path.join(CA_DATA, pid + ".txt"), errors="replace").read().splitlines()
            ev_idx = [i for i, l in enumerate(lines) if parse_line(l, "ca") and re.match(r"\d", l)]
            s = [i for i, l in enumerate(lines) if re.search(r"\b7-start", l)][0]
            ex(f"CA {pid}.txt (dev, diagnosis code 1) - task 7 (soup) start, 25 lines", [repr(lines[i]) for i in range(s, min(s + 25, len(lines)))])
            break
    return per_session_acts, diag


# ----------------------------------------------------------------------------- CE 15716889
ERR = re.compile(r"error[- ]?(\d+)\s*\((time|sensors?)\)", re.I)


def audit_ce(diag):
    out = {"raw_files": 0, "events": 0, "sensors": collections.Counter(), "files_with_error_annotation": 0,
           "error_annotations_raw": 0, "error_annotations_by_mode": collections.Counter(),
           "error_codes_by_task": collections.defaultdict(collections.Counter),
           "error_code_participants": collections.defaultdict(set),
           "malformed_error_tokens": collections.Counter(), "multi_error_events": 0,
           "detection_offset_from_start_s": collections.defaultdict(list),
           "detection_offset_from_start_events": collections.defaultdict(list),
           "detection_before_task_end": 0, "detection_after_task_end": 0, "detection_no_bounds": 0,
           "detection_frac_of_task_duration": [], "errors_outside_any_task": 0,
           "first_detection_offset_s_by_task": collections.defaultdict(list)}
    sessions = {}
    for fn in sorted(os.listdir(CE_RAW)):
        if not fn.startswith("P"):
            continue
        pid = fn[:-4]
        out["raw_files"] += 1
        ev = [e for e in (parse_line(l, "ce") for l in open(os.path.join(CE_RAW, fn), errors="replace")) if e]
        out["events"] += len(ev)
        for e in ev:
            out["sensors"][e["sensor"]] += 1
        acts = scan_activity_annotations(ev)
        sessions[pid] = (ev, acts)
        has = False
        first_by_task = {}
        for i, e in enumerate(ev):
            text = " ".join(e["ann"])
            errs = ERR.findall(text)
            if "rror" in text and not errs:
                out["malformed_error_tokens"][text] += 1
            if len(errs) > 1:
                out["multi_error_events"] += 1
            # task the event belongs to (step label or enclosing start/end)
            task = None
            for t in ann_tokens(e["ann"], e["msg"]):
                m = STEP_TOK.match(t) or ACT_TOK.match(t)
                if m:
                    task = int(m.group(1))
            if task is None:
                for a, v in acts.items():
                    if v["start"] and v["start"][0] <= i and (not v["end"] or i <= v["end"][-1]):
                        task = a
            for code, mode in errs:
                has = True
                out["error_annotations_raw"] += 1
                out["error_annotations_by_mode"][mode.lower().rstrip("s")] += 1
                if task is None:
                    out["errors_outside_any_task"] += 1
                    continue
                out["error_codes_by_task"][task][int(code)] += 1
                out["error_code_participants"][(task, int(code))].add(pid)
                v = acts.get(task)
                if v and v["start"]:
                    s = v["start"][0]
                    dt = tsec(e["time"]) - tsec(ev[s]["time"])
                    out["detection_offset_from_start_s"][task].append(round(dt, 1))
                    out["detection_offset_from_start_events"][task].append(i - s)
                    if task not in first_by_task:
                        first_by_task[task] = dt
                    if v["end"]:
                        en = v["end"][-1]
                        dur = tsec(ev[en]["time"]) - tsec(ev[s]["time"])
                        if i < en:
                            out["detection_before_task_end"] += 1
                        else:
                            out["detection_after_task_end"] += 1
                        if dur > 0:
                            out["detection_frac_of_task_duration"].append(dt / dur)
                    else:
                        out["detection_no_bounds"] += 1
                else:
                    out["detection_no_bounds"] += 1
        for t, dt in first_by_task.items():
            out["first_detection_offset_s_by_task"][t].append(dt)
        out["files_with_error_annotation"] += has
    # per-code table with diagnosis via linkage
    rows = []
    for (task, code), pids in sorted(out["error_code_participants"].items()):
        dgc = collections.Counter(DIAG[diag.get(LINK[p]["ca_id"], 10)] for p in pids)
        nd = sum(1 for p in pids if is_dev("cognitive", p))
        rows.append({"task": task, "task_name": TASK_NAMES[task], "error_code": code,
                     "annotations": out["error_codes_by_task"][task][code], "participants": len(pids),
                     "dev_participants": nd, "holdout_participants": len(pids) - nd,
                     "by_diagnosis": dict(dgc)})
    out["error_code_table"] = rows
    out["distinct_error_codes"] = len(rows)
    out["error_codes_per_task"] = {t: len(c) for t, c in sorted(out["error_codes_by_task"].items())}
    out["error_annotations_per_task"] = {t: sum(c.values()) for t, c in sorted(out["error_codes_by_task"].items())}
    # participants with >=1 error per task, by diagnosis
    pt = collections.defaultdict(set)
    for (task, code), pids in out["error_code_participants"].items():
        pt[task] |= pids
    out["participants_with_error_by_task"] = {t: len(v) for t, v in sorted(pt.items())}
    allp = set().union(*pt.values()) if pt else set()
    out["participants_with_any_error"] = len(allp)
    out["participants_with_any_error_by_diag"] = dict(collections.Counter(DIAG[diag.get(LINK[p]["ca_id"], 10)] for p in allp))
    out["all_ce_participants_by_diag"] = dict(collections.Counter(DIAG[diag.get(LINK[p]["ca_id"], 10)] for p in LINK))
    out["detection_offset_summary_s"] = {t: {"n": len(v), "median": statistics.median(v), "min": min(v), "max": max(v)}
                                         for t, v in sorted(out["detection_offset_from_start_s"].items())}
    f = out["detection_frac_of_task_duration"]
    out["detection_frac_of_task_duration"] = {"n": len(f), "median": round(statistics.median(f), 3),
                                              "share_in_last_10pct": round(sum(1 for x in f if x >= 0.9) / len(f), 3),
                                              "share_in_first_half": round(sum(1 for x in f if x < 0.5) / len(f), 3)} if f else {}
    del out["detection_offset_from_start_s"], out["detection_offset_from_start_events"], out["error_code_participants"]
    out["first_detection_offset_s_by_task"] = {t: round(statistics.median(v), 1) for t, v in sorted(out["first_detection_offset_s_by_task"].items())}
    out["error_codes_by_task"] = {t: dict(sorted(c.items())) for t, c in sorted(out["error_codes_by_task"].items())}
    st = collections.Counter()
    for k, v in out["sensors"].items():
        st[sensor_type(k)] += v
    out["sensor_types"] = dict(st)
    out["distinct_sensors"] = len(out["sensors"])
    out["sensors"] = dict(out["sensors"].most_common())
    for k in ("error_annotations_by_mode", "malformed_error_tokens"):
        out[k] = dict(out[k])
    out["first_event_date_range"] = [min(s[0][0]["date"] for s in sessions.values() if s[0]),
                                     max(s[0][0]["date"] for s in sessions.values() if s[0])]

    # ErrorAnnotation.csv
    ea = list(csv.DictReader(open(f"{CE_ROOT}/ErrorAnnotation.csv", encoding="utf-8-sig", errors="replace")))
    codes = collections.Counter()
    for r in ea:
        for code, mode in ERR.findall(r["Error(s)"]):
            codes[(int(r["ActivityID"]), int(code))] += 1
    out["ErrorAnnotation_csv"] = {"rows": len(ea), "participants": len({r["ParticipantID"] for r in ea}),
                                  "rows_by_activity": dict(sorted(collections.Counter(int(r["ActivityID"]) for r in ea).items())),
                                  "distinct_task_code_pairs": len(codes),
                                  "pairs_not_in_raw": sorted(set(codes) - {(r['task'], r['error_code']) for r in rows})[:30],
                                  "pairs_in_raw_not_in_csv": sorted({(r['task'], r['error_code']) for r in rows} - set(codes))[:30]}
    # ErrorTypes_AllActivities.csv
    et = list(csv.DictReader(open(f"{CE_ROOT}/ErrorTypes_AllActivities.csv", encoding="utf-8-sig")))
    out["ErrorTypes_csv"] = {"rows": len(et), "columns": len(et[0]), "has_participant_id": "ParticipantID" in et[0],
                             "by_type": dict(collections.Counter(r["class"] for r in et)),
                             "by_activity_type": {f"{a}/{c}": n for (a, c), n in sorted(collections.Counter((r["activity"], r["class"]) for r in et).items())}}
    # Data_IndividualActivities
    ind = {}
    for act in sorted(os.listdir(CE_IND)):
        d = os.path.join(CE_IND, act)
        if not os.path.isdir(d):
            continue
        files = os.listdir(d)
        test_csv = [f for f in files if f.endswith("-TestData.csv")]
        n_q = n_rows = 0
        for f in test_csv:
            for row in csv.reader(open(os.path.join(d, f), errors="replace")):
                if row and row[0].startswith("P"):
                    n_rows += 1
                    n_q += row[-1].strip() == "?"
        train_rows = sum(1 for row in csv.reader(open(os.path.join(d, "trainData.csv"), errors="replace")) if row and row[0].startswith("P"))
        train_p = {row[0] for row in csv.reader(open(os.path.join(d, "trainData.csv"), errors="replace")) if row and row[0].startswith("P")}
        test_p = {f.split("-")[0] for f in test_csv}
        ind[act] = {"normal_files": len(os.listdir(os.path.join(d, "normal"))),
                    "abnormal_files": len([x for x in os.listdir(os.path.join(d, "abnormal")) if not x.startswith(".")]),
                    "test_csv_files": len(test_csv), "test_arff_files": len([f for f in files if f.endswith("-Test.arff")]),
                    "train_rows": train_rows, "train_participants": len(train_p),
                    "test_rows": n_rows, "test_rows_labelled_error(?)": n_q,
                    "train_test_participant_overlap": len(train_p & test_p),
                    "has_train_arff": "train.arff" in files}
    out["Data_IndividualActivities"] = ind
    R["cognitive_errors_15716889"] = out

    # dev examples: an error-annotated raw excerpt and ErrorAnnotation rows
    for pid in sorted(sessions):
        if not is_dev("cognitive", pid):
            continue
        ev, acts = sessions[pid]
        lines = open(os.path.join(CE_RAW, pid + ".txt"), errors="replace").read().splitlines()
        hits = [i for i, l in enumerate(lines) if "error-" in l]
        if hits and 7 in acts:
            i = hits[0]
            ex(f"CE RawData {pid}.txt (dev; linked CA{LINK[pid]['ca_id']}) - lines around first error annotation",
               [repr(lines[j]) for j in range(max(0, i - 6), min(len(lines), i + 6))])
            break
    dev_rows = [r for r in ea if is_dev("cognitive", "P" + r["ParticipantID"].strip().zfill(3))]
    ex("ErrorAnnotation.csv - first 15 dev rows", [str(list(r.values())) for r in dev_rows[:15]])
    for act in ("cook", "sweep"):
        d = os.path.join(CE_IND, act)
        devtest = sorted(f for f in os.listdir(d) if f.endswith("-TestData.csv") and is_dev("cognitive", f.split("-")[0]))
        if devtest:
            rows_ = [r for r in csv.reader(open(os.path.join(d, devtest[0]), errors="replace"))]
            qs = [i for i, r in enumerate(rows_) if r and r[-1].strip() == "?"]
            pick = [0] + qs[:2]
            ex(f"Data_IndividualActivities/{act}/{devtest[0]} (dev) - header + first rows labelled '?' (first 12 columns)",
               [str(rows_[i][:12]) + " ... class=" + rows_[i][-1] for i in pick if i < len(rows_)])
    return sessions


# ----------------------------------------------------------------------------- remote zips (free-living)
def remote_zip_listing(url, size):
    def rng(a, b):
        req = urllib.request.Request(url, headers={"Range": f"bytes={a}-{b}", "User-Agent": "zip-inventory"})
        return urllib.request.urlopen(req, timeout=120).read()
    tail = rng(max(0, size - 65536 - 22), size - 1)
    i = tail.rfind(b"PK\x05\x06")
    n, cd_size, cd_off = struct.unpack("<HII", tail[i + 10:i + 20])
    if cd_off == 0xFFFFFFFF or n == 0xFFFF:  # zip64
        j = tail.rfind(b"PK\x06\x07")
        (z64off,) = struct.unpack("<Q", tail[j + 8:j + 16])
        rec = rng(z64off, z64off + 55)
        n, cd_size, cd_off = struct.unpack("<QQQ", rec[32:56])
    cd = rng(cd_off, cd_off + cd_size - 1)
    names, p = [], 0
    while p < len(cd) and cd[p:p + 4] == b"PK\x01\x02":
        csize, usize = struct.unpack("<II", cd[p + 20:p + 28])
        ln, le, lc = struct.unpack("<HHH", cd[p + 28:p + 34])
        names.append((cd[p + 46:p + 46 + ln].decode("utf-8", "replace"), usize))
        p += 46 + ln + le + lc
    return names


def audit_free_living():
    out = {}
    fp = f"{EX}/zenodo_15708568/floorplans"
    if os.path.isdir(fp):
        imgs = [f for _, _, fs in os.walk(fp) for f in fs if not f.startswith(".")]
        out["15708568_floorplans_zip"] = {"images": len(imgs), "names": sorted(imgs)}
    tf = f"{EX}/zenodo_16343844/translatefiles"
    if os.path.isdir(tf):
        tr = sorted(f for f in os.listdir(tf) if f.endswith(".translate"))
        cols = collections.Counter()
        for f in tr:
            for line in open(os.path.join(tf, f), errors="replace"):
                p = line.split()
                if len(p) >= 3:
                    cols[sensor_type(p[0])] += 1
        out["16343844_translatefiles"] = {"files": len(tr), "homes": [t[:-10] for t in tr],
                                          "sensor_prefixes_in_translate": dict(cols.most_common())}
    if REMOTE:
        meta = os.path.join(RAW, "zenodo_meta")
        for rid, keys in (("15708568", ("data.zip", "labeled_data.zip")), ("16343844", ("rawdata.zip",))):
            d = json.load(open(f"{meta}/{rid}_latest.json"))
            for f in d["files"]:
                if f["key"] in keys:
                    url = f"https://zenodo.org/api/records/{rid}/files/{f['key']}/content"
                    try:
                        names = remote_zip_listing(url, f["size"])
                    except Exception as e:  # noqa: BLE001
                        out[f"{rid}/{f['key']}"] = {"error": repr(e)}
                        continue
                    files = [(n, s) for n, s in names if not n.endswith("/")]
                    top = collections.Counter(n.split("/")[1] if n.count("/") > 1 else n.split("/")[0] for n, _ in files)
                    out[f"{rid}/{f['key']}"] = {"entries": len(files), "uncompressed_bytes": sum(s for _, s in files),
                                                "extensions": dict(collections.Counter(os.path.splitext(n)[1] or "(none)" for n, _ in files)),
                                                "top_level_groups": len(top),
                                                "site_prefix_counts": dict(collections.Counter(re.sub(r"\d+$", "", os.path.splitext(os.path.basename(n))[0]) for n, _ in files)),
                                                "non_csv_members": [n for n, _ in files if not n.endswith(".csv")][:10],
                                                "sample_paths": [n for n, _ in files[:12]]}
    R["free_living_inventory"] = out


# ----------------------------------------------------------------------------- main
def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, set):
        return sorted(o)
    return o


def main():
    os.makedirs(OUT, exist_ok=True)
    manifest()
    audit_adl()
    per_ca, diag = audit_ca()
    audit_ce(diag)
    audit_free_living()
    R["split"] = {"file": "data/splits/split_v0.csv",
                  "counts": dict(collections.Counter(f"{k[0]}:{v[1]}" for k, v in SPLIT.items()))}
    R["generated"] = datetime.now().isoformat(timespec="seconds")
    with open(os.path.join(OUT, "audit_results.json"), "w") as f:
        json.dump(jsonable(R), f, indent=1)
    with open(os.path.join(OUT, "dev_examples.txt"), "w") as f:
        f.write("Representative raw records - DEV split participants only (split_v0.csv)\n\n")
        f.write("\n".join(EXAMPLES))
    print("wrote", os.path.join(OUT, "audit_results.json"))
    print("wrote", os.path.join(OUT, "dev_examples.txt"))


if __name__ == "__main__":
    main()
