"""Stage 1 only. Never construct activity intervals, or compute an activity duration."""
import csv
import hashlib
import json
import re
import statistics
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile

from fetch import CACHE, CONFIG, HOMES, ROOT, fetch

OUT = ROOT / "inventory"
DAY = timedelta(days=1)
META = "https://zenodo.org/records/15708568"
QUOTE_HH = "hh101-hh106 hh108-hh120 hh122-hh130 | 1 | hh: older adults living independently in retirement community"
QUOTE_ARUBA = "aruba | 1 | community-dwelling older adult"
MARK = re.compile(rb'([^=]+)="(begin|end)"')


def parse(row, hh, q):
    row = row.strip()
    if not row:
        q["blank_lines"] += 1
        return None
    p = row.split(b",") if hh else row.split()
    if len(p) < 4 or not all(x.strip() for x in p[:4]):
        q["invalid_required_field"] += 1
        return None
    try:
        ts = datetime.fromisoformat((p[0]+b" "+p[1]).decode("ascii"))
        if ts.tzinfo is not None:
            raise ValueError("expected local time")
    except (ValueError, UnicodeError):
        q["invalid_timestamp"] += 1
        return None
    fields = [t.strip() for t in p[4:] if t.strip()]
    if hh:
        if len(set(fields)) > 1:
            raise ValueError("Conflicting label columns; adjudicate without looking at durations")
        if len(fields) > 1:
            q["repeated_identical_label_column"] += 1
        label = fields[0] if fields else b""
        m = MARK.fullmatch(label)
        label, kind = m.groups() if m else (label, b"plain" if label else b"none")
    elif not fields:
        label, kind = b"", b"none"
    elif len(fields) == 2 and fields[-1] in (b"begin", b"end"):
        label, kind = fields
    else:
        raise ValueError("Unexpected Aruba annotation format")
    return ts, p[2].strip(), p[3].strip(), label.decode("utf-8"), kind.decode("ascii")


def sensor_days(stamps):
    stamps.sort()
    lo, hi = stamps[0].date(), stamps[-1].date()
    counts = Counter(t.date() for t in stamps)
    all_days = [lo+i*DAY for i in range((hi-lo).days+1)]
    median = statistics.median([counts[d] for d in all_days])
    low = {d for d in all_days if counts[d] < .1*median}
    outage, gaps = set(), 0
    for a,b in zip(stamps, stamps[1:]):
        if b-a >= DAY:
            gaps += 1
            curr = a.date()+DAY
            while datetime.combine(curr+DAY,time()) <= b:
                outage.add(curr)
                curr += DAY
    return all_days, median, low, outage, gaps


def scan(stream, hh):
    q, days, labels = Counter(), Counter(), defaultdict(Counter)
    first, full = hashlib.sha256(), hashlib.sha256()
    # Exact keys (not a Bloom filter); bound RAM to one household. First source occurrence wins.
    seen, stamps = {}, []
    active = set()
    unmatched = Counter()
    formats = Counter()
    for row in stream:
        q["source_rows"] += 1
        rec = parse(row, hh, q)
        if rec is None:
            continue
        ts, sensor, value, label, kind = rec
        key = b"\t".join([ts.isoformat(timespec="microseconds").encode("ascii"), sensor, value])+b"\n"
        if key in seen:
            q["duplicate_events_removed"] += 1
            if seen[key] != (label, kind):
                q["duplicates_with_different_annotation"] += 1
            continue
        seen[key] = (label, kind)
        if len(seen) <= 1000:
            first.update(key)
        full.update(key)
        if stamps and ts < stamps[-1]:
            q["source_clock_backsteps"] += 1
        stamps.append(ts)
        days[ts.date()] += 1
        labels[label][kind] += 1
        formats[kind] += 1
        if kind == "begin":
            if label in active:
                unmatched["unmatched_begin"] += 1
            active.add(label)
        if kind == "end":
            if label in active:
                active.remove(label)
                q["paired_marker_count_pre_filter"] += 1
            else:
                unmatched["unmatched_end"] += 1
    if not stamps:
        raise ValueError("no usable events")
    unmatched["unmatched_begin"] += len(active)
    all_days, median, low, outage, gaps = sensor_days(stamps)
    lo, hi = all_days[0], all_days[-1]
    return dict(date_start=str(lo), date_end=str(hi), calendar_days=len(all_days), event_days=len(days),
                source_rows=q["source_rows"], events_kept=len(seen), duplicate_events_removed=q["duplicate_events_removed"],
                duplicates_with_different_annotation=q["duplicates_with_different_annotation"], blank_lines=q["blank_lines"],
                invalid_required_field=q["invalid_required_field"], invalid_timestamp=q["invalid_timestamp"],
                repeated_label_column=q["repeated_identical_label_column"], clock_backsteps=q["source_clock_backsteps"],
                daily_event_median=median, low_event_days=len(low), offline_gap_days=len(outage),
                sensor_unavailable_days=len(low|outage), sensor_gaps_at_least_24h=gaps,
                annotation_format="begin/end + plain labels" if formats["begin"] and formats["plain"]
                else "begin/end" if formats["begin"] else "per-event",
                paired_markers_pre_filter=q["paired_marker_count_pre_filter"], unmatched_begin=unmatched["unmatched_begin"],
                unmatched_end=unmatched["unmatched_end"], first1000_sha256=first.hexdigest(),
                all_events_sha256=full.hexdigest()), labels


