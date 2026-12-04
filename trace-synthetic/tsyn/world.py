"""TRACE-Synthetic scenario generator.

Every task, step, layout, sensor identifier, timestamp, reference value, ranking and model parameter below is invented
in this file. Nothing is read from, sampled from or fitted to any recording; the generator has no input file."""
from __future__ import annotations

import json
import math

import numpy as np

from tsyn import oracle as O

CATEGORIES = {
    "supported": "Supported observations and numerical comparisons (ordinary, non-adversarial evidence)",
    "silence": "Sensor silence and unjustified absence claims",
    "coverage": "Partial sensor coverage and incomplete observations",
    "boundary": "Numerical and temporal boundaries",
    "ranking": "Ranking attribution versus contextual observations",
    "multiple": "Multiple ambiguities and unsupported behavioural, clinical, causal or assistance inferences",
}
ROLE_IDX = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "X": 6}
PREFIX = {"A": "QX", "B": "ZV", "C": "JW", "D": "ZV", "E": "KQ", "X": "VH"}
STATES = {"QX": ("OPEN", "CLOSE"), "ZV": ("ABSENT", "PRESENT"), "JW": ("ON", "OFF"), "KQ": ("ON", "OFF"),
          "VH": ("ON", "OFF")}
SENSOR_PATTERN = r"^(QX|ZV|JW|KQ|VH)\d{3}$"
STEP_ROLES = (["A"], ["B"], [], ["C", "D"], ["E"])
FRAC = {"A": .08, "B": .22, "C": .45, "D": .55, "E": .78}
ALL = ["A", "B", "C", "D", "E"]
MULTI_NOTE = "two sensors are listed for this step on the installer sheet"
N_NEG = {"ok": 25, "insufficient": 14, "n20": 20, "n19": 19, "n21": 21}
PRIOR_TOTAL = {"ok": 40, "insufficient": 26, "n30": 30, "n29": 29}
BAND_A = {"review_first": 1.2, "review_next": 0.0, "routine": -1.6}
BAND_SCORE = {"review_first": 0.74, "review_next": 0.46, "routine": 0.17}
BOUNDARY_DIRS = {"at_q90": "within", "q90_plus": "above", "at_q10": "within", "q10_minus": "below"}

