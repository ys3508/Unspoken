"""TRACE-Synthetic adapter replacing the frozen real-data module (an adaptation, not a frozen file).

The frozen ledger, references, E0 and renderer call this module for task documentation, sensor locations, reference
activities and the ranking model. Here those come only from one invented scenario held in memory. There is no file,
recording, split, cache or model loader in this module."""
from __future__ import annotations

import math
from collections import namedtuple
from dataclasses import dataclass, field

Event = namedtuple("Event", "t sensor msg")


@dataclass
class Activity:
    iid: str
    person: str
    task: int
    label: str
    fold: int
    duration: float
    events: list = field(default_factory=list)
    score: float = 0.0
    rank: int = 0
    n_ranked: int = 0
    band: str = ""


_ACTIVE: dict = {}


def activate(scn: dict) -> Activity:
    """Make one invented scenario the only world visible to the frozen code; returns the target activity."""
    from trace_engine import references
    task = scn["task"]
    number = task["number"]
    docs = {number: {"title": task["title"], "steps": [s["text"] for s in task["steps"]],
                     "mapping_notes": [s["note"] for s in task["steps"]],
                     "step_sensors": [list(s["sensors"]) for s in task["steps"]]}}
    refs = {}
    for r in scn["references"]:
        events = [Event(0.0, s, "ON") for s, k in sorted(r["counts"].items()) for _ in range(k)]
        refs[r["id"]] = Activity(r["id"], r["person"], number, r["label"], r["fold"], r["duration"], events)
    g = scn["target"]
    act = Activity(g["id"], g["person"], number, "unknown", g["fold"], g["duration"],
                   [Event(*e) for e in g["events"]], g["score"], g["rank"], g["of"], g["band"])
    _ACTIVE.clear()
    _ACTIVE.update(docs=docs, locations=dict(task["locations"]), refs=refs, model=dict(scn["model"]))
    references.references.cache_clear()
    return act


def _active():
    if not _ACTIVE:
        raise RuntimeError("no synthetic scenario is active")
    return _ACTIVE


def documentation() -> dict:
    return _active()["docs"]


def sensor_locations() -> dict:
    return _active()["locations"]


def step_sensors(task: int) -> list:
    return sorted({s for lst in documentation()[task]["step_sensors"] for s in lst})


def activities() -> dict:
    return _active()["refs"]


def model_score(fold: int, task: int, duration: float):
    m = _active()["model"]
    if not m["available"]:
        return None
    return 1.0 / (1.0 + math.exp(-(m["a"] + m["b"] * (duration - m["c"]))))
