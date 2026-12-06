"""Unspoken - shared data access with a holdout lock (protocol-v1 sections 2-3, 8).

Only this module reads CE sensor files for modelling. It opens the raw file of a
person only after checking that person's split:

  * dev persons: always allowed;
  * holdout persons: allowed only when ALL hold
      - authorize_holdout=True is passed explicitly,
      - the calling script is scripts/evaluate_final.py,
      - HEAD is exactly at git tag `evaluation-v1`.
    Otherwise HoldoutAccessError is raised before any holdout file is opened.

`eligibility_counts()` is the single exception: it returns integer counts only (no
records, no timestamps, no labels per person) and exists so the protocol can report
denominators. It never returns per-instance data for holdout persons.
"""
from __future__ import annotations

import collections
import csv
import inspect
import os
import re
import subprocess
from dataclasses import dataclass, field

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
EX = os.path.join(ROOT, "data", "extracted")
CE_ROOT = os.path.join(EX, "zenodo_15716889", "cognitive_errors", "cognitive_errors")
CE_RAW = os.path.join(CE_ROOT, "RawData")
CE_IND = os.path.join(CE_ROOT, "Data_IndividualActivities")
CA_DIAG = os.path.join(EX, "zenodo_15717153", "cognitive_assessment", "cognitive_assessment", "documents", "diagnosis.txt")
SPLIT_CSV = os.path.join(ROOT, "data", "splits", "split_v0.csv")
LINK_CSV = os.path.join(ROOT, "data", "splits", "linkage_cognitive_errors_to_assessment.csv")
QUAR_CSV = os.path.join(ROOT, "data", "splits", "quarantine_v0.csv")

TICK = 10.0            # seconds between predictions
FIRST_TICK = 10.0      # first prediction time (seconds after the annotated task start)
TASKS = range(1, 9)
FOLDER = {1: "sweep", 2: "meds", 3: "card", 4: "dvd", 5: "plants", 6: "phone", 7: "cook", 8: "outfit"}
EXCLUDED_DIAG_PRIMARY = {8, 9}
AMBIENT_PREFIX = {"M", "MA", "D", "I", "SS", "A", "P", "T", "LS", "L", "LL", "F", "R"}
ACT = re.compile(r"^(\d+)-(start|end|incomplete)$", re.I)
STEP = re.compile(r"^(\d+)\.(\d+)$")
ERR = re.compile(r"error[- ]?(\d+)\s*\((time|sensors?)\)", re.I)
NUM = re.compile(r"^-?\d+(\.\d+)?$")


class HoldoutAccessError(PermissionError):
    pass