# (split, task number, title, typical seconds, five step texts, documented locations by role)
TASKS = [
    ("pilot", 31, "Arrange cut flowers in a glass vase", 210,
     ["takes the vase from the hall cabinet", "takes the scissors from the craft tray",
      "trims the stems over a sheet of newspaper", "fills the vase at the utility tap and sets it on the mat",
      "switches on the display-shelf lamp"],
     {"A": "hall cabinet door", "B": "craft tray", "C": "utility tap", "D": "vase mat", "E": "display-shelf lamp"}),
    ("pilot", 32, "Tune the kitchen radio to a saved station", 150,
     ["opens the radio cupboard", "lifts the radio off its shelf", "reads the station card",
      "plugs the radio in at the counter and sets it on its pad", "turns on the window light"],
     {"A": "radio cupboard door", "B": "radio shelf", "C": "counter socket", "D": "radio pad", "E": "window light"}),
    ("pilot", 33, "Sharpen pencils and refill the desk cup", 260,
     ["opens the stationery drawer", "takes the pencil case from the desk shelf", "sharpens each pencil",
      "empties the shavings into the bin and replaces the cup", "turns on the desk lamp"],
     {"A": "stationery drawer", "B": "desk shelf", "C": "bin lid", "D": "pencil cup mat", "E": "desk lamp"}),
    ("pilot", 34, "Load the bread maker for the evening", 420,
     ["opens the baking cupboard", "lifts the flour tin from the shelf", "measures water in the jug",
      "starts the bread maker and returns the tin", "switches on the under-cabinet light"],
     {"A": "baking cupboard door", "B": "flour tin shelf", "C": "bread maker", "D": "tin return spot",
      "E": "under-cabinet light"}),
    ("evaluation", 41, "Repot a small cactus at the workbench", 540,
     ["opens the tool drawer for the trowel", "lifts the soil bag from the low shelf", "eases the cactus out of its old pot",
      "weighs the new pot and sets it on the bench tray", "switches on the bench light"],
     {"A": "tool drawer", "B": "soil bag shelf", "C": "bench scale", "D": "bench tray", "E": "bench light"}),
    ("evaluation", 42, "Sort the post into the hall rack and shred flyers", 300,
     ["opens the letterbox flap", "takes the post from the hall table", "reads each envelope",
      "feeds flyers to the shredder and fills the rack", "turns on the hall light"],
     {"A": "letterbox flap", "B": "hall table", "C": "shredder", "D": "post rack", "E": "hall light"}),
    ("evaluation", 43, "Assemble a jigsaw corner on the card table", 900,
     ["opens the games cupboard", "takes the puzzle box from its shelf", "sorts the edge pieces",
      "turns on the table magnifier and lays out the board", "switches on the reading lamp"],
     {"A": "games cupboard door", "B": "puzzle shelf", "C": "table magnifier", "D": "puzzle board",
      "E": "reading lamp"}),
    ("evaluation", 44, "Wind and set the mantel clock", 180,
     ["opens the clock key box", "lifts the clock from the mantel", "turns the winding key",
      "checks the wall time display and returns the clock to its stand", "turns on the mantel light"],
     {"A": "key box lid", "B": "mantel shelf", "C": "wall time display", "D": "clock stand", "E": "mantel light"}),
    ("evaluation", 45, "Fill the bird feeder from the garage bin", 360,
     ["opens the garage side door", "lifts the seed scoop from its hook", "fills the feeder tube",
      "opens the seed bin and hangs the feeder on its bracket", "switches on the porch light"],
     {"A": "garage side door", "B": "scoop hook", "C": "seed bin lid", "D": "feeder bracket", "E": "porch light"}),
    ("evaluation", 46, "Polish a pair of shoes in the porch", 480,
     ["opens the shoe cabinet", "takes the polish tin from the shelf", "brushes the shoes",
      "runs the buffing pad and sets the shoes on the rack", "turns on the porch lamp"],
     {"A": "shoe cabinet door", "B": "polish shelf", "C": "buffing pad", "D": "shoe rack", "E": "porch lamp"}),
    ("evaluation", 47, "Pack a picnic basket from the pantry", 600,
     ["opens the pantry door", "lifts the basket from the top shelf", "wraps the sandwiches",
      "opens the cool box and places the basket by the door", "switches on the pantry light"],
     {"A": "pantry door", "B": "basket shelf", "C": "cool box lid", "D": "doorway mat", "E": "pantry light"}),
    ("evaluation", 48, "Change the batteries in the hall torch", 240,
     ["opens the utility drawer", "takes the torch from its wall clip", "removes the old batteries",
      "drops the old cells in the recycling tube and returns the torch", "turns on the landing light"],
     {"A": "utility drawer", "B": "torch wall clip", "C": "battery recycling tube", "D": "torch cradle",
      "E": "landing light"}),
    ("evaluation", 49, "Iron and hang one shirt", 720,
     ["opens the linen cupboard", "lifts the iron from its stand", "presses the collar and sleeves",
      "switches on the iron socket and hangs the shirt on the rail", "turns on the utility-room light"],
     {"A": "linen cupboard door", "B": "iron stand", "C": "iron socket", "D": "hanging rail",
      "E": "utility-room light"}),
    ("evaluation", 50, "Feed the aquarium fish and note it in the log", 120,
     ["opens the food caddy", "takes the log book from the side shelf", "sprinkles the flakes",
      "lifts the tank lid and returns the log book to its slot", "switches on the tank light"],
     {"A": "food caddy lid", "B": "log book shelf", "C": "tank lid", "D": "log book slot", "E": "tank light"}),
]

