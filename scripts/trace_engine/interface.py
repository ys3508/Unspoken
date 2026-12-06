"""The only inputs here are source records, not precomputed ledgers or verdicts."""
import math
import re

from trace_engine import data as D, e0, ledger, renderer, schema, verifier


def require(ok, message):
    if not ok:
        raise ValueError(message)


def keys(obj, required):
    require(type(obj) is dict and set(obj) == set(required.split()), "unexpected or missing record fields")


def text_id(s):
    require(isinstance(s, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", s), "invalid local identifier")
    return s


def number(n):
    require(type(n) in (int, float) and 0 <= n <= 2**53 - 1, "invalid nonnegative finite number")
    return n


def parse_activity(row, target):
    keys(row, "id person fold task duration events " + ("ranking" if target else "label"))
    task = row["task"]
    require(type(task) is int and 1 <= task <= 8, "unknown task")
    require(type(row["fold"]) is int and row["fold"] >= 0, "invalid fold")
    duration = number(row["duration"])
    require(duration > 0, "activity needs a positive duration")
    require(type(row["events"]) is list, "events must be a list")
    events, seen, last = [], set(), -1
    for event in row["events"]:
        keys(event, "t sensor msg")
        t = number(event["t"])
        require(last <= t <= duration, "unordered or out-of-window event")
        sensor, msg = event["sensor"], event["msg"]
        require(type(sensor) is str and schema.SENSOR_RE.fullmatch(sensor), "invalid sensor")
        require(type(msg) is str and re.fullmatch(r"[\w.+-]{1,48}", msg, re.ASCII), "invalid state")
        key = (t, sensor, msg)
        require(key not in seen, "duplicate event")
        seen.add(key)
        events.append(D.U.Event(*key))
        last = t
    a = D.Activity(text_id(row["id"]), text_id(row["person"]), task, row.get("label"), row["fold"], duration, events)
    if not target:
        require(a.label in ("unknown", "excluded", "positive", "negative"), "invalid reference label")
        return a
    r = row["ranking"]
    keys(r, "rank of score band")
    require(type(r["rank"]) is int and type(r["of"]) is int and 1 <= r["rank"] <= r["of"], "invalid rank")
    band = ("review_first" if r["rank"] <= math.ceil(.10 * r["of"]) else
            "review_next" if r["rank"] <= math.ceil(.30 * r["of"]) else "routine")
    require(r["band"] == band and number(r["score"]) <= 1, "inconsistent ranking")
    a.rank, a.n_ranked, a.score, a.band = r["rank"], r["of"], r["score"], band
    return a


def from_fixture(obj):
    keys(obj, "version origin activity training")
    require(obj["version"] == "trace-input/1" and obj["origin"] == "synthetic", "expected labelled synthetic fixture")
    a = parse_activity(obj["activity"], True)
    require(type(obj["training"]) is list, "training must be an array")
    tr = [parse_activity(r, False) for r in obj["training"]]
    require(len({b.iid for b in [a, *tr]}) == len(tr) + 1, "duplicate activity identity")
    return a, ledger.build(a, training=tr)


def review(lg, origin, proposal=None):
    result = verifier.verify_output(e0.propose(lg) if proposal is None else proposal, lg)
    rendered = renderer.render(result["items"], lg["task"], ledger=lg, outcome=result["outcome"])
    return {"version": "trace-review/1", "origin": origin, "scope": lg["scope"],
            "selector": "E0" if proposal is None else "supplied", "outcome": result["outcome"],
            "explanation": rendered, "evidence": lg["entries"], "audit": result}
