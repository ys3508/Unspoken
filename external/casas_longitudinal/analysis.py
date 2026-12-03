"""M0 and M1 only. Imported by the guarded formal entry point after release verification."""
import bisect
import math
import random
import statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from functools import lru_cache
from zipfile import ZipFile

from fetch import CACHE
from inventory import parse, sensor_days

MEAN = st.fmean


@lru_cache(maxsize=32)
def window(year, month, weekday, occurrence, start, end):
    first=datetime(year,month,1)
    day=first+timedelta(days=(weekday-first.weekday())%7+7*(occurrence-1))
    return day.replace(hour=start),day.replace(hour=end)


def crosses_dst(a, b, rule):
    if b<=a:
        return False
    for year in range(a.year,b.year+1):
        for m,w,n in rule["local_month_weekday_occurrence"]:
            left,right=window(year,m,w,n,rule["start_hour"],rule["end_hour"])
            if a<=right and b>=left:
                return True
    return False


def episodes(home, spec, mapping, cfg):
    hh = home != "aruba"
    q, active, intervals, seen, times = Counter(), {}, [], set(), []
    mode = cfg["annotation_mode"]
    last = None
    with ZipFile(CACHE/spec["filename"]) as z, z.open(f"labeled/{home}.csv" if hh else "aruba.txt") as f:
        for raw in f:
            q["source_rows"] += 1
            rec = parse(raw, hh, q)
            if not rec:
                continue
            ts,sensor,val,label,kind = rec
            key = ts,sensor,val
            if key in seen:
                q["duplicate_events_removed"] += 1
                continue
            seen.add(key)
            times.append(ts)
            if label not in mapping:
                raise ValueError("unmapped literal in verified input")
            if mode == "markers":
                q["begin_markers"] += kind=="begin"
                q["end_markers"] += kind=="end"
                if kind == "begin":
                    q["unmatched_begin"] += label in active
                    active[label] = ts
                elif kind == "end":
                    if label not in active:
                        q["unmatched_end"] += 1
                    else:
                        intervals.append((active.pop(label),ts,label))
            elif mode == "per_event":
                if kind in ("begin","end"):
                    raise ValueError("unexpected marker in per-event home")
                if last and last[2] != label:
                    intervals.append(last)
                    last = None
                if label:
                    last = (last[0] if last else ts,ts,label)
            else:
                raise ValueError("unknown annotation format")
    if last:
        intervals.append(last)
    q["unmatched_begin"] += len(active)
    q["events_kept"] = len(seen)
    del seen
    days,median,low,outage,gaps = sensor_days(times)
    del times
    off = low|outage
    q.update(dict(calendar_days=len(days), low_event_days=len(low), complete_outage_days=len(outage),
                  unavailable_sensor_days=len(off), gap_count_24h=gaps, paired_or_run_intervals=len(intervals)))
    for reason in ("excluded_by_mapping","excluded_dst","excluded_invalid_duration","excluded_same_class_overlap",
                   "excluded_unavailable_endpoint","unmatched_begin","unmatched_end","duplicate_events_removed",
                   "blank_lines","invalid_required_field","invalid_timestamp","duration_nonpositive",
                   "duration_over_24h_non_dst","over_24h_also_dst","relax_overlap_excluded","relax_overlap_candidates"):
        q.setdefault(reason,0)
    temp = defaultdict(list)
    for a,b,label in intervals:
        c = mapping[label]
        if c == "EXCLUDE":
            q["excluded_by_mapping"] += 1
        elif b<=a:
            q["duration_nonpositive"] += 1
            q["excluded_invalid_duration"] += 1
        elif crosses_dst(a,b,cfg["dst"]):
            q["excluded_dst"] += 1
            q["over_24h_also_dst"] += (b-a).total_seconds()>cfg["max_valid_seconds"]
        elif (b-a).total_seconds() > cfg["max_valid_seconds"]:
            q["duration_over_24h_non_dst"] += 1
            q["excluded_invalid_duration"] += 1
        else:
            temp[c].append((a,b))
    good, annotated = {},set()
    for c,rs in temp.items():
        rs.sort()
        keep = []
        max_end = None
        if c=="RELAX":
            q["relax_overlap_candidates"]=len(rs)
        for i,(a,b) in enumerate(rs):
            overlap = (max_end is not None and a<max_end) or (i+1<len(rs) and rs[i+1][0]<b)
            max_end = b if max_end is None else max(b,max_end)
            if overlap:
                q["excluded_same_class_overlap"] += 1
                if c=="RELAX":
                    q["relax_overlap_excluded"] += 1
            elif a.date() in off or b.date() in off:
                q["excluded_unavailable_endpoint"] += 1
            else:
                keep.append((a,b,math.log((b-a).total_seconds())))
                # Activity-day catalog includes both endpoint dates for overnight annotations.
                annotated.update((a.date(),b.date()))
        if keep:
            good[c] = keep
    q["valid_episodes"] = sum(map(len,good.values()))
    q["annotated_available_days"] = len(annotated)
    q["available_days_without_valid_annotation"] = len(days)-len(off)-len(annotated)
    return good, annotated, q