def write_csv(name, rows):
    with (OUT/name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    started = datetime.now(timezone.utc).isoformat()
    cfg = fetch()
    if cfg["households"] != HOMES or len(HOMES) != 28:
        raise SystemExit("candidate roster differs")
    OUT.mkdir(exist_ok=True)
    rows, sets, counts = [], {}, []
    for spec in cfg["sources"]:
        hh = spec["record"] == 15708568
        with ZipFile(CACHE/spec["filename"]) as z:
            names = Counter(z.namelist())
            for home in HOMES:
                if (home != "aruba") != hh:
                    continue
                member = f"labeled/{home}.csv" if hh else "aruba.txt"
                r = dict(home=home, record=spec["record"], member=member, residents=1, older_adult=True,
                         official_source=META, source_quote=QUOTE_HH if hh else QUOTE_ARUBA)
                if names[member] > 1:
                    raise ValueError("duplicate archive member: "+member)
                if not names[member]:
                    r.update(status="excluded_missing_member")
                    rows.append(r)
                    continue
                if re.fullmatch(r"(P?[0-9]+)\.txt", Path(member).name, re.I):
                    raise ValueError("member overlaps laboratory filename namespace")
                with z.open(member) as f:
                    data, labels = scan(f, hh)
                rows.append(dict(r, status="eligible", **data))
                sets[home] = labels
                print("inventoried", home, flush=True)
    observed = [r for r in rows if r["status"] == "eligible"]
    pairs = []
    for a,b in combinations(observed,2):
        equal_prefix = a["first1000_sha256"] == b["first1000_sha256"]
        identical = equal_prefix and a["all_events_sha256"] == b["all_events_sha256"] and a["events_kept"] == b["events_kept"]
        if identical:
            # HOMES is in numeric order; the unnumbered Aruba follows HH.
            b["status"] = "excluded_identical_stream"
        pairs.append(dict(home_a=a["home"],home_b=b["home"],
                          date_ranges_intersect=max(a["date_start"],b["date_start"])<=min(a["date_end"],b["date_end"]),
                          identical_date_range=(a["date_start"],a["date_end"])==(b["date_start"],b["date_end"]),
                          identical_prefix_1000=equal_prefix, identical_full_sequence=identical))
    totals = defaultdict(Counter)
    for r in observed:
        for label, hist in sorted(sets[r["home"]].items()):
            count = dict(raw_label=label, events=hist.total(), begin=hist["begin"], end=hist["end"],
                         plain=hist["plain"], unlabeled=hist["none"])
            counts.append(dict(home=r["home"], **count))
            if r["status"] == "eligible":
                totals[label].update(hist)
    write_csv("labels_by_home.csv", counts)
    write_csv("review_input.csv", [dict(raw_label=label,events=h.total(),begin=h["begin"],end=h["end"],
                                       plain=h["plain"],unlabeled=h["none"]) for label,h in sorted(totals.items())])
    write_csv("homes.csv", rows)
    write_csv("pairwise.csv", pairs)
    eligible = [r for r in rows if r["status"] == "eligible"]
    result = dict(started_utc=started, completed_utc=datetime.now(timezone.utc).isoformat(),
                  config_sha256=hashlib.sha256(CONFIG.read_bytes()).hexdigest(), candidates=len(rows),
                  eligible=len(eligible), eligible_ids=[r["home"] for r in eligible], comparisons=len(pairs),
                  same_prefix=sum(p["identical_prefix_1000"] for p in pairs),
                  same_full_stream=sum(p["identical_full_sequence"] for p in pairs),
                  intersecting_date_ranges=sum(p["date_ranges_intersect"] for p in pairs),
                  totals={k:sum(r[k] for r in eligible) for k in ("source_rows","events_kept","blank_lines",
                     "duplicate_events_removed","duplicates_with_different_annotation","invalid_timestamp",
                     "invalid_required_field","unmatched_begin","unmatched_end","sensor_unavailable_days",
                     "offline_gap_days","low_event_days","sensor_gaps_at_least_24h","clock_backsteps")},
                  distinct_nonempty_labels=len(totals)-int("" in totals),
                  activity_durations_computed=False, interval_qc="deferred_until_mapping_freeze",
                  official_data_ids_overlap_with_lab_source_names=False,
                  decision="stop_less_than_10" if len(eligible)<10 else "await_label_reviews")
    (OUT/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    with (OUT/"execution.jsonl").open("a") as f:
        f.write(json.dumps(result,separators=(",",":"))+"\n")
    print(result["decision"])


if __name__ == "__main__":
    main()
