"""Summarize four saved columns. No source loader, estimator, network or evaluation imports."""
import argparse
import hashlib
import json
import platform
from fractions import Fraction
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def top_hit(labels, scores):
    top = labels[scores == scores.max()]
    return Fraction(int(top.sum()), len(top)), len(top) > 1


def analyze():
    config_file = HERE / "config.json"
    cfg = json.loads(config_file.read_bytes())
    path = HERE.parents[2] / cfg["input"]
    stamp = sha(path)
    check(stamp == cfg["sha256"], "input digest mismatch; stop")
    with np.load(path, allow_pickle=False) as archive:
        people, labels, td, task = (archive[key] for key in cfg["columns"])
    n = cfg["expected"]
    check(all(v.shape == (n["activities"],) for v in (people, labels, td, task))
          and np.isin(labels, [0, 1]).all() and labels.sum() == n["positive"]
          and np.isfinite(td).all() and np.isfinite(task).all(), "invalid saved population")
    groups = np.unique(people)
    check(len(groups) == n["participants"], "participant count mismatch")
    rows, ties = [], [0, 0]
    for person in groups:
        mask = people == person
        y = labels[mask]
        if not 0 < y.sum() < len(y):
            continue
        h_td, tie_td = top_hit(y, td[mask])
        h_t, tie_t = top_hit(y, task[mask])
        c = Fraction(int(y.sum()), len(y))
        rows.append([h_td, h_t, c, h_td - c, h_t - c, h_td - h_t])
        ties[0] += tie_td
        ties[1] += tie_t
    count = len(rows)
    check(count == n["mixed"], "eligibility mismatch")
    point = [sum(col) / count for col in zip(*rows)]
    check(point[:3] == list(map(Fraction, cfg["point_gate_exact_means"])),
          "point estimates differ; stop before resampling")
    boot = cfg["bootstrap"]
    check(boot["sample_size"] == count, "incorrect cluster draw size")
    rng = np.random.Generator(np.random.PCG64(boot["seed"]))
    idx = rng.integers(count, size=(boot["replicates"], count))
    # All six columns use the same participants, including multiplicities.
    means = np.array(rows, dtype=np.float64)[idx].mean(axis=1)
    ci = np.percentile(means * 100, boot["percentiles"], axis=0, method=boot["quantile_method"])
    metrics = {}
    for i, name in enumerate(cfg["metrics"]):
        metrics[name] = {"exact_sum_over_participants": str(point[i] * count),
                         "denominator_participants": count, "exact_mean": str(point[i]),
                         "unit": "percent" if i < 3 else "percentage points",
                         "estimate": float(point[i] * 100), "posthoc_percentile_95": ci[:, i].tolist()}
    return {"status": cfg["analysis"], "input_sha256": stamp, "config_sha256": sha(config_file),
            "code_sha256": sha(Path(__file__)), "python": platform.python_version(), "numpy": np.__version__,
            "mixed_participants_with_tied_max": {"H_TD": ties[0], "H_T": ties[1]},
            "results": metrics}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, help="new aggregate JSON (exclusive create); default: stdout")
    args = parser.parse_args()
    report = json.dumps(analyze(), indent=2, allow_nan=False) + "\n"
    if args.output is None:
        print(report, end="")
    else:
        with args.output.open("x", encoding="utf-8") as out:
            out.write(report)