def population(donors, minimum_homes):
    if len(donors) < minimum_homes:
        return None
    # Integer weights avoid floating-point bias at ECDF jump boundaries.
    den = math.lcm(*(len(d) for d in donors))
    weights = Counter()
    for ys in donors:
        unit = den//len(ys)
        for y in ys:
            weights[y] += unit
    target, result, cum = den*len(donors),[],0
    for y,w in sorted(weights.items()):
        cum += w
        if not result and 10*cum >= target:
            result.append(y)
        if 10*cum >= 9*target:
            result.append(y)
            break
    return tuple(result)


def personal(ys):
    k = (len(ys)+1)//10
    ordered = sorted(ys)
    return ordered[k-1],ordered[-k]


def metrics(y, limits, penalty):
    l,u = limits
    return {"IS":u-l+penalty*max(0,l-y)+penalty*max(0,y-u),
            "coverage":float(l<=y<=u),"width_log":u-l,"width_factor":math.exp(u-l),
            "low":int(y<l),"high":int(y>u)}


def predictions(homes, cfg):
    paired, attr = {},{}
    for h,classes in homes.items():
        paired[h],attr[h] = {},{}
        for c,rs in classes.items():
            donors = [[e[2] for e in cs[c]] for p,cs in homes.items() if p!=h and
                      len(cs.get(c,()))>=cfg["m0_min_episodes_per_donor"]]
            m0 = population(donors,cfg["m0_min_other_homes"])
            ends,ys = [r[1] for r in rs],[r[2] for r in rs]
            pairs=[]
            # No same-class overlaps survive QC; ends are nondecreasing in start order.
            if ends != sorted(ends):
                raise ValueError("unexpected interval ordering after QC")
            a0=a1=0
            for i,(a,b,y) in enumerate(rs):
                n = bisect.bisect_left(ends,a,0,i)
                unavailable = i<cfg["warmup_episodes"] or n<cfg["m1_min_history"]
                a0 += m0 is None
                a1 += unavailable
                if m0 is None or unavailable:
                    continue
                lim = personal(ys[max(0,n-cfg["m1_max_history"]):n])
                full = personal(ys[:n])
                penalty=cfg["out_of_range_penalty"]
                pairs.append(dict(start=a,end=b,y=y,limits=(m0,lim),m0=metrics(y,m0,penalty),
                                  m1=metrics(y,lim,penalty),all_IS=metrics(y,full,penalty)["IS"]))
            attr[h][c] = dict(valid=len(rs),donor_homes=len(donors),m0_abstain=a0,m1_abstain=a1,
                              warmup=min(len(rs),cfg["warmup_episodes"]),common=len(pairs),
                              m0_abstain_rate=a0/len(rs),m1_abstain_rate=a1/len(rs),
                              used=len(pairs)>=cfg["common_min_per_home_class"])
            if attr[h][c]["used"]:
                paired[h][c]=pairs
    return paired,attr


def linear_quantile(x,p):
    at=(len(x)-1)*p
    i=math.floor(at)
    return x[i]+(x[min(i+1,len(x)-1)]-x[i])*(at-i)


def interval(values, cfg, infer):
    vals=[v for v in values if v is not None]
    if not vals:
        return dict(n=0,mean=None,ci95=None)
    result=dict(n=len(vals),mean=MEAN(vals),ci95=None)
    if infer and len(vals)>=cfg["minimum_homes_for_inference"]:
        rng=random.Random(cfg["bootstrap_seed"])
        draws=sorted(MEAN(rng.choices(vals,k=len(vals))) for _ in range(cfg["bootstrap_replicates"]))
        result["ci95"]=[linear_quantile(draws,p/100) for p in cfg["ci_percentiles"]]
    return result