# ----------------------------------------------------------------------------- guard
def _git_tag_at_head() -> str | None:
    try:
        out = subprocess.run(["git", "-C", ROOT, "describe", "--tags", "--exact-match", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() if out.returncode == 0 else None
    except Exception:  # noqa: BLE001
        return None


def _caller_script() -> str:
    for fr in inspect.stack()[1:]:
        f = os.path.abspath(fr.filename)
        if f != os.path.abspath(__file__):
            return f
    return ""


# evaluation-v1: the one-time holdout evaluation. evaluation-v1-llm-ext: amendment 5, the holdout LLM extension only
# (evaluate_final.py itself restricts every other command to evaluation-v1).
HOLDOUT_TAGS = ("evaluation-v1", "evaluation-v1-llm-ext")


def check_holdout_access(authorize_holdout: bool, caller: str | None = None, tag: str | None = None) -> None:
    caller = caller if caller is not None else _caller_script()
    tag = tag if tag is not None else _git_tag_at_head()
    ok_caller = os.path.basename(caller) == "evaluate_final.py" and os.path.dirname(caller) == os.path.join(ROOT, "scripts")
    if not (authorize_holdout is True and ok_caller and tag in HOLDOUT_TAGS):
        raise HoldoutAccessError(
            "holdout access refused: requires authorize_holdout=True, caller scripts/evaluate_final.py "
            f"and HEAD at tag evaluation-v1 or evaluation-v1-llm-ext (got flag={authorize_holdout!r}, caller={os.path.basename(caller)!r}, tag={tag!r})")


# ----------------------------------------------------------------------------- metadata (no records)
def load_split():
    person_split, ce_to_person = {}, {}
    for r in csv.DictReader(open(SPLIT_CSV)):
        person_split[r["person_id"]] = r["split"]
    for r in csv.DictReader(open(LINK_CSV)):
        ce_to_person[r["ce_id"]] = "CA" + r["ca_id"]
    return person_split, ce_to_person


def load_quarantine(tier: str = "Q1_quarantined") -> set:
    return {r["person_id"] for r in csv.DictReader(open(QUAR_CSV)) if r["tier"] == tier}


def load_diag() -> dict:
    d = {}
    for line in open(CA_DIAG):
        p = line.split()
        if len(p) == 2 and p[0].isdigit() and p[1].isdigit():
            d["CA" + p[0].zfill(3)] = int(p[1])
    return d


def person_files() -> dict:
    """person -> retained CE id (lower id of a duplicated session)."""
    _, ce_to_person = load_split()
    by = collections.defaultdict(list)
    for f in sorted(os.listdir(CE_RAW)):
        if re.fullmatch(r"P\d+\.txt", f):
            by[ce_to_person[f[:-4]]].append(f[:-4])
    return {p: sorted(v)[0] for p, v in by.items()}


def folder_membership() -> dict:
    """(ce_id, task) -> 'normal' | 'abnormal' (file names only)."""
    m = {}
    for t, a in FOLDER.items():
        for kind in ("normal", "abnormal"):
            for f in os.listdir(os.path.join(CE_IND, a, kind)):
                if f.startswith("P"):
                    m[(f[:-4], t)] = kind
    return m


def listing_exposed_instances() -> set:
    """(person, task) pairs whose own folder/file name was displayed before the split (Phase 0).

    Covers TestData filenames listed for card/cook/dvd/meds/outfit/plants/sweep and the first
    three files of every normal/ and abnormal/ folder (incl. phone/normal).
    """
    _, ce_to_person = load_split()
    inv = {v: k for k, v in FOLDER.items()}
    head3 = {"card": (["P002", "P003", "P004"], ["P138", "P154"]), "cook": (["P002", "P006", "P011"], ["P001", "P003", "P004"]),
             "dvd": (["P002", "P005", "P008"], ["P007", "P015", "P016"]), "meds": (["P002", "P005", "P006"], ["P001", "P004", "P011"]),
             "outfit": (["P002", "P003", "P005"], ["P004", "P015", "P037"]), "phone": (["P002", "P003", "P005"], []),
             "plants": (["P002", "P004", "P005"], ["P001", "P003", "P022"]), "sweep": (["P002", "P003", "P005"], ["P001", "P004", "P006"])}
    out = set()
    for act in ("card", "cook", "dvd", "meds", "outfit", "plants", "sweep"):
        for f in os.listdir(os.path.join(CE_IND, act)):
            m = re.match(r"(P\d{3})-Test", f)
            if m:
                out.add((ce_to_person[m.group(1)], inv[act], "error_listing"))
    for act, (norm, abn) in head3.items():
        for p in norm:
            out.add((ce_to_person[p], inv[act], "normal_listing"))
        for p in abn:
            out.add((ce_to_person[p], inv[act], "error_listing"))
    return out


# ----------------------------------------------------------------------------- parsing
@dataclass
class Event:
    t: float          # seconds relative to annotated task start
    sensor: str
    msg: str


@dataclass
class ErrorInst:
    code: int
    mode: str
    onset: float      # seconds relative to task start
    on_experimenter: bool


@dataclass
class ActivityInstance:
    person: str
    ce: str
    task: int
    diag: int
    split: str
    folder: str               # normal | abnormal | neither
    duration: float           # annotated end - start (evaluator only; never a feature)
    events: list = field(default_factory=list)   # ambient events with 0 <= t <= duration only
    errors: list = field(default_factory=list)

    @property
    def iid(self):
        return f"{self.person}-t{self.task}"

    @property
    def ticks(self):
        return tick_times(self.duration)


def tick_times(duration: float) -> list:
    n = int((duration - FIRST_TICK) // TICK) + 1 if duration >= FIRST_TICK else 0
    return [FIRST_TICK + k * TICK for k in range(n)]


def sensor_prefix(s: str) -> str:
    m = re.match(r"[A-Za-z]+", s)
    return m.group(0) if m else s


def is_ambient(sensor: str) -> bool:
    return sensor_prefix(sensor) in AMBIENT_PREFIX


def _parse_lines(path):
    ev = []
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
        acts, steps = [], []
        numeric = NUM.match(p[3]) is not None
        for x in toks:
            m = ACT.match(x)
            if m and 1 <= int(m.group(1)) <= 24:
                acts.append((int(m.group(1)), m.group(2).lower()))
            m = STEP.match(x)
            if m and not numeric and 1 <= int(m.group(1)) <= 24:
                steps.append(int(m.group(1)))
        txt = " ".join(p[4:])
        ev.append({"t": t, "sensor": p[2], "msg": p[3], "acts": acts, "steps": steps,
                   "errs": ERR.findall(txt) if "rror" in txt else []})
    return ev


def _instances_from_file(path, person, ce, diag, split, folders):
    ev = _parse_lines(path)
    bounds = {}
    for i, e in enumerate(ev):
        for a, k in e["acts"]:
            if a > 8:
                continue
            b = bounds.setdefault(a, [None, None])
            if k == "start" and b[0] is None:
                b[0] = i
            elif k == "end":
                b[1] = i
    errs = collections.defaultdict(dict)
    for i, e in enumerate(ev):
        if not e["errs"]:
            continue
        task = None
        for s in e["steps"]:
            if s <= 8:
                task = s
        for a, _k in e["acts"]:
            if a <= 8:
                task = a
        if task is None:
            c = [(b[0], a) for a, b in bounds.items() if b[0] is not None and b[0] <= i]
            task = max(c)[1] if c else None
        if task is None:
            continue
        for code, mode in e["errs"]:
            key = (int(code), mode.lower().rstrip("s"))
            if key not in errs[task]:
                errs[task][key] = i
    out = []
    for t in TASKS:
        b = bounds.get(t)
        if not b or b[0] is None or b[1] is None:
            continue
        t0 = ev[b[0]]["t"]
        dur = ev[b[1]]["t"] - t0
        if dur <= 0:
            continue
        ai = ActivityInstance(person, ce, t, diag, split, folders.get((ce, t), "neither"), dur)
        ai.events = sorted((Event(e["t"] - t0, e["sensor"], e["msg"]) for e in ev
                            if is_ambient(e["sensor"]) and 0 <= e["t"] - t0 <= dur), key=lambda x: x.t)
        ai.errors = sorted((ErrorInst(c, m, ev[i]["t"] - t0, not is_ambient(ev[i]["sensor"]))
                            for (c, m), i in errs.get(t, {}).items()), key=lambda x: x.onset)
        out.append(ai)
    return out


def load_instances(split: str = "dev", authorize_holdout: bool = False) -> list:
    """Bounded activity instances (tasks 1-8) for persons in `split` ('dev' or 'holdout')."""
    if split not in ("dev", "holdout"):
        raise ValueError("split must be 'dev' or 'holdout'")
    if split == "holdout":
        check_holdout_access(authorize_holdout)
    person_split, _ = load_split()
    diag = load_diag()
    folders = folder_membership()
    quarantine = load_quarantine()
    out = []
    for person, ce in sorted(person_files().items()):
        if person_split.get(person) != split:
            continue
        if split == "holdout" and person in quarantine:
            continue
        out.extend(_instances_from_file(os.path.join(CE_RAW, ce + ".txt"), person, ce, diag.get(person, 10), split, folders))
    return out


# ----------------------------------------------------------------------------- eligibility
def classify(ai: ActivityInstance, population: str = "primary", variant: str = "primary"):
    """Return ('positive', first_onset, kept_errors) | ('negative', None, []) | ('excluded', reason, []).

    variant: 'primary' | 'excl_experimenter_onset' | 'excl_pre_first_tick'
    """
    if population == "primary" and ai.diag in EXCLUDED_DIAG_PRIMARY:
        return ("excluded", "population_diag_8_9", [])
    ticks = ai.ticks
    if not ticks:
        return ("excluded", "shorter_than_first_tick", [])
    if ai.errors:
        last = ticks[-1]
        errs = [e for e in ai.errors if e.onset <= last]   # temporally evaluable
        if variant == "excl_experimenter_onset":
            errs = [e for e in errs if not e.on_experimenter]
        elif variant == "excl_pre_first_tick":
            errs = [e for e in errs if e.onset >= FIRST_TICK]
        if not errs:
            return ("excluded", "no_evaluable_error_" + variant, [])
        return ("positive", max(0.0, min(e.onset for e in errs)), errs)
    if ai.folder == "normal":
        return ("negative", None, [])
    return ("excluded", "no_code_not_in_normal_folder", [])


def eligibility_counts() -> dict:
    """Integer counts only, for every split/population/variant. Holdout persons are read here
    solely to count; no per-instance data leaves this function."""
    person_split, _ = load_split()
    diag = load_diag()
    folders = folder_membership()
    q1 = load_quarantine()
    exposed = {(p, t) for p, t, _ in listing_exposed_instances()}
    exposed_neg = {(p, t) for p, t, k in listing_exposed_instances() if k == "normal_listing"}
    res = collections.Counter()
    for person, ce in sorted(person_files().items()):
        sp = person_split[person]
        grp = "dev" if sp == "dev" else ("quarantine" if person in q1 else "holdoutA")
        for ai in _instances_from_file(os.path.join(CE_RAW, ce + ".txt"), person, ce, diag.get(person, 10), sp, folders):
            for pop in ("primary", "all"):
                for var in ("primary", "excl_experimenter_onset", "excl_pre_first_tick"):
                    lab, x, _ = classify(ai, pop, var)
                    keys = [grp]
                    if grp == "holdoutA" and (person, ai.task) not in exposed:
                        keys.append("holdoutB")
                    for g in keys:
                        base = f"{g}|{pop}|{var}"
                        res[f"{base}|{lab}"] += 1
                        if lab == "excluded":
                            res[f"{base}|excluded:{x}"] += 1
                        else:
                            res[f"{base}|{lab}|task{ai.task}"] += 1
                            res[f"{base}|{lab}|diag{ai.diag}"] += 1
                            res[f"{base}|persons_set|{person}"] = 1
            if grp == "holdoutA":
                res[f"holdoutA|exposed_instance|{'yes' if (person, ai.task) in exposed else 'no'}"] += 1
                res[f"holdoutA|exposed_negative_listing|{'yes' if (person, ai.task) in exposed_neg else 'no'}"] += 1
    # collapse person sets into counts
    out = collections.Counter()
    for k, v in res.items():
        if "|persons_set|" in k:
            out[k.split("|persons_set|")[0] + "|persons"] += 1
        else:
            out[k] = v
    return dict(out)


# ----------------------------------------------------------------------------- Study B (CA tasks 9-16), amendment 4 A4.c
CA_DATA = os.path.join(EX, "zenodo_15717153", "cognitive_assessment", "cognitive_assessment", "data")
CA_TASKS = range(9, 17)
PROMPT_SENSORS = ("Kitchen", "LivingRoom")
PROMPT_FILE = re.compile(r"/(AudioCues|MPEGII)/([A-Za-z0-9_]+)\.(wav|avi|mpg)", re.I)
PROMPT_CODE = re.compile(r"^([KL])(\d)(\d)(\d)(\d)$")      # inferred layout, not documented (A4.c B1)
CA_ACT = re.compile(r"^(\d+)-(start|end)$", re.I)
MIN_SESSION_BYTES = 1000


@dataclass
class CAActivity:
    person: str
    task: int
    diag: int
    split: str
    session_has_system: bool
    status: str                  # prompted | unprompted | excluded
    reason: str = ""             # exclusion reason
    duration: float = 0.0        # evaluator only; never a feature
    p: float | None = None       # first valid prompt, s after start (label; never a feature)
    first_level: int | None = None
    order_pos: int | None = None  # position among the session's bounded tasks 9-16 (descriptive only)
    events: list = field(default_factory=list)   # ambient events, 0 <= t (< p if prompted, <= duration otherwise)

    @property
    def iid(self):
        return f"{self.person}-t{self.task}"

    @property
    def ticks(self):
        ts = tick_times(self.duration)
        return [t for t in ts if self.p is None or t < self.p]


def _ca_parse(path):
    ev, last, off = [], None, 0.0
    for line in open(path, errors="replace"):
        p = line.split()
        if len(p) < 3:
            continue
        try:
            h, mi, s = p[0].split(":")
            t = int(h) * 3600 + int(mi) * 60 + float(s)
        except ValueError:
            continue
        if last is not None and t + off < last - 6 * 3600:
            off += 86400
        t += off
        last = t
        ev.append((t, p[1], p[2] if len(p) > 2 else "", [y for a in p[3:] for y in a.split(",") if y]))
    return ev


def _ca_activities_from_file(path, person, diag, split):
    ev = _ca_parse(path)
    has_system = any(s in PROMPT_SENSORS for _, s, _, _ in ev)
    st, en = collections.defaultdict(list), collections.defaultdict(list)
    for t, _s, _m, toks in ev:
        for x in toks:
            m = CA_ACT.match(x)
            if m and int(m.group(1)) in CA_TASKS:
                (st if m.group(2).lower() == "start" else en)[int(m.group(1))].append(t)
    bounded = sorted((st[k][0], k) for k in CA_TASKS if len(st[k]) == 1 and len(en[k]) == 1 and en[k][0] > st[k][0])
    order = {k: i + 1 for i, (_, k) in enumerate(bounded)}
    media = []
    for t, s, m, _ in ev:
        if s in PROMPT_SENSORS:
            mm = PROMPT_FILE.search(m)
            if mm:
                media.append((t, mm.group(2)))
    out = []
    for k in CA_TASKS:
        if not st[k] and not en[k]:
            continue   # task not recorded in this session
        a = CAActivity(person, k, diag, split, has_system, "excluded")
        if len(st[k]) != 1 or len(en[k]) != 1:
            a.reason = "missing_or_repeated_boundary_token"
            out.append(a)
            continue
        t0, t1 = st[k][0], en[k][0]
        if t1 <= t0:
            a.reason = "end_not_after_start"
            out.append(a)
            continue
        a.duration, a.order_pos = t1 - t0, order.get(k)
        valid, ambiguous = [], []
        for t, code in media:
            if not (t0 <= t <= t1):
                continue
            c = PROMPT_CODE.match(code)
            if c and int(c.group(2)) == k - 8 and int(c.group(4)) in (1, 2, 3):
                valid.append((t - t0, int(c.group(4))))
            else:
                ambiguous.append(t - t0)
        if valid:
            a.p, a.first_level = min(valid)
        if not has_system:
            a.reason = "session_without_prompt_system_events"
        elif diag in EXCLUDED_DIAG_PRIMARY:
            a.reason = "population_diag_8_9"
        elif a.duration < FIRST_TICK:
            a.reason = "shorter_than_first_tick"
        elif ambiguous and (a.p is None or min(ambiguous) <= a.p):
            a.reason = "ambiguous_prompt_event"
        else:
            a.status = "prompted" if a.p is not None else "unprompted"
        cut = a.p if a.p is not None else a.duration
        a.events = sorted((Event(t - t0, s, m) for t, s, m, _ in ev
                           if is_ambient(s) and 0 <= t - t0 and (t - t0 < cut if a.p is not None else t - t0 <= cut)),
                          key=lambda x: x.t)
        out.append(a)
    return has_system, out


def ca_person_list(split):
    rows = [r for r in csv.DictReader(open(SPLIT_CSV)) if r["dataset"].startswith("cognitive_assessment")]
    return [(r["person_id"], r["source_id"]) for r in rows if r["split"] == split]


def load_ca_activities(split: str = "dev", authorize_holdout: bool = False) -> tuple:
    """Study B activities (CA tasks 9-16) for persons in `split`, every activity with its status.

    Returns (activities, session_summary). Holdout requires the same lock as load_instances.
    """
    if split not in ("dev", "holdout"):
        raise ValueError("split must be 'dev' or 'holdout'")
    if split == "holdout":
        check_holdout_access(authorize_holdout)
    diag = load_diag()
    quarantine = load_quarantine()
    acts, sess = [], collections.Counter()
    for person, src in ca_person_list(split):
        if split == "holdout" and person in quarantine:
            sess["quarantined_Q1"] += 1
            continue
        path = os.path.join(CA_DATA, src + ".txt")
        sess["listed"] += 1
        if not os.path.exists(path) or os.path.getsize(path) < MIN_SESSION_BYTES:
            sess["no_sensor_data"] += 1
            continue
        has_system, got = _ca_activities_from_file(path, person, diag.get(person, 10), split)
        sess["with_sensor_data"] += 1
        sess["with_prompt_system_events"] += has_system
        sess["cued_tasks_not_recorded"] += len(CA_TASKS) - len(got)
        acts.extend(got)
    return acts, dict(sess)
