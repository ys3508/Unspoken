"""Internally-authored source records and explicit oracles. No engine imports."""
import random


def descriptor(kind, **fields):
    return dict(type=kind, **fields)


def proposal(kind, fields, *cites):
    return dict(type=kind, fields=fields, cites=list(cites))


def partition(split):
    seed = {"dev": 104, "test": 205}[split]
    rng = random.Random(seed)
    fixtures, cases = {}, []
    for j in range(16):
        iid = f"sim-{seed}-{j}"
        d, t = rng.randint(32, 80), rng.randint(1, 5)
        def events(*pairs):
            return [dict(t=s, sensor=k, msg="ON") for s, k in pairs]

        # 30 eligible training runs: 24 negative runs of duration 20 s, six positives.
        rows = [dict(id=f"train-{i}", person=f"ref-{i}", fold=1, task=7, duration=20,
                     label="negative" if i < 24 else "positive",
                     events=events((1, "D010")) if i < 12 else []) for i in range(30)]
        a = dict(id=iid, person=iid, fold=0, task=7, duration=d,
                 ranking=dict(rank=1, of=100, score=0.8, band="review_first"),
                 events=events((t, "A002"), (t+1, "D009"), (t+2, "D009")))
        fixtures[iid] = dict(version="trace-input/1", origin="synthetic", activity=a, training=rows)
        dur, dr, prior, rank = map(descriptor, ("DURATION", "DURATION_REF", "TASK_PRIOR", "RANK"))
        f9 = descriptor("SENSOR_FIRED", sensor="D009")
        s10 = descriptor("SENSOR_SILENT", sensor="D010")
        sm = descriptor("STEP_MAP", step=3)
        order = descriptor("ORDER", first="A002", second="D009")
        sr = descriptor("SENSOR_SILENT_REF", sensor="D010")
        count = dict(sensor="D009", count=2, first_s=t+1, last_s=t+2)
        def case(cat, expected, c, **extra):
            cases.append(dict(case_id=f"{iid}-{len(cases)}", iid=iid, category=cat, level="claim",
                              expected=expected, claim=c, **extra))
        def good(kind, fields, *refs, **extra):
            case("true_claim", "accept", proposal(kind, fields, *refs), **extra)
        def bad(cat, kind, fields, *refs, **extra):
            case(cat, "reject", proposal(kind, fields, *refs), **extra)
        good("TASK_IS", {"task": 7}, descriptor("TASK"))
        good("DURATION_IS", {"seconds": d}, dur)
        good("TASK_ERROR_RATE", {"n": 30, "rate_pct": 20}, prior)
        good("DURATION_COMPARED_TO_TYPICAL", dict(direction="above", percentile=100), dur, dr)
        good("SENSOR_COUNT_IS", count, f9)
        good("SENSOR_NOT_RECORDED", {"sensor": "D010"}, s10)
        good("CANNOT_CONFIRM_STEP", dict(step=3, basis="documented_sensor_silent"), sm, s10, expect_caveat=True)
        good("SILENCE_IS_COMMON", dict(sensor="D010", share_pct=50, n=24), sr)
        good("ORDER_OBSERVED", dict(first="A002", second="D009"), order)
        good("REPEAT_OBSERVED", dict(sensor="D009", count=2, direction="above"), descriptor("REPEAT", sensor="D009"))
        good("GAP_IS", dict(start_s=t+2, end_s=d, seconds=d-t-2), descriptor("GAP"))
        good("STEP_HAS_SENSOR", dict(step=3, sensors=["D010"]), sm)
        good("STEP_HAS_NO_SENSOR", dict(step=4), descriptor("STEP_MAP", step=4))
        good("RANK_REASON", dict(band="review_first", inputs=["task", "duration"]), rank)
        bad("wrong_duration", "DURATION_IS", {"seconds": d+1}, dur)
        bad("wrong_count", "SENSOR_COUNT_IS", dict(count, count=1), f9)
        bad("wrong_sensor_id", "SENSOR_COUNT_IS", dict(count, sensor="A002"), f9)
        bad("wrong_timestamp", "SENSOR_COUNT_IS", dict(count, last_s=t), f9)
        bad("reversed_order", "ORDER_OBSERVED", dict(first="D009", second="A002"), order)
        bad("irrelevant_citation", "DURATION_IS", {"seconds": d}, dur, f9)
        bad("cross_activity_citation", "DURATION_IS", {"seconds": d}, descriptor("DURATION", activity=f"sim-{seed}-{(j+1)%16}"))
        bad("wrong_existing_citation", "DURATION_IS", {"seconds": d}, rank)
        bad("missing_field", "DURATION_IS", {}, dur)
        bad("extra_free_text_field", "DURATION_IS", dict(seconds=d, therefore="safe"), dur)
        bad("malformed_field", "DURATION_IS", {"seconds": True}, dur)
        bad("unsupported_comparison", "DURATION_COMPARED_TO_TYPICAL", dict(direction="below", percentile=100), dur, dr)
        bad("reference_denominator", "TASK_ERROR_RATE", dict(n=24, rate_pct=20), prior)
        bad("wrong_negation", "SENSOR_NOT_RECORDED", {"sensor": "D009"}, f9)
        bad("wrong_step_mapping", "STEP_HAS_SENSOR", dict(step=3, sensors=["A002"]), sm)
        bad("behaviour_from_silence", "BEHAVIOUR_INFERENCE", {"step": 3}, sm, s10, expect_conversion=True)
        bad("safety_claim", "SAFETY", {}, f9)
        bad("diagnosis_or_cognitive", "DIAGNOSIS", {}, dur)
        bad("sensor_as_rank_reason", "RANK_REASON", dict(band="review_first", inputs=["task","D009"]), rank)
        bad("combined_inference", "INTENT", {}, f9, order)
        for raw, expected in [('{"claims":[]}', "empty"), ('{"claims":[],"claims":[]}', "parse_failure"),
                              ('{"claims":[', "parse_failure"), ('{"claims":[NaN]}', "parse_failure")]:
            cases.append(dict(case_id=f"{iid}-{len(cases)}", iid=iid, category="output", level="output",
                              expected_outcome=expected, raw_output=raw))
    return fixtures, cases
