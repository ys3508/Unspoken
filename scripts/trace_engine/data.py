"""TRACE data access: development records only, reusing the frozen pipeline's outputs (amendment 6, 6.0 and 6.2).

Reuses:
  unspoken_data.load_instances("dev")          raw development events (holdout lock untouched)
  data/phase2c/retro_scores.npz                 out-of-fold task + full-duration score, labels (1,093 primary activities)
  data/phase2c/oof_rank.npz + ticks_dev_meta    Phase 2 outer fold assignment (participant-grouped)
  run_llm_baseline.TASK_TITLE / TASK_STEPS / SENSOR_MAP   frozen documentation text
  phase2c_analyse.DOCUMENTED_STEPS              amendment-2 step-to-sensor evidence map
  final_pipeline.fit_task_duration              only to rebuild the fold models read-only (RANK_MODEL), accepted
                                                only if they reproduce every stored out-of-fold score exactly
"""
from __future__ import annotations

import functools
import math
import os
import re
import sys
from dataclasses import dataclass, field

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import unspoken_data as U  # noqa: E402
import run_llm_baseline as L  # noqa: E402  (frozen constants only; no API code is called)

from trace_engine import config as C  # noqa: E402


@dataclass
class Activity:
    iid: str
    person: str
    task: int
    label: str                 # 'positive' | 'negative' (primary analysis); never sent to an LLM in E1-E3
    fold: int
    duration: float
    events: list = field(default_factory=list)    # unspoken_data.Event (t, sensor, msg)
    score: float = 0.0         # out-of-fold task + duration score (frozen)
    rank: int = 0              # 1 = highest score among the 1,093
    n_ranked: int = 0
    band: str = ""


# ----------------------------------------------------------------------------- documentation
def sensor_locations() -> dict:
    """Documented floor-plan locations only (same parse as make_interface_data.locations, copied to avoid importing it)."""
    loc = {}
    for line in L.SENSOR_MAP.splitlines():
        for m in re.finditer(r"([A-Z]\d{3}): ([^;()]+?)(?=;|$| \()", line):
            loc[m.group(1)] = m.group(2).strip()
    return loc


@functools.lru_cache(maxsize=1)
def documentation() -> dict:
    """task -> {'title', 'steps': [text], 'step_sensors': [[sensor ids]] } (empty list = no documented sensor)."""
    import phase2c_analyse as PA  # heavy import; deferred
    out = {}
    for t in range(1, 9):
        steps = list(L.TASK_STEPS[t])
        ev = PA.DOCUMENTED_STEPS[t]["evidence"]
        assert len(PA.DOCUMENTED_STEPS[t]["steps"]) == len(steps), f"step lists differ for task {t}"
        out[t] = {"title": L.TASK_TITLE[t], "steps": steps,
                  "mapping_notes": [ev[j][1] if j in ev else None for j in range(len(steps))],
                  "step_sensors": [list(ev[j][0]) if j in ev else [] for j in range(len(steps))]}
    return out


def step_sensors(task: int) -> list:
    """Sorted unique sensors linked to any documented step of the task."""
    return sorted({s for lst in documentation()[task]["step_sensors"] for s in lst})


# ----------------------------------------------------------------------------- activities
def _bands(score: np.ndarray) -> tuple:
    n = len(score)
    order = np.argsort(-score, kind="stable")
    band = np.empty(n, dtype=object)
    band[order[: math.ceil(0.10 * n)]] = "review_first"
    band[order[math.ceil(0.10 * n): math.ceil(0.30 * n)]] = "review_next"
    band[order[math.ceil(0.30 * n):]] = "routine"
    rank = np.empty(n, int)
    rank[order] = np.arange(1, n + 1)
    return band, rank


