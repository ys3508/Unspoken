#!/usr/bin/env python3
"""Unspoken - the one-time final evaluation of Study A (tasks 1-8 online error detection) and Study B
(CA tasks 9-16 first-prompt anticipation). Frozen artefacts: data/final/frozen_config.json.

  python scripts/evaluate_final.py --dry-run-dev
        Whole pipeline on DEVELOPMENT data (each person scored by the fold model that did not train on it).
        Mechanical check only; outputs under data/final/dryrun/, labelled DRY RUN.

  python scripts/evaluate_final.py --authorize-holdout
        THE holdout evaluation. Refuses unless: the flag is given, HEAD is exactly at tag evaluation-v1,
        tracked files are unmodified, and every frozen artefact matches its SHA-256 in frozen_config.json.
        A repeated holdout run is refused (and logged) unless --acknowledge-repeat is given, in which
        case it is recorded as a REPEAT in data/final/execution_log.jsonl.

  python scripts/evaluate_final.py llm --authorize-holdout [--confirm | --offline]
        Owner-run LLM comparison on a common seeded holdout subset (three frozen prompts, total project
        cap USD 20 minus development spend). Without --confirm: plan and cost only. Same guards.
  python scripts/evaluate_final.py llm-merge --authorize-holdout
        Adds the LLM scores to the Study A retrospective table on the subset (no holdout file re-read).
  python scripts/evaluate_final.py llm --dry-run-dev --offline
        Subset plan on development data, no network.

Holdout records are read only through unspoken_data.load_instances / load_ca_activities, called from this
file, which enforce the lock (flag + this script + tag evaluation-v1).
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import hmac
import json
import math
import os
import pickle
import random
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate as E  # noqa: E402
import final_pipeline as F  # noqa: E402
import m5_features as M  # noqa: E402
import phase2_cv as P  # noqa: E402
import phase2c_cv as C  # noqa: E402
import studyb as B  # noqa: E402
import studyb_eval as SE  # noqa: E402
import unspoken_data as U  # noqa: E402

FINAL = os.path.join(U.ROOT, "data", "final")
CONFIG = os.path.join(FINAL, "frozen_config.json")
LOG = os.path.join(FINAL, "execution_log.jsonl")
SALT = os.path.join(FINAL, ".id_salt")          # git-ignored
ASSIGNMENT = os.path.join(FINAL, "holdout_fold_assignment.csv")   # fixed before evaluation, IDs only
TAG = "evaluation-v1"
TAG_EXT = "evaluation-v1-llm-ext"     # amendment 5: holdout LLM extension only
SEED = 20261202
NB = 2000
GRID = list(range(0, 560, 10)) + [558]
ROBUSTNESS = {"drop_I_SS": ("I", "SS"), "drop_D": ("D",), "drop_P_A": ("P", "A"), "drop_MA": ("MA",),
              "delete_10pct": 0.10, "delete_30pct": 0.30}
ROBUST_METHODS = ("M0", "M2", "M3")
MUTABLE = {"data/final/execution_log.jsonl"}   # the only tracked file allowed to differ from the tag


class RefusedError(RuntimeError):
    pass


# ----------------------------------------------------------------------------- guards
def git(*args):
    return subprocess.run(["git", "-C", U.ROOT, *args], capture_output=True, text=True)


def sha256(path):
    return F.sha256_file(path)


def check_tag_and_flag(authorize, tag=None, required=None):
    required = required or TAG
    tag = tag if tag is not None else U._git_tag_at_head()
    if authorize is not True:
        raise RefusedError("refused: --authorize-holdout not given")
    if tag != required:
        raise RefusedError(f"refused: HEAD must be exactly at tag {required} (got {tag!r})")


def check_clean_tree():
    out = git("status", "--porcelain", "--untracked-files=no").stdout.splitlines()
    dirty = [ln[3:] for ln in out if ln[3:] not in MUTABLE]
    if dirty:
        raise RefusedError(f"refused: tracked files modified since the tag: {dirty}")


def verify_frozen(config_path=CONFIG, root=U.ROOT):
    """Every frozen artefact (feature code, evaluation code, models, thresholds, manifests, lock file)
    must match its SHA-256 in frozen_config.json."""
    if not os.path.exists(config_path):
        raise RefusedError("refused: frozen_config.json missing")
    cfg = json.load(open(config_path))
    bad = []
    for f, h in cfg["hashes"].items():
        p = os.path.join(root, f)
        if not os.path.exists(p) or sha256(p) != h:
            bad.append(f)
    if bad:
        raise RefusedError(f"refused: frozen artefacts changed or missing: {bad}")
    return cfg


def read_log(path=LOG):
    return [json.loads(x) for x in open(path)] if os.path.exists(path) else []


def log(entry, path=LOG):
    entry = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "head": git("rev-parse", "HEAD").stdout.strip(), **entry}
    with open(path, "a") as fh:
        fh.write(json.dumps(entry) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return entry


def check_repeat(kind, acknowledge, path=LOG):
    prior = [e for e in read_log(path) if e.get("kind") == kind and e.get("event") == "started"]
    if prior and not acknowledge:
        log({"kind": kind, "event": "refused_repeat", "prior_starts": len(prior)}, path)
        raise RefusedError(f"refused: a {kind} run was already started {len(prior)} time(s) "
                           f"(first at {prior[0]['time']}); pass --acknowledge-repeat to run again as a logged REPEAT")
    return len(prior)


def hid(x):
    """Salted hash of an identifier for published per-instance outputs (salt is git-ignored)."""
    if not os.path.exists(SALT):
        os.makedirs(FINAL, exist_ok=True)
        with open(SALT, "wb") as fh:
            fh.write(os.urandom(32))
    return hmac.new(open(SALT, "rb").read(), x.encode(), hashlib.sha256).hexdigest()[:16]


def assign5(person):
    return int(hashlib.sha256(f"{SEED}|{person}".encode()).hexdigest(), 16) % 5


def clean(o):
    return SE.clean(o)


def load_assignment(path=ASSIGNMENT):
    """Saved holdout fold assignment (SHA-256 of seed|person mod 5; no outcome or diagnosis used)."""
    a = {r["person_id"]: int(r["fold"]) for r in csv.DictReader(open(path))}
    bad = [p for p, f in a.items() if f != assign5(p)]
    if bad:
        raise RefusedError(f"refused: saved fold assignment differs from the seeded rule for {bad}")
    return a


def dead_folds(thr, study):
    """budget -> method -> folds whose threshold lies above every out-of-fold reference maximum
    (reference rate 0: the fold model cannot alert at that budget on its own reference)."""
    out = {}
    for m, v in thr[study].items():
        for f, x in v["folds"].items():
            for b, th in x["thresholds"].items():
                if th > max(x["reference"]):
                    out.setdefault(int(b), {}).setdefault(m, []).append(int(f))
    return out


# ----------------------------------------------------------------------------- Study A
def score_a(insts, thr, sensors, fold_of_person, methods=None):
    """Every method's tick scores: raw (for frozen thresholds) and r (rank among the fold model's reference)."""
    ds = F.build_ds(insts, sensors)
    ev = M.event_cache_from_instances(insts, ds["sensors"])
    Fm = M.first_matrix(ds, ev)
    fold = np.array([fold_of_person(m["person"]) for m in ds["meta"]])
    out = {}
    for method, info in thr["A"].items():
        if methods is not None and method not in methods:
            continue
        rawv = np.zeros(len(ds["tick_t"]))
        rn = np.zeros(len(ds["tick_t"]))
        th = {}
        for f, fi in info["folds"].items():
            f = int(f)
            mdl = pickle.load(open(os.path.join(U.ROOT, fi["model"]), "rb"))
            ks = np.nonzero(fold == f)[0]
            rows = [r for k in ks for r in ds["inst_rows"][int(k)]]
            if rows:
                s = C.raw_any(mdl, ds, ev, Fm, rows)
                rawv[rows] = s
                rn[rows] = F.rank_normalise(s, np.array(fi["reference"]))
            for k in ks:
                th[ds["meta"][int(k)]["iid"]] = fi["thresholds"]
        out[method] = {"raw": rawv, "r": rn, "thr": th}
    return ds, out


def alerts_a(ds, sc, budget):
    al = {}
    for k, m in enumerate(ds["meta"]):
        t = sc["thr"][m["iid"]][str(budget)]
        a = None
        for r in ds["inst_rows"][k]:
            if sc["raw"][r] >= t:
                a = float(ds["tick_t"][r])
                break
        al[m["iid"]] = a
    return al


def paired_indicator(instances, ind_a, ind_b, nb=NB):
    """Paired participant-clustered CI of mean(ind_a) - mean(ind_b) over `instances`."""
    persons = sorted({i.person_id for i in instances})
    pix = {p: j for j, p in enumerate(persons)}
    A = np.zeros((len(persons), 3))
    for i in instances:
        A[pix[i.person_id]] += (ind_a[i.instance_id], ind_b[i.instance_id], 1)
    rng = np.random.default_rng(SEED)
    d = []
    for _ in range(nb):
        S = A[rng.integers(0, len(persons), len(persons))].sum(0)
        d.append((S[0] - S[1]) / S[2])
    tot = A.sum(0)
    return {"diff": float((tot[0] - tot[1]) / tot[2]), "ci": [float(np.quantile(d, .025)), float(np.quantile(d, .975))]}


def within(al, inst, s):
    a = al.get(inst.instance_id)
    return int(a is not None and inst.first_onset is not None and inst.first_onset <= a <= inst.first_onset + s)


def band_table(scores, y, persons, nb=NB):
    """Review bands by rank within the evaluated set: top 10% / next 20% / rest (frozen rule)."""
    order = np.argsort(-scores, kind="stable")
    band = np.empty(len(y), dtype=object)
    n = len(y)
    band[order[: int(math.ceil(0.10 * n))]] = "review_first"
    band[order[int(math.ceil(0.10 * n)): int(math.ceil(0.30 * n))]] = "review_next"
    band[order[int(math.ceil(0.30 * n)):]] = "routine"
    out = {}
    up = sorted(set(persons))
    pidx = {p: np.nonzero(persons == p)[0] for p in up}
    rng = np.random.default_rng(SEED)
    draws = collections.defaultdict(list)
    for _ in range(nb):
        ix = np.concatenate([pidx[up[j]] for j in rng.integers(0, len(up), len(up))])
        for b in ("review_first", "review_next", "routine"):
            m = band[ix] == b
            if m.any():
                draws[b].append(y[ix][m].mean())
    for b in ("review_first", "review_next", "routine"):
        m = band == b
        out[b] = {"n": int(m.sum()), "n_error": int(y[m].sum()), "error_rate": float(y[m].mean()) if m.any() else None,
                  "ci": [float(np.quantile(draws[b], .025)), float(np.quantile(draws[b], .975))] if draws[b] else None}
    return out, band


def robustness_variant(insts, name):
    spec = ROBUSTNESS[name]
    out = []
    rng = random.Random(SEED)
    for a in insts:
        b = U.ActivityInstance(a.person, a.ce, a.task, a.diag, a.split, a.folder, a.duration, list(a.events), list(a.errors))
        if isinstance(spec, tuple):
            b.events = [e for e in a.events if U.sensor_prefix(e.sensor) not in spec]
        else:
            b.events = [e for e in a.events if rng.random() >= spec]
        out.append(b)
    return out


def evaluate_study_a(insts, cfg, thr, sensors, fold_of_person, exposed, llm_scores=None, robustness=True, nb=NB):
    import phase2c_analyse as PA  # retro_table (S2), unchanged from Phase 2c
    ds, sc = score_a(insts, thr, sensors, fold_of_person)
    methods = list(thr["A"])
    headline = cfg["studyA"]["headline"]
    A = {a: P.instances_for(ds, a) for a in P.ANALYSES}
    A["optionB"] = [i for i in A["primary"] if (i.person_id, int(i.instance_id.split("-t")[1])) not in exposed]
    al = {m: {b: alerts_a(ds, sc[m], b) for b in (5, 10, 20)} for m in methods}
    res = {"headline_method": headline, "counts": {a: {"positives": sum(i.positive for i in v), "error_free": sum(not i.positive for i in v),
                                                       "persons": len({i.person_id for i in v})} for a, v in A.items()}}
    # primary endpoint, all methods, budgets; three outcome shares; achieved burden; CIs
    res["primary"] = {}
    for m in methods:
        res["primary"][m] = {}
        for b in (5, 10, 20):
            r = E.metrics_from_alerts(A["primary"], al[m][b])
            r["ci"] = E.cluster_bootstrap_alerts(A["primary"], al[m][b], n_boot=nb)
            res["primary"][m][b] = r
    res["headline"] = res["primary"][headline][10]
    # prespecified sensitivity analyses (protocol-v1): Option B, variant (a), variant (b), all participants
    res["sensitivity_analyses"] = {a: {m: E.metrics_from_alerts(A[a], al[m][10]) for m in methods}
                                   for a in ("optionB", "var_a", "var_b", "all")}
    for a in ("optionB", "var_a", "var_b", "all"):
        res["sensitivity_analyses"][a][headline]["ci"] = E.cluster_bootstrap_alerts(A[a], al[headline][10], n_boot=nb)
    # time-to-detection curves
    res["curves_10"] = {m: E.curve_from_alerts(A["primary"], al[m][10], GRID) for m in methods}
    pos = [i for i in A["primary"] if i.positive]
    res["share_observation_shorter"] = [{"s": s, "share": sum(1 for i in pos if i.end - i.first_onset < s) / len(pos)} for s in GRID] if pos else []
    # by task and diagnosis group
    meta = {m["iid"]: m for m in ds["meta"]}
    res["by_task"] = {}
    for tk in range(1, 9):
        sub = [i for i in A["primary"] if i.task == tk]
        res["by_task"][tk] = {"reportable": E.subgroup_reportable(sub), "positives": sum(i.positive for i in sub),
                              "error_free": sum(not i.positive for i in sub),
                              **{m: E.metrics_from_alerts(sub, al[m][10]) for m in methods}}
    res["by_diag_group"] = {}
    for g, f in SE.DIAG_GROUPS.items():
        sub = [i for i in A["primary"] if f(meta[i.instance_id]["diag"])]
        res["by_diag_group"][g] = {"reportable": E.subgroup_reportable(sub), **{m: E.metrics_from_alerts(sub, al[m][10]) for m in methods}}
    # S1: M3 vs M1, F(60) at 10/100, all eligible positives in the denominator
    ia = {i.instance_id: within(al["M3"][10], i, 60) for i in pos}
    ib = {i.instance_id: within(al["M1"][10], i, 60) for i in pos}
    res["S1"] = {"F60_M3_minus_M1": paired_indicator(pos, ia, ib, nb),
                 "shown_with": {m: {k: res["primary"][m][10][k] for k in ("unmatched_alerts_per_100", "sensitivity", "early_alert_rate")}
                                for m in ("M1", "M3")},
                 "descriptive_F": {m: {s: float(np.mean([within(al[m][10], i, s) for i in pos])) for s in (30, 120, 300)} for m in ("M1", "M3")}}
    res["S1"]["supported"] = res["S1"]["F60_M3_minus_M1"]["ci"][0] > 0
    # S2 and the retrospective table (finished activities, primary)
    inst_k = [k for k, m in enumerate(ds["meta"]) if m["labs"]["primary"][0] in ("positive", "negative")]
    y = np.array([ds["meta"][k]["labs"]["primary"][0] == "positive" for k in inst_k], int)
    persons = np.array([ds["meta"][k]["person"] for k in inst_k])
    task = np.array([ds["meta"][k]["task"] for k in inst_k])
    dur = np.array([ds["meta"][k]["duration"] for k in inst_k])
    clf = pickle.load(open(os.path.join(U.ROOT, thr["A_baselines"]["task_plus_duration_model"]), "rb"))
    prior = {int(k): v for k, v in thr["A_baselines"]["task_prior"].items()}
    scores = {"random": np.random.default_rng(SEED).random(len(inst_k)), "duration": dur,
              "task_prior": np.array([prior[int(t)] for t in task]),
              "task_plus_duration": F.predict_task_duration(clf, ds, inst_k)}
    for m in methods:
        scores[f"{m}_final"] = np.array([sc[m]["r"][ds["inst_rows"][k][-1]] for k in inst_k])
    pairs = ["M2_final - task_prior", "M2_final - task_plus_duration"]
    res["S2_retrospective"] = PA.retro_table(scores, y, persons, pairs, nb=nb)
    s2 = res["S2_retrospective"]["paired"]
    res["S2_supported"] = {b: s2[f"M2_final - {b}"]["auroc"]["ci"][0] > 0 for b in ("task_prior", "task_plus_duration")}
    res["review_bands"], band = band_table(scores["task_plus_duration"], y, persons, nb)
    res["review_bands_M2_final"], _ = band_table(scores["M2_final"], y, persons, nb)
    dead = dead_folds(thr, "A")
    res["folds_unable_to_alert"] = dead or "none: every Study A fold model can alert at budgets 5, 10 and 20"
    if dead:   # same rule as Study B (owner's pre-evaluation change 3)
        res["restricted_excluding_unable_folds"] = {}
        for b, mm in dead.items():
            excl = sorted({f for fs in mm.values() for f in fs})
            sub = [i for i in A["primary"] if fold_of_person(i.person_id) not in excl]
            res["restricted_excluding_unable_folds"][b] = {"excluded_folds": excl, **{m: E.metrics_from_alerts(sub, al[m][b]) for m in methods}}
    if llm_scores is not None:
        res["llm"] = llm_scores
    else:
        res["llm"] = "incomplete: the owner has not run the LLM comparison"
    if robustness:
        res["robustness_10"] = {}
        for name in ROBUSTNESS:
            ds2, sc2 = score_a(robustness_variant(insts, name), thr, sensors, fold_of_person, ROBUST_METHODS)
            A2 = P.instances_for(ds2, "primary")
            res["robustness_10"][name] = {m: {k: v for k, v in E.metrics_from_alerts(A2, alerts_a(ds2, sc2[m], 10)).items()
                                              if k in ("sensitivity", "early_alert_rate", "missed_error_rate", "unmatched_alerts_per_100")}
                                          for m in ROBUST_METHODS}
    per = []
    for k, m in enumerate(ds["meta"]):
        lab = m["labs"]["primary"][0]
        row = {"activity": hid(m["iid"]), "person": hid(m["person"]), "task": m["task"],
               "diag_group": "codes_1_2" if m["diag"] in (1, 2) else "others", "label_primary": lab,
               "first_onset_s": m["labs"]["primary"][1], "duration_s": round(m["duration"], 1)}
        for mm in methods:
            a = al[mm][10][m["iid"]]
            row[f"{mm}_alert_s_at10"] = a
            row[f"{mm}_outcome_at10"] = (E.outcome(E.Instance(m["iid"], m["person"], m["task"], lab == "positive", m["labs"]["primary"][1], m["duration"]), a)
                                         if lab in ("positive", "negative") else "excluded")
        per.append(row)
    internal = {"iid": np.array([ds["meta"][k]["iid"] for k in inst_k]), "y": y, "persons": persons, "task": task, **scores}
    return res, per, internal


# ----------------------------------------------------------------------------- Study B
def evaluate_study_b(acts, cfg, thr, sensors, fold_of_person, nb=NB):
    kept = cfg["studyB"]["kept_tasks"]
    el = B.eligible(acts, kept)
    ds = B.build_ds(el, sensors)
    fold = np.array([fold_of_person(m["person"]) for m in ds["meta"]])
    rec, al, group = {}, {}, {}
    for method, info in thr["B"].items():
        rawv = np.zeros(len(ds["tick_t"]))
        rn = np.zeros(len(ds["tick_t"]))
        th = {}
        for f, fi in info["folds"].items():
            f = int(f)
            mdl = pickle.load(open(os.path.join(U.ROOT, fi["model"]), "rb"))
            ks = np.nonzero(fold == f)[0]
            rows = [r for k in ks for r in ds["inst_rows"][int(k)]]
            if rows:
                s = B.raw(mdl, ds, rows)
                rawv[rows] = s
                rn[rows] = F.rank_normalise(s, np.array(fi["reference"]))
            for k in ks:
                th[ds["meta"][int(k)]["iid"]] = fi["thresholds"]
        rec[method] = B.records(ds, rn)
        al[method] = {b: B.raw_threshold_alerts(ds, rawv, th, b) for b in (5, 10, 20)}
        group[method] = {m["iid"]: int(fold[k]) for k, m in enumerate(ds["meta"])}
    methods = list(thr["B"])
    res = {"cohort": {"exclusions": B.exclusion_table(acts, kept), "kept_tasks": kept,
                      "eligible": {"activities": len(ds["meta"]), "prompted": sum(m["prompted"] for m in ds["meta"]),
                                   "unprompted": sum(not m["prompted"] for m in ds["meta"]), "persons": len({m["person"] for m in ds["meta"]})},
                      "ticks": int(len(ds["y"])), "positive_ticks": int(ds["y"].sum())},
           **SE.report(rec, al, methods, cfg["studyB"]["selected"], kept, group=group, n_boot=nb)}
    res["headline"] = res["online"][cfg["studyB"]["selected"]][10]
    # prespecified before evaluation (owner's change 2): fold models that cannot alert at a budget
    dead = dead_folds(thr, "B")
    res["folds_unable_to_alert"] = {b: v for b, v in dead.items()}
    excl = sorted({f for fs in dead.get(10, {}).values() for f in fs})
    res["restricted_analysis"] = {"rule": "exclude participants assigned to any fold whose model cannot alert at budget 10 "
                                          "(P0/P1 fold 1), from every compared method", "excluded_folds": excl}
    if excl:
        keep = {m: [x for x in rec[m] if group[m][x["iid"]] not in excl] for m in methods}
        rr = SE.report(keep, al, methods, cfg["studyB"]["selected"], kept, group=group, n_boot=nb)
        res["restricted_analysis"].update({"n_activities": len(keep[methods[0]]), "n_persons": len({x["person"] for x in keep[methods[0]]}),
                                           "online": rr["online"], "paired_vs_P1": rr["paired_vs_P1"], "by_task": rr["by_task"]})
    all_dead_5 = [m for m, fs in dead.get(5, {}).items() if len(fs) == len(thr["B"][m]["folds"])]
    res["budget5_note"] = (f"{all_dead_5} cannot alert at budget 5 in any fold; comparisons with them at budget 5 are not interpretable"
                           if all_dead_5 else None)
    claim = {}
    for m in ("P2", "P3"):
        full = res["paired_vs_P1"][m][10]["sensitivity"]["ci"][0] > 0
        restr = bool(excl) and res["restricted_analysis"]["paired_vs_P1"][m][10]["sensitivity"]["ci"][0] > 0
        claim[m] = {"full_ci_excludes_0": full, "restricted_ci_excludes_0": restr, "advantage_over_P1_claimed": full and restr}
    res["advantage_rule"] = {"rule": "an advantage of P2 or P3 over P1 (sensitivity at 10/100) is claimed only if the paired CI "
                                     "excludes 0 in favour of it in BOTH the full and the restricted analysis", **claim}
    per = []
    for x in rec[methods[0]]:
        row = {"activity": hid(x["iid"]), "person": hid(x["person"]), "task": x["task"],
               "diag_group": "codes_1_2" if x["diag"] in (1, 2) else "others", "prompted": x["prompted"],
               "first_prompt_s": x["p"], "n_ticks": len(x["ticks"])}
        for m in methods:
            a = al[m][10][x["iid"]]
            row[f"{m}_alert_s_at10"] = a
            row[f"{m}_outcome_at10"] = SE.outcome(x["prompted"], x["p"], a)
        per.append(row)
    return res, per


# ----------------------------------------------------------------------------- outputs
def write_rows(path, rows):
    if not rows:
        return
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def run(mode, acknowledge_repeat=False, robustness=True, nb=NB, out_dir=None):
    """mode: 'holdout' (guarded) or 'dry_run_dev'."""
    if mode == "holdout":
        check_tag_and_flag(True)
        check_clean_tree()
    cfg = verify_frozen()
    thr = json.load(open(os.path.join(FINAL, "thresholds.json")))
    sensors = json.load(open(os.path.join(FINAL, "sensor_lists.json")))
    out_dir = out_dir or os.path.join(FINAL, "holdout" if mode == "holdout" else "dryrun")
    os.makedirs(os.path.join(out_dir, "internal"), exist_ok=True)
    if mode == "holdout":
        n_prior = check_repeat("holdout", acknowledge_repeat)
        log({"kind": "holdout", "event": "started", "repeat": n_prior > 0, "config_sha256": sha256(CONFIG)})
        insts = U.load_instances("holdout", authorize_holdout=True)
        acts, sess = U.load_ca_activities("holdout", authorize_holdout=True)
        saved = load_assignment()
        missing = sorted(({a.person for a in insts} | {a.person for a in acts}) - set(saved))
        if missing:
            raise RefusedError(f"refused: holdout persons missing from the saved fold assignment: {missing}")
        fold_of_person = saved.__getitem__
        exposed = {(p, t) for p, t, _ in U.listing_exposed_instances()}
        files = sorted({os.path.join(U.CE_RAW, a.ce + ".txt") for a in insts} |
                       {os.path.join(U.CA_DATA, src + ".txt") for p, src in U.ca_person_list("holdout")
                        if p not in U.load_quarantine() and os.path.exists(os.path.join(U.CA_DATA, src + ".txt"))})
        log({"kind": "holdout", "event": "input_hashes", "files": {os.path.relpath(f, U.ROOT): sha256(f) for f in files}})
    else:
        log({"kind": "dry_run_dev", "event": "started", "config_sha256": sha256(CONFIG)})
        insts = U.load_instances("dev")
        acts, sess = U.load_ca_activities("dev")
        ds_a = P.load_ds()
        _, fo_a = C.outer_folds(ds_a)
        fa = {m["person"]: int(fo_a[k]) for k, m in enumerate(ds_a["meta"])}
        dsb = pickle.load(open(os.path.join(B.OUT, "studyb_dev_ds.pkl"), "rb"))
        _, fo_b = B.outer_folds(dsb)
        fb = {m["person"]: int(fo_b[k]) for k, m in enumerate(dsb["meta"])}
        exposed = set()
        insts = [a for a in insts if a.person in fa]
        fold_of_person = None
    llm = None
    llm_path = os.path.join(out_dir, "internal", "llm_merge.json")
    if os.path.exists(llm_path):
        llm = json.load(open(llm_path))
    ra, pa, internal = evaluate_study_a(insts, cfg, thr, sensors["studyA_sensors"],
                                        fold_of_person or (lambda p: fa[p]), exposed, llm, robustness, nb)
    rb, pb = evaluate_study_b(acts, cfg, thr, sensors["studyB_sensors"],
                              fold_of_person or (lambda p: fb.get(p, assign5(p))), nb)
    rb["sessions"] = sess
    label = "HOLDOUT (evaluation-v1)" if mode == "holdout" else "DRY RUN on development data - mechanical check, not a result"
    json.dump(clean({"label": label, "studyA": ra}), open(os.path.join(out_dir, "results_studyA.json"), "w"), indent=1)
    json.dump(clean({"label": label, "studyB": rb}), open(os.path.join(out_dir, "results_studyB.json"), "w"), indent=1)
    write_rows(os.path.join(out_dir, "per_instance_studyA.csv"), pa)
    write_rows(os.path.join(out_dir, "per_instance_studyB.csv"), pb)
    np.savez_compressed(os.path.join(out_dir, "internal", "retro_scores.npz"), **internal)
    log({"kind": mode if mode == "holdout" else "dry_run_dev", "event": "completed", "out_dir": os.path.relpath(out_dir, U.ROOT)})
    h = ra["headline"]
    hb = rb["headline"]
    print(label)
    print(f"Study A headline {ra['headline_method']} @10: sensitivity {h['sensitivity']:.3f} {np.round(h['ci']['sensitivity'], 3)} "
          f"achieved {h['unmatched_alerts_per_100']:.1f}/100; early {h['early_alert_rate']:.3f} missed {h['missed_error_rate']:.3f}")
    print(f"Study B headline {rb['selected']} @10: sensitivity {hb['sensitivity']:.3f} {np.round(hb['ci']['sensitivity'], 3)} "
          f"achieved {hb['unmatched_per_100']:.1f}/100")
    return ra, rb


# ----------------------------------------------------------------------------- LLM (owner-run)
def llm_pool(insts):
    """Primary, Option A eligible activities in a seeded task x label order (labels order the pool only)."""
    strata = {}
    for a in insts:
        lab, _, _ = U.classify(a, "primary", "primary")
        if lab in ("positive", "negative"):
            strata.setdefault((a.task, lab), []).append(a)
    rng = np.random.default_rng(SEED)
    keyed = []
    for key in sorted(strata):
        lst = sorted(strata[key], key=lambda a: a.iid)
        for rank, j in enumerate(rng.permutation(len(lst))):
            keyed.append(((rank + 0.5) / len(lst), key, lst[j]))
    keyed.sort(key=lambda x: (x[0], x[1]))
    return [a for _, _, a in keyed]


def llm_cap():
    st = os.path.join(U.ROOT, "data", "phase2c", "llm_batch.json")
    spent = json.load(open(st)).get("cost_usd") if os.path.exists(st) else None
    dev = spent if spent is not None else 8.0     # the development cap stays reserved until it is spent
    return max(0.0, 20.0 - dev), spent


def llm(mode, confirm=False, offline=False):
    import run_llm_baseline as L
    out_dir = os.path.join(FINAL, "holdout" if mode == "holdout" else "dryrun", "internal")
    os.makedirs(out_dir, exist_ok=True)
    state = os.path.join(out_dir, "llm_batch.json")
    results = os.path.join(out_dir, "llm_results.jsonl")
    if mode == "holdout":
        check_tag_and_flag(True)
        check_clean_tree()
        verify_frozen()
        if confirm:
            check_repeat("llm_holdout", False)
        insts = U.load_instances("holdout", authorize_holdout=True)
    else:
        if confirm:
            raise RefusedError("refused: no LLM call on development data from evaluate_final.py")
        verify_frozen()
        insts = U.load_instances("dev")
    cap, spent = llm_cap()
    pool = llm_pool(insts)
    cl = None if offline else L.client()
    if cl is None:
        ratio = 0.5
        print("offline: tokens/char ratio placeholder 0.5 (no API call)")
    else:
        model_id = L.check_model(cl)
        tok = chars = 0
        worst = 0.0
        for a in pool[:L.PILOT]:
            for c in "ABC":
                r = L.build_request(c, a)
                n = L.count(cl, r)
                ch = len(r["system"]) + len(r["messages"][0]["content"])
                tok, chars, worst = tok + n, chars + ch, max(worst, n / ch)
        ratio = worst * L.MARGIN
    cost = L.estimate(pool, ratio)
    n = max([i + 1 for i, c in enumerate(cost) if c <= cap] or [0])
    sub = pool[:n]
    print(f"LLM {mode}: cap USD {cap:.2f} (total 20 minus development {'spent ' + format(spent, '.2f') if spent is not None else 'reserve 8.00'}); "
          f"subset {n} of {len(pool)} activities, worst case USD {cost[n - 1] if n else 0:.2f}; prompt hash {L.prompt_hash()}")
    if not confirm or cl is None:
        return sub
    log({"kind": "llm_holdout", "event": "started", "n_subset": n, "cap_usd": cap, "prompt_hash": L.prompt_hash()})
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request
    reqs = []
    for a in sub:
        for c in "ABC":
            r = L.build_request(c, a)
            r["model"] = model_id
            reqs.append(Request(custom_id=f"{c}__{a.iid}", params=MessageCreateParamsNonStreaming(**r)))
    b = cl.messages.batches.create(requests=reqs)
    json.dump({"batch_id": b.id, "model_id": model_id, "subset": [a.iid for a in sub], "prompt_hash": L.prompt_hash(),
               "cap_usd": cap}, open(state, "w"), indent=1)
    L.STATE, L.RESULTS = state, results     # poll/save into the holdout folder, never the development files
    L.poll_and_save(cl)
    log({"kind": "llm_holdout", "event": "completed"})
    return sub


def llm_merge(mode):
    """LLM conditions A/B/C next to every other method on the subset; uses the saved holdout scores."""
    import phase2c_analyse as PA
    base = os.path.join(FINAL, "holdout" if mode == "holdout" else "dryrun", "internal")
    if mode == "holdout":
        check_tag_and_flag(True)
        verify_frozen()
    rows = [json.loads(x) for x in open(os.path.join(base, "llm_results.jsonl"))]
    st = json.load(open(os.path.join(base, "llm_batch.json")))
    z = np.load(os.path.join(base, "retro_scores.npz"), allow_pickle=True)
    iid = list(z["iid"])
    sc = {c: {} for c in "ABC"}
    for r in rows:
        p = r.get("parsed")
        if r["result_type"] == "succeeded" and isinstance(p, dict) and isinstance(p.get("review_score"), (int, float)):
            sc[r["condition"]][r["iid"]] = float(p["review_score"])
    common = [i for i in st["subset"] if all(i in sc[c] for c in "ABC")]
    ix = np.array([iid.index(i) for i in common])
    scores = {k: z[k][ix] for k in z.files if k not in ("iid", "y", "persons", "task")}
    for c in "ABC":
        scores[f"LLM_{c}"] = np.array([sc[c][i] for i in common])
    pairs = [f"LLM_{c} - {b}" for c in "ABC" for b in ("task_plus_duration", "task_prior")] + ["LLM_B - LLM_A", "LLM_C - LLM_B"]
    out = PA.retro_table(scores, z["y"][ix], z["persons"][ix], pairs)
    out.update({"n_subset": len(st["subset"]), "n_common_scored": len(common), "cost_usd": st.get("cost_usd")})
    json.dump(clean(out), open(os.path.join(base, "llm_merge.json"), "w"), indent=1)
    print("LLM merged on", len(common), "activities; rerun the evaluation is NOT needed: llm_merge.json is the LLM table")


# ----------------------------------------------------------------------------- amendment 5: holdout LLM extension
EXT_KIND = "llm_holdout_extension"      # a separate owner-run step, never a repeat of "llm_holdout"
EXT_EXPECTED = 158                      # primary holdout activities not in the 302-activity subset (amendment 5)
EXT_SANITY_USD = 10.0                   # sanity check only: abort if the worst-case estimate exceeds it
HOLD_INT = os.path.join(FINAL, "holdout", "internal")
EXT_STATE = os.path.join(HOLD_INT, "llm_ext_batch.json")
EXT_RESULTS = os.path.join(HOLD_INT, "llm_ext_results.jsonl")


def plan_extension(pool_iids, prior_subset, prior_custom_ids, expected=EXT_EXPECTED):
    """Activities to score in the extension: only those with no existing response in any condition.
    Refuses if the earlier subset is not the leading prefix of the pool, if any request would repeat an
    existing one, or if the count differs from the amendment."""
    if list(pool_iids[:len(prior_subset)]) != list(prior_subset):
        raise RefusedError("refused: the earlier holdout LLM subset is not the leading prefix of llm_pool")
    scored = {cid.split("__", 1)[1] for cid in prior_custom_ids}
    rest = [i for i in pool_iids if i not in scored and i not in set(prior_subset)]
    clash = [f"{c}__{i}" for i in rest for c in "ABC" if f"{c}__{i}" in prior_custom_ids]
    if clash:
        raise RefusedError(f"refused: {len(clash)} extension requests already have a response")
    if len(rest) != expected:
        raise RefusedError(f"refused: {len(rest)} activities remain, amendment 5 expects {expected}")
    return rest


def _prior_llm():
    st = json.load(open(os.path.join(HOLD_INT, "llm_batch.json")))
    rows = [json.loads(x) for x in open(os.path.join(HOLD_INT, "llm_results.jsonl"))]
    return st, rows


def llm_extend(confirm=False, offline=False):
    import run_llm_baseline as L
    check_tag_and_flag(True, required=TAG_EXT)
    check_clean_tree()
    verify_frozen()
    prior, prior_rows = _prior_llm()
    if prior.get("prompt_hash") != L.prompt_hash() or any(r.get("prompt_hash") != L.prompt_hash() for r in prior_rows):
        raise RefusedError("refused: prompt hash differs from the earlier holdout LLM run")
    if os.path.exists(EXT_RESULTS):
        raise RefusedError("refused: extension results already exist; nothing is resubmitted")
    if confirm:
        check_repeat(EXT_KIND, False)        # never acknowledged: a second extension start is refused
    insts = U.load_instances("holdout", authorize_holdout=True)
    pool = llm_pool(insts)
    rest_ids = plan_extension([a.iid for a in pool], prior["subset"], {r["custom_id"] for r in prior_rows})
    by = {a.iid: a for a in pool}
    rest = [by[i] for i in rest_ids]
    cl = None if offline else L.client()
    if cl is None:
        ratio = 0.5
        print("offline: tokens/char ratio placeholder 0.5 (no API call)")
    else:
        model_id = L.check_model(cl)
        if model_id != prior["model_id"]:
            raise RefusedError(f"refused: model {model_id!r} differs from the earlier run's {prior['model_id']!r}")
        worst = 0.0
        for a in rest[:L.PILOT]:
            for c in "ABC":
                r = L.build_request(c, a)
                worst = max(worst, L.count(cl, r) / (len(r["system"]) + len(r["messages"][0]["content"])))
        ratio = worst * L.MARGIN
    total = L.estimate(rest, ratio)[-1]
    print(f"LLM holdout extension (amendment 5): {len(rest)} activities x 3 conditions = {3 * len(rest)} requests, "
          f"{len({a.person for a in rest})} persons; already scored {len(prior['subset'])} (not resubmitted); "
          f"worst case USD {total:.2f} (sanity limit USD {EXT_SANITY_USD:.2f}); prompt hash {L.prompt_hash()}")
    if total > EXT_SANITY_USD:
        raise RefusedError(f"ABORT: worst-case estimate USD {total:.2f} exceeds the USD {EXT_SANITY_USD:.2f} sanity check")
    if not confirm or cl is None:
        return rest_ids
    if os.path.exists(EXT_STATE):
        raise RefusedError("refused: an extension batch was already submitted (llm_ext_batch.json exists)")
    log({"kind": EXT_KIND, "event": "started", "n_activities": len(rest), "n_requests": 3 * len(rest),
         "estimate_usd": total, "prompt_hash": L.prompt_hash(), "extends_batch": prior["batch_id"]})
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request
    reqs = []
    for a in rest:
        for c in "ABC":
            r = L.build_request(c, a)
            r["model"] = model_id
            reqs.append(Request(custom_id=f"{c}__{a.iid}", params=MessageCreateParamsNonStreaming(**r)))
    b = cl.messages.batches.create(requests=reqs)
    json.dump({"batch_id": b.id, "submitted_at": time.time(), "model_id": model_id, "n_requests": len(reqs),
               "subset": rest_ids, "prompt_hash": L.prompt_hash(), "estimate_total_usd": total,
               "extends_batch": prior["batch_id"]}, open(EXT_STATE, "w"), indent=1)
    print(f"submitted extension batch {b.id} with {len(reqs)} requests")
    L.STATE, L.RESULTS = EXT_STATE, EXT_RESULTS
    L.poll_and_save(cl)
    log({"kind": EXT_KIND, "event": "completed"})
    return rest_ids


def llm_extend_resume():
    """Resume polling a submitted extension batch (no new submission)."""
    import run_llm_baseline as L
    check_tag_and_flag(True, required=TAG_EXT)
    if not os.path.exists(EXT_STATE) or os.path.exists(EXT_RESULTS):
        raise RefusedError("refused: nothing to resume")
    L.STATE, L.RESULTS = EXT_STATE, EXT_RESULTS
    L.poll_and_save(L.client())
    log({"kind": EXT_KIND, "event": "completed", "resumed": True})


def llm_extend_merge():
    """Full-holdout (prespecified 302 + extension) LLM table; the 302-activity llm_merge.json stays the primary result."""
    import phase2c_analyse as PA
    check_tag_and_flag(True, required=TAG_EXT)
    verify_frozen()
    prior, prior_rows = _prior_llm()
    ext = json.load(open(EXT_STATE))
    ext_rows = [json.loads(x) for x in open(EXT_RESULTS)]
    ids = [r["custom_id"] for r in prior_rows + ext_rows]
    if len(ids) != len(set(ids)):
        raise RefusedError("refused: duplicate responses across the earlier run and the extension")
    sc = {c: {} for c in "ABC"}
    fails = {c: 0 for c in "ABC"}
    for r in prior_rows + ext_rows:
        p = r.get("parsed")
        if r["result_type"] == "succeeded" and isinstance(p, dict) and isinstance(p.get("review_score"), (int, float)):
            sc[r["condition"]][r["iid"]] = float(p["review_score"])
        else:
            fails[r["condition"]] += 1
    z = np.load(os.path.join(HOLD_INT, "retro_scores.npz"), allow_pickle=True)
    iid = list(z["iid"])
    subset = list(prior["subset"]) + list(ext["subset"])
    common = [i for i in subset if all(i in sc[c] for c in "ABC")]
    ix = np.array([iid.index(i) for i in common])
    scores = {k: z[k][ix] for k in z.files if k not in ("iid", "y", "persons", "task")}
    for c in "ABC":
        scores[f"LLM_{c}"] = np.array([sc[c][i] for i in common])
    pairs = [f"LLM_{c} - {b}" for c in "ABC" for b in ("task_plus_duration", "task_prior")] + ["LLM_B - LLM_A", "LLM_C - LLM_B"]
    out = PA.retro_table(scores, z["y"][ix], z["persons"][ix], pairs)
    out.update({"label": "amendment 5 extension: prespecified 302 + remaining primary holdout; the 302-activity result stays primary",
                "n_subset": len(subset), "n_prespecified": len(prior["subset"]), "n_extension": len(ext["subset"]),
                "n_common_scored": len(common), "failures": fails,
                "cost_usd": {"prespecified": prior.get("cost_usd"), "extension": ext.get("cost_usd")},
                "batch_ids": [prior["batch_id"], ext["batch_id"]]})
    json.dump(clean(out), open(os.path.join(HOLD_INT, "llm_merge_full460.json"), "w"), indent=1)
    print("LLM extension merged on", len(common), "activities (llm_merge_full460.json); no metric printed")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("command", nargs="?", default="evaluate", choices=["evaluate", "llm", "llm-merge", "llm-extend", "llm-extend-resume", "llm-extend-merge"])
    ap.add_argument("--authorize-holdout", action="store_true")
    ap.add_argument("--dry-run-dev", action="store_true")
    ap.add_argument("--acknowledge-repeat", action="store_true")
    ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--no-robustness", action="store_true")
    args = ap.parse_args(argv)
    if args.dry_run_dev == args.authorize_holdout:
        sys.exit("give exactly one of --dry-run-dev or --authorize-holdout")
    mode = "holdout" if args.authorize_holdout else "dry_run_dev"
    try:
        if args.command == "evaluate":
            run(mode, args.acknowledge_repeat, not args.no_robustness)
        elif args.command == "llm":
            llm(mode, args.confirm, args.offline)
        elif args.command.startswith("llm-extend"):
            if mode != "holdout" or args.acknowledge_repeat:
                raise RefusedError("refused: the extension runs only with --authorize-holdout and never with --acknowledge-repeat")
            {"llm-extend": lambda: llm_extend(args.confirm, args.offline), "llm-extend-resume": llm_extend_resume,
             "llm-extend-merge": llm_extend_merge}[args.command]()
        else:
            llm_merge(mode)
    except RefusedError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