def home_metrics(pairs,days,cfg):
    each, flat = {},[]
    for c,rows in sorted(pairs.items()):
        each[c]={arm:{metric:MEAN(r[arm][metric] for r in rows)
                      for metric in ("IS","coverage","width_log","width_factor")} for arm in ("m0","m1")}
        each[c]["S2_delta"] = MEAN(r["all_IS"]-r["m0"]["IS"] for r in rows)
        each[c]["common_n"] = len(rows)
        flat.extend(rows)
    a=min(r["start"].date() for r in flat)
    # Follow-up ends on the last observed calendar day, including eligible weeks with zero flags.
    counts=Counter((d-a).days//7 for d in days if d>=a)
    weeks=sorted(w for w,k in counts.items() if k>=cfg["min_valid_days_per_week"])
    eligible_weeks=set(weeks)
    out=dict(classes=len(pairs),common_n=len(flat),valid_weeks=len(weeks),
             burden_episodes=sum((r["start"].date()-a).days//7 in eligible_weeks for r in flat))
    for arm in ("m0","m1"):
        for k in ("IS","coverage","width_log","width_factor"):
            out[arm+"_"+k] = MEAN(t[arm][k] for t in each.values())
        out[arm+"_coverage_minus_target"]=out[arm+"_coverage"]-cfg["target_coverage"]
        out[arm+"_abs_coverage_gap"]=abs(out[arm+"_coverage_minus_target"])
        byweek=defaultdict(Counter)
        for r in flat:
            w=(r["start"].date()-a).days//7
            for k in ("high","low"):
                byweek[w][k]+=r[arm][k]
        totals=[byweek[w]["high"]+byweek[w]["low"] for w in weeks]
        out["flags_count_"+arm]=sum(totals)
        for k in ("high","low"):
            out[arm+"_"+k+"_per_week"]=MEAN(byweek[w][k] for w in weeks) if weeks else None
        out[arm+"_flags_per_week"]=MEAN(totals) if weeks else None
        out[arm+"_weekly_cv"]=st.stdev(totals)/MEAN(totals) if len(totals)>1 and sum(totals)>0 else None
    out["D"]=out["m1_IS"]-out["m0_IS"]
    out["S1_delta"]=MEAN(r["m1"]["IS"]-r["m0"]["IS"] for r in flat)
    out["S2_delta"]=MEAN(t["S2_delta"] for t in each.values())
    for k in list(out):
        if k.startswith("m0_"):
            k=k[3:]
            x,y=out["m1_"+k],out["m0_"+k]
            out["diff_"+k]=None if x is None or y is None else x-y
    return out,each


def demo(paired,homes):
    if not homes:
        return {"status":"no eligible home"}
    h=min(homes,key=lambda k:(-homes[k]["common_n"],int(k[2:]) if k.startswith("hh") else math.inf,k))
    cs=paired[h]
    focus="SLEEP" if "SLEEP" in cs else min(cs,key=lambda c:(-len(cs[c]),c))
    dates=defaultdict(set)
    for c,rs in cs.items():
        for r in rs:
            dates[r["start"].date()].add(c)
    lo,hi=min(dates),max(dates)
    threshold=lo+timedelta(days=((hi-lo).days+1)*2//3)
    d=next((d for d in sorted(dates) if d>=threshold and len(dates[d])>=3),None)
    obj=dict(home=h,focus=focus,date=d.isoformat() if d else None,
             notice="这是时长落在参考范围之外，不代表出错或需要帮助。")
    if d:
        obj["episodes"]=[dict(category=c,start=r["start"].isoformat(),actual_seconds=(r["end"]-r["start"]).total_seconds(),
                              **{a:dict(seconds=[math.exp(v) for v in lim],
                                        flag="high" if r[a]["high"] else "low" if r[a]["low"] else "inside")
                                 for a,lim in zip(("m0","m1"),r["limits"])})
                         for _,c,r in sorted((r["start"],c,r) for c,rs in cs.items() for r in rs if r["start"].date()==d)]
    else:
        obj["status"]="no qualifying date; no substitution"
    return obj