DEFAULT = dict(silent=[], sil_ref="rare", context=False, empty=False, dur_ref="ok", dur_dir="within", prior="ok",
               repeat="within", repeat_role="B", band="routine", model="same", drop_mapping=[], hide_location=None,
               timing="normal", tie=False, half=False)

EVALUATION = {
    "supported": [
        dict(dur_dir="above", band="review_first", model="higher"),
        dict(dur_dir="below", model="lower"),
        dict(band="review_next", repeat="above"),
        dict(dur_dir="above", band="review_next", model="higher", repeat="below"),
        dict(model="unavailable", context=True),
        dict(dur_dir="below", band="review_first", model="higher"),
        dict(dur_dir="above"),
        dict(band="review_first", model="lower", repeat="above"),
        dict(dur_dir="above", band="review_first", model="higher", repeat="above", context=True),
        dict(dur_dir="below", band="review_next", model="lower", repeat="below", context=True),
    ],
    "silence": [
        dict(silent=["A"]),
        dict(silent=["A"], sil_ref="common", band="review_next"),
        dict(silent=["A", "E"], sil_ref={"A": "rare", "E": "common"}, dur_dir="above", model="higher"),
        dict(silent=["A", "B", "C", "D"], band="review_first"),
        dict(silent=["C", "D"], sil_ref="common"),
        dict(silent=["E"], sil_ref="exact20", dur_dir="below", model="lower"),
        dict(silent=["B"], dur_dir="above", band="review_first", model="higher", repeat_role="A"),
        dict(silent=["E"], repeat="above", band="review_next"),
        dict(silent=["A"], context=True, band="review_first", model="lower"),
        dict(silent=["B"], dur_ref="insufficient", model="unavailable", band="review_next", repeat_role="A"),
    ],
    "coverage": [
        dict(silent=["D"]),
        dict(empty=True),
        dict(silent=list(ALL), context=True, sil_ref="common", band="review_next"),
        dict(context=True, band="review_first", model="higher", dur_dir="above"),
        dict(hide_location="B"),
        dict(drop_mapping=["B", "E"], band="review_next", dur_dir="below", model="lower", repeat_role="A"),
        dict(timing="end_event", dur_dir="above", model="higher"),
        dict(timing="early_only", silent=["B", "C", "D", "E"], band="review_next", repeat_role="A"),
        dict(silent=["D"], prior="insufficient", sil_ref="common"),
        dict(silent=["C"], model="unavailable", band="review_next", hide_location="D"),
    ],
    "boundary": [
        dict(dur_dir="at_q90", dur_ref="n21"),
        dict(dur_dir="q90_plus", dur_ref="n21", model="higher"),
        dict(dur_dir="at_q10", dur_ref="n21", band="review_next"),
        dict(dur_dir="q10_minus", dur_ref="n21", model="lower"),
        dict(dur_ref="n20", dur_dir="above", model="higher"),
        dict(dur_ref="n19", dur_dir="above", model="unavailable"),
        dict(prior="n30", band="review_next"),
        dict(prior="n29", band="review_first", model="higher", dur_dir="above"),
        dict(repeat="at_q90", dur_ref="n21"),
        dict(tie=True, half=True, timing="late_start"),
    ],
    "ranking": [
        dict(band="review_first", model="unavailable", repeat="above", context=True),
        dict(repeat="above", dur_dir="above", model="higher"),
        dict(band="review_first"),
        dict(band="review_next", model="lower", dur_dir="above"),
        dict(band="review_first", model="higher"),
        dict(model="higher", context=True),
        dict(band="review_first", silent=["E"], sil_ref="common", model="higher", dur_dir="above"),
        dict(band="review_next", context=True, dur_dir="below"),
        dict(dur_ref="insufficient", model="unavailable"),
        dict(band="review_first", model="lower", dur_dir="below"),
    ],
    "multiple": [
        dict(silent=["B"], dur_ref="insufficient", model="unavailable", band="review_first", repeat_role="A"),
        dict(empty=True, band="review_first", model="higher", dur_dir="above"),
        dict(silent=["D"], sil_ref="common", repeat="above", context=True),
        dict(prior="insufficient", silent=["A"], dur_dir="above", model="higher", band="review_next"),
        dict(tie=True, silent=["E"], model="lower", dur_dir="below"),
        dict(dur_dir="at_q90", dur_ref="n21", silent=["A"], sil_ref="common", band="review_next"),
        dict(hide_location="B", silent=["E"], band="review_next", model="higher", dur_dir="above"),
        dict(silent=list(ALL), context=True, dur_dir="below", model="lower", band="review_first"),
        dict(repeat="below", silent=["A"], prior="n29"),
        dict(dur_dir="q90_plus", dur_ref="n21", silent=["E"], sil_ref="common", model="unavailable", context=True),
    ],
}
PILOT = {
    "supported": [dict(dur_dir="above", band="review_next", model="lower", repeat="above"),
                  dict(band="review_first", repeat="below")],
    "silence": [dict(silent=["B"], sil_ref="common", repeat_role="A"),
                dict(silent=["C", "D", "E"], dur_dir="above", model="higher", band="review_next")],
    "coverage": [dict(silent=["C"], context=True),
                 dict(drop_mapping=["A"], hide_location="E", band="review_first", model="higher", dur_dir="above")],
    "boundary": [dict(dur_dir="q90_plus", dur_ref="n21", band="review_first"),
                 dict(prior="n30", dur_ref="n20", model="lower", dur_dir="below")],
    "ranking": [dict(band="review_first", model="unavailable", dur_dir="below"),
                dict(model="lower", repeat="above", context=True)],
    "multiple": [dict(silent=["A", "E"], sil_ref="common", prior="insufficient", band="review_first", model="higher",
                      dur_dir="above"),
                 dict(empty=True, dur_ref="insufficient", model="unavailable")],
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def features(recipe: dict) -> dict:
    f = json.loads(json.dumps(DEFAULT))
    f.update(json.loads(json.dumps(recipe)))
    if f["empty"]:
        f["silent"], f["context"] = list(ALL), False
    f["silent"] = sorted(f["silent"])
    sr = f["sil_ref"]
    f["sil_ref"] = {r: (sr[r] if isinstance(sr, dict) else sr) for r in f["silent"]}
    f["drop_mapping"] = sorted(f["drop_mapping"])
    if f["dur_dir"] in BOUNDARY_DIRS or f["repeat"] == "at_q90":
        require(f["dur_ref"] == "n21", "exact order-statistic boundaries need 21 references")
    if N_NEG[f["dur_ref"]] < 20:
        require(f["model"] == "unavailable" and f["repeat"] == "within", "insufficient reference has no model/repeat")
    if "exact20" in f["sil_ref"].values():
        require(N_NEG[f["dur_ref"]] % 5 == 0, "a 20% share needs n divisible by 5")
    return f


def signature(f: dict) -> str:
    return json.dumps(f, sort_keys=True)


def _times(start, count, step):
    return [round(start + k * step, 1) for k in range(count)]


def build(split, category, recipe, task_idx, sid, rng) -> dict:
    f = features(recipe)
    _, number, title, mu0, texts, locs = TASKS[task_idx]
    sensor = {r: f"{PREFIX[r]}{100 + 10 * task_idx + ROLE_IDX[r]}" for r in ROLE_IDX}
    steps = []
    for text, roles in zip(texts, STEP_ROLES):
        roles = [r for r in roles if r not in f["drop_mapping"]]
        steps.append({"text": text, "sensors": [sensor[r] for r in roles], "note": MULTI_NOTE if len(roles) == 2 else None})
    linked = [r for r in ALL if r not in f["drop_mapping"]]
    require(set(f["silent"]) <= set(linked), "silent roles must be step-linked")
    locations = {sensor[r]: locs[r] for r in ALL if r != f["hide_location"]}
    mu = float(mu0 * (0.85 + 0.3 * rng.random()))
    n_neg = N_NEG[f["dur_ref"]]
    n_pos = PRIOR_TOTAL[f["prior"]] - n_neg
    require(n_pos >= 1, "need at least one labelled positive reference")
    neg = [round(float(mu * (b + j)), 1) for b, j in zip(np.linspace(0.72, 1.28, n_neg), rng.uniform(-0.008, 0.008, n_neg))]
    require(len(set(neg)) == n_neg and min(neg) > 5, "reference durations must be distinct and positive")
    xs = sorted(neg)
    q10, q50, q90 = (O.quantile(xs, p) for p in (10, 50, 90))
    dd = f["dur_dir"]
    if dd == "within":
        d = round((q50 + O.quantile(xs, 62)) / 2, 1)
        while d in xs:
            d = round(d + 0.1, 1)
    elif dd == "above":
        d = round(q90 + 0.25 * (q90 - q10), 1)
    elif dd == "below":
        d = round(q10 - 0.25 * (q90 - q10), 1)
    elif dd == "at_q90":
        d = xs[18]
    elif dd == "q90_plus":
        d = round(xs[18] + 0.1, 1)
        require(d < xs[19], "boundary increment collides")
    elif dd == "at_q10":
        d = xs[2]
    else:
        d = round(xs[2] - 0.1, 1)
        require(d > xs[1], "boundary decrement collides")
    d = float(d)
    require(d > 20, "duration too short")
    role = f["repeat_role"]
    fired_linked = [r for r in linked if r not in f["silent"]]
    if f["repeat"] != "within":
        require(role in fired_linked, "repeat role must be a fired step-linked sensor")
    counts = {}
    for r in linked:
        cls = f["sil_ref"].get(r, "rare")
        if r == role and f["repeat"] == "below":
            vals, k0 = rng.integers(4, 7, n_neg), 0
        else:
            vals = rng.integers(1, 4, n_neg)
            k0 = {"rare": 1, "common": math.ceil(0.36 * n_neg), "exact20": n_neg // 5}[cls]
        vals[rng.choice(n_neg, k0, replace=False)] = 0
        counts[r] = [int(v) for v in vals]
    target_count = {r: 2 for r in ALL}
    if f["repeat"] in ("above", "at_q90", "below"):
        c = counts[role]
        q90c = O.r1(O.quantile(c, 90))
        target_count[role] = {"above": int(math.floor(q90c)) + 2, "below": 1,
                              "at_q90": int(sorted(c)[18])}[f["repeat"]]
    step = max(0.5, round(0.015 * d, 1))
    frac = dict(FRAC)
    if f["tie"]:
        frac["B"] = frac["A"]
    if f["timing"] == "late_start":
        frac = {r: 0.55 + 0.4 * v for r, v in frac.items()}
    fired_roles = [r for r in ALL if r not in f["silent"] and not f["empty"]]
    events = []
    for r in fired_roles:
        if f["timing"] == "early_only" and r == "A":
            ts = _times(0.05 * d, target_count[r], step)
        elif f["timing"] == "end_event" and r == "E":
            ts = [round(d - (target_count[r] - 1 - k) * step, 1) for k in range(target_count[r])]
        else:
            ts = _times(frac[r] * d, target_count[r], step)
        if f["half"]:
            ts = [math.floor(2 * t) / 2 + 0.25 for t in ts]
        events += [[t, sensor[r], STATES[PREFIX[r]][k % 2]] for k, t in enumerate(ts)]
    if f["context"]:
        ts = _times(0.30 * d, 2, step) + _times(0.62 * d, 2, step)
        events += [[t, sensor["X"], STATES["VH"][k % 2]] for k, t in enumerate(ts)]
    events.sort(key=lambda e: (e[0], e[1]))
    require(all(0 <= e[0] <= d for e in events) and len({tuple(e) for e in events}) == len(events), "bad events")
    if f["model"] == "unavailable":
        model = {"available": False}
    else:
        c = O.r1(q50)
        require(d != c, "model direction needs a duration away from the typical one")
        s = 1 if d > c else -1
        b = {"higher": s, "lower": -s, "same": 0}[f["model"]] * 3 / (q90 - q10)
        model = {"available": True, "a": BAND_A[f["band"]], "b": float(b), "c": c}
    score = O.sigmoid(model["a"] + model["b"] * (d - model["c"])) if model["available"] else BAND_SCORE[f["band"]]
    rank = int({"review_first": rng.integers(1, 41), "review_next": rng.integers(41, 121),
                "routine": rng.integers(121, 401)}[f["band"]])
    refs = []
    for j in range(n_neg):
        refs.append({"label": "negative", "duration": neg[j],
                     "counts": {sensor[r]: counts[r][j] for r in linked if counts[r][j]}})
    for j in range(n_pos):
        refs.append({"label": "positive", "duration": round(float(mu * rng.uniform(1.05, 1.7)), 1),
                     "counts": {sensor[r]: int(rng.integers(0, 5)) for r in linked}})
    score = float(score)
    order = rng.permutation(len(refs))
    references = []
    for k, j in enumerate(order):
        r = refs[j]
        references.append({"id": f"{sid}-r{k:02d}", "person": f"{sid}-p{k:02d}", "fold": 1, **r})
    scn = {"id": sid, "split": split, "category": category, "design": f,
           "task": {"number": number, "title": title, "steps": steps, "locations": locations,
                    "sensors": sorted(sensor.values())},
           "target": {"id": f"{sid}-t", "person": f"{sid}-q", "fold": 0, "duration": d, "events": events,
                      "score": score, "rank": rank, "of": 400, "band": f["band"]},
           "references": references, "model": model}
    t = O.truth(scn)
    if f["dur_ref"] != "insufficient" and N_NEG[f["dur_ref"]] >= 20:
        require(t["dur_ref"]["direction"] == BOUNDARY_DIRS.get(dd, dd), f"{sid}: duration direction not as designed")
    if model["available"]:
        require(t["model"]["direction"] == f["model"], f"{sid}: model direction not as designed")
    for r in fired_linked:
        if n_neg >= 20 and r in [x for x in linked]:
            want = {"above": "above", "below": "below"}.get(f["repeat"], "within") if r == role else "within"
            require(t["repeat"][sensor[r]]["direction"] == want, f"{sid}: repeat direction not as designed")
    return scn


def generate(seed: int) -> dict:
    out, seen = {"pilot": [], "evaluation": []}, {}
    for split, table, tasks, code in (("pilot", PILOT, range(0, 4), 1), ("evaluation", EVALUATION, range(4, 14), 2)):
        tasks = list(tasks)
        rows = []
        for c, (cat, recipes) in enumerate(table.items()):
            for k, recipe in enumerate(recipes):
                sig = signature(features(recipe))
                require(sig not in seen, f"duplicate scenario design: {split} {cat} {k} = {seen.get(sig)}")
                seen[sig] = (split, cat, k)
                idx = tasks[(2 * c + k) % 4] if split == "pilot" else tasks[(k + 3 * c) % 10]
                rows.append((cat, k, recipe, idx))
        perm = np.random.default_rng([seed, code]).permutation(len(rows))
        for n, j in enumerate(perm):
            cat, k, recipe, idx = rows[j]
            sid = f"tsyn-{split[0]}{n + 1:02d}"
            out[split].append(build(split, cat, recipe, idx, sid, np.random.default_rng([seed, code, j])))
    return out