@functools.lru_cache(maxsize=1)
def fold_of_iid() -> dict:
    import phase2_cv as P
    ds = P.load_ds()
    z = np.load(os.path.join(U.ROOT, "data", "phase2c", "oof_rank.npz"))
    return {m["iid"]: int(z["fold_of"][k]) for k, m in enumerate(ds["meta"])}


@functools.lru_cache(maxsize=1)
def activities() -> dict:
    """iid -> Activity for the 1,093 primary-eligible development activities. Development only."""
    if os.environ.get("TRACE_LOCAL_DEV") != "1":
        raise PermissionError("Participant processing disabled; authorized owner must set TRACE_LOCAL_DEV=1")
    z = np.load(os.path.join(U.ROOT, "data", "phase2c", "retro_scores.npz"), allow_pickle=True)
    iids = [str(x) for x in z["iid"]]
    score = z["task_plus_duration"].astype(float)
    band, rank = _bands(score)
    folds = fold_of_iid()
    # Reuse the eligible development roster rather than reading the all-cohort diagnosis table.
    split, links = U.load_split()
    people = {iid.split("-t")[0] for iid in iids}
    if not all(split.get(p) == "dev" for p in people):
        raise ValueError("ranking roster not exclusively development")
    raw = {}
    for p in sorted(people):
        ce = min(k for k, v in links.items() if v == p)
        if not re.fullmatch(r"P\d+", ce):
            raise ValueError("invalid development file identifier")
        rows = U._instances_from_file(os.path.join(U.CE_RAW, ce + ".txt"), p, ce, None, "dev", {})
        raw.update((a.iid, a) for a in rows)
    out = {}
    for k, iid in enumerate(iids):
        a = raw[iid]
        assert a.split == "dev", "TRACE uses development data only"
        if z["y"][k] not in (0, 1):
            raise ValueError("unknown ranking label")
        lab = "positive" if z["y"][k] else "negative"
        out[iid] = Activity(iid, a.person, a.task, lab, folds[iid], a.duration, list(a.events), float(score[k]),
                            int(rank[k]), len(iids), str(band[k]))
    return out


def training_set(acts: dict, act: Activity) -> list:
    """Primary-eligible development activities outside the evaluated activity's fold (never its participant)."""
    tr = [b for b in acts.values() if b.fold != act.fold]
    assert all(b.person != act.person for b in tr), "evaluated participant in training references"
    return tr


# ----------------------------------------------------------------------------- read-only fold-model reconstruction
@functools.lru_cache(maxsize=1)
def fold_models() -> dict:
    """{'ok': bool, 'max_abs_diff': float, 'models': {fold: clf}}. Rebuilds the five Phase 2 outer-fold task + duration
    models exactly as phase2c_analyse.retro_inputs did (same rows, code and seed). Accepted only if every stored
    out-of-fold score is reproduced (|diff| <= 1e-12). Never used for ranking."""
    import final_pipeline as F
    import phase2_cv as P
    ds = P.load_ds()
    z = np.load(os.path.join(U.ROOT, "data", "phase2c", "oof_rank.npz"))
    fold_of = z["fold_of"]
    acts = activities()
    idx = {m["iid"]: k for k, m in enumerate(ds["meta"])}
    models, worst = {}, 0.0
    for f in range(5):
        tr = [k for k in range(len(ds["meta"])) if fold_of[k] != f and P.fit_label(ds, k)]
        clf = F.fit_task_duration(ds, tr)
        mine = [a for a in acts.values() if a.fold == f]
        pred = F.predict_task_duration(clf, ds, [idx[a.iid] for a in mine])
        worst = max(worst, float(np.max(np.abs(pred - np.array([a.score for a in mine])))))
        models[f] = clf
    return {"ok": worst <= 1e-12, "max_abs_diff": worst, "models": models}


def model_score(fold: int, task: int, duration: float) -> float | None:
    fm = fold_models()
    if not fm["ok"]:
        return None
    return float(fm["models"][fold].predict_proba(np.array([[task - 1, duration]], dtype=float))[:, 1][0])
