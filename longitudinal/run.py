"""One formal run, only at the approved release tag. Stage 1 does not invoke this."""
import argparse
import csv
import hashlib
import json
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from html import escape

from fetch import CACHE, CONFIG, ROOT, fetch, verify

TAG = "longitudinal-protocol-v1"


def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args],stderr=subprocess.DEVNULL)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def release():
    try:
        commit = git("rev-parse",f"refs/tags/{TAG}^{{commit}}").strip()
    except subprocess.CalledProcessError as exc:
        raise ValueError("no approved longitudinal protocol tag; no archive opened") from exc
    check(commit == git("rev-parse","HEAD").strip(), "HEAD is not at the frozen protocol tag")
    prefix=git("rev-parse","--show-prefix").decode().strip()
    for name in ("run.py","analysis.py","fetch.py","inventory.py","config.yaml","mapping.csv",
                 "freeze.json","requirements.txt",".python-version","timezone_sources.csv","PROTOCOL.md"):
        path=ROOT/name
        check(path.is_file() and not path.is_symlink() and
              git("show",f"{TAG}:{prefix}{name}") == path.read_bytes(),f"not identical to frozen object: {name}")
    lock=json.loads((ROOT/"freeze.json").read_text())
    check(sys.version.split()[0] == (ROOT/".python-version").read_text().strip(), "Python version mismatch")
    check(lock["config_sha256"]==digest(CONFIG) and lock["mapping_sha256"]==digest(ROOT/"mapping.csv"),
          "config/mapping hash mismatch")
    cfg=json.loads(CONFIG.read_text())
    check(cfg["status"]=="frozen" and cfg["tag_required_for_scoring"]==TAG,"not a frozen config")
    check(set(lock["review_receipts"])=={"ChatGPT","Claude"}, "incomplete label review receipts")
    for name, receipt in lock["review_receipts"].items():
        p=ROOT/"reviews"/f"{name.lower()}.md"
        check(p.is_file() and digest(p)==receipt and git("show",f"{TAG}:{prefix}reviews/{p.name}")==p.read_bytes(),
              "review receipt missing/different")
    with (ROOT/cfg["dst"]["timezone_source_file"]).open(newline="") as f:
        zones=list(csv.DictReader(f))
    check(len(zones)==len(cfg["households"]) and {r["home"] for r in zones}==set(cfg["households"])
          and all(r["official_source"] and r["treatment"]=="approved_local_window" for r in zones),
          "incomplete frozen home settings")
    check(cfg["mapping"]["sha256"]==digest(ROOT/cfg["mapping"]["file"]),"unapproved mapping")
    for name, expected in lock["source_sha256"].items():
        check(digest(ROOT/name)==expected,"frozen source differs: "+name)
    return cfg,commit.decode()


def csvout(path,rows,base_fields):
    keys=list(dict.fromkeys([*base_fields,*(k for row in rows for k in row)]))
    with path.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def forest(path,homes,primary):
    """Point estimates by home; only the overall estimate has a protocol-defined CI."""
    ci=primary.get("ci95")
    vals=[0.]+[r["D"] for r in homes.values()]+(ci or [])
    lo,hi=min(vals),max(vals)
    scale=lambda v:120+(v-lo)*500/(hi-lo if hi!=lo else 1.)
    height=108+22*len(homes)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="740" height="{height}" role="img">',
           '<title>Interval score difference: M1 minus M0; lower favors M1</title>',
           '<rect width="100%" height="100%" fill="white"/>',
           '<text x="12" y="22">M1 - M0, mean interval score (log seconds); lower favors M1</text>',
           f'<path d="M{scale(0)} 30 V{height-20}" stroke="gray" stroke-dasharray="3 3"/>']
    rows=[(h,r["D"]) for h,r in sorted(homes.items())]
    if primary.get("mean") is not None:
        rows.append(("Overall",primary["mean"]))
    for i,(h,v) in enumerate(rows):
        y=50+22*i
        parts += [f'<text x="12" y="{y+4}">{escape(h)}</text>',
                  f'<circle cx="{scale(v)}" cy="{y}" r="4" fill="#256451"/>',
                  f'<text x="640" y="{y+4}">{v:+.3f}</text>']
        if h=="Overall" and ci:
            parts.append(f'<path d="M{scale(ci[0])} {y} H{scale(ci[1])}" stroke="#256451" stroke-width="3"/>')
    path.write_text("\n".join(parts+["</svg>"]))


def compute(cfg, commit, out):
    from analysis import demo, episodes, home_metrics, interval, predictions

    with (ROOT/"mapping.csv").open(newline="") as f:
        rows=list(csv.DictReader(f))
    mapping={r["raw_label"]:r["canonical_or_EXCLUDE"] for r in rows}
    check(len(mapping)==len(rows) and mapping.get("")=="EXCLUDE","invalid frozen mapping")
    homes,days,ex={}, {}, {}
    sources={s["record"]:s for s in cfg["sources"]}
    for h in cfg["households"]:
        spec=sources[17180309 if h=="aruba" else 15708568]
        homes[h],days[h],ex[h]=episodes(h,spec,mapping,cfg)
    paired,attr=predictions(homes,cfg)
    stats,byclass={},{}
    for h,cs in paired.items():
        if len(cs)>=cfg["common_min_classes_per_home"]:
            stats[h],byclass[h]=home_metrics(cs,days[h],cfg)
            n=sum(v["valid"] for v in attr[h].values())
            for arm in ("m0","m1"):
                stats[h][arm+"_abstain_rate"]=sum(v[arm+"_abstain"] for v in attr[h].values())/n
            stats[h]["diff_abstain_rate"]=stats[h]["m1_abstain_rate"]-stats[h]["m0_abstain_rate"]
    infer=len(stats)>=cfg["minimum_homes_for_inference"]
    take=lambda k:interval([s[k] for s in stats.values()],cfg,infer)
    primary=take("D")
    ci=primary["ci95"]
    decision=("descriptive_only" if not ci else "M1_lower_IS" if ci[1]<0 else
              "M0_lower_IS" if ci[0]>0 else "inconclusive")
    sec={k:take(k) for k in sorted({k for s in stats.values() for k in s if k.startswith("diff_")})}
    denom=sum(v["valid"] for a in attr.values() for v in a.values())
    abstain={a:dict(n=sum(v[a+"_abstain"] for ac in attr.values() for v in ac.values()),denominator=denom)
             for a in ("m0","m1")}
    for v in abstain.values():
        v["rate"]=v["n"]/denom if denom else None
    statsrows=[dict(home=h,included=h in stats,**stats.get(h,{})) for h in cfg["households"]]
    exclusion_rows=[]
    for h,q in ex.items():
        for c,v in attr[h].items():
            if not v["used"]:
                q["excluded_classes_insufficient_common"]+=1
                q["common_episodes_in_excluded_classes"]+=v["common"]
        q["pooled_valid_classes"]=len(attr[h])
        q["pooled_common_episodes"]=sum(v["common"] for v in attr[h].values())
        for arm in ("m0","m1"):
            q[arm+"_abstain"]=sum(v[arm+"_abstain"] for v in attr[h].values())
        q["both_abstain"]=q["m0_abstain"]+q["m1_abstain"]-q["valid_episodes"]+q["pooled_common_episodes"]
        q["warmup"]=sum(v["warmup"] for v in attr[h].values())
        q["common_analyzed"]=stats.get(h,{}).get("common_n",0)
        q["common_episodes_in_excluded_classes"]+=0
        q["excluded_classes_insufficient_common"]+=0
        check(q["paired_or_run_intervals"]==q["valid_episodes"]+sum(q[k] for k in (
              "excluded_by_mapping","excluded_dst","excluded_invalid_duration","excluded_same_class_overlap",
              "excluded_unavailable_endpoint")),"interval flow mismatch")
        check(q["both_abstain"]>=0 and q["common_analyzed"]+q["common_episodes_in_excluded_classes"]
              ==q["pooled_common_episodes"],"comparison flow mismatch")
        for k,v in q.items():
            if k.startswith("excluded_") and k!="excluded_classes_insufficient_common":
                d=q["paired_or_run_intervals"]
            elif k=="excluded_classes_insufficient_common":
                d=q["pooled_valid_classes"]
            elif k=="common_episodes_in_excluded_classes":
                d=q["pooled_common_episodes"]
            elif k in ("m0_abstain","m1_abstain","both_abstain","warmup"):
                d=q["valid_episodes"]
            elif k=="relax_overlap_excluded":
                d=q["relax_overlap_candidates"]
            elif k in ("duration_nonpositive","duration_over_24h_non_dst","over_24h_also_dst"):
                d=q["paired_or_run_intervals"]
            elif k in ("unmatched_begin","unmatched_end"):
                d=q["begin_markers" if k=="unmatched_begin" else "end_markers"]
            elif k in ("blank_lines","invalid_timestamp","invalid_required_field","duplicate_events_removed"):
                d=q["source_rows"]
            elif k in ("low_event_days","complete_outage_days","unavailable_sensor_days","available_days_without_valid_annotation"):
                d=q["calendar_days"]
            else:
                d=None
            exclusion_rows.append(dict(home=h,reason=k,count=v,denominator=d,fraction=v/d if d else None))
    aggregate={k:sum(q[k] for q in ex.values()) for k in sorted({k for q in ex.values() for k in q})}
    result=dict(config_sha256=digest(CONFIG),commit=commit,tag=TAG,households=len(stats),primary_delta=primary,
                decision=decision,home_D_median=statistics.median(s["D"] for s in stats.values()) if stats else None,
                M1_better_homes=sum(s["D"]<0 for s in stats.values()),paired_secondary=sec,
                secondary_arm_means={k:take(k) for k in sorted({k for s in stats.values() for k in s
                                     if k.startswith(("m0_","m1_"))})},
                sensitivity={"S1":take("S1_delta"),"S2":take("S2_delta")},home_results=stats,
                class_results=byclass,availability=attr,abstentions=abstain,exclusions_by_home=ex,
                qc_counts=aggregate, demo=demo(paired,stats))
    (out/"results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    (out/"demo.json").write_text(json.dumps(result["demo"],ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    csvout(out/"per_home.csv",statsrows,["home","included","D"])
    csvout(out/"exclusions.csv",exclusion_rows,["home","reason","count","denominator","fraction"])
    forest(out/"forest.svg",stats,primary)
    msg={"M1_lower_IS":"M1 的平均区间评分更低。","M0_lower_IS":"M0 的平均区间评分更低。",
         "inconclusive":"没有确定证据表明哪个参考范围更准确。","descriptive_only":"不足 10 户，不作推断。"}[decision]
    report=["# 个人与群体时长参考范围","",f"纳入 {len(stats)} 户；{msg}",
            f"Δ = {primary['mean']}；住户 bootstrap 95% CI = {ci}。负数有利于 M1。",
            f"D(h) 中位数：{result['home_D_median']}；M1 得分较低：{result['M1_better_homes']}/{len(stats)}。",
            "", "| 描述指标（每户配对汇总） | M0 | M1 | 差值 M1−M0 [95% CI] |","|---|---:|---:|---|"]
    for k,v in sec.items():
        name=k[5:]
        report.append(f"| {name} | {result['secondary_arm_means']['m0_'+name]['mean']} | "
                      f"{result['secondary_arm_means']['m1_'+name]['mean']} | {v['mean']} {v['ci95']} |")
    report+=["",f"仅预设的敏感性分析：{result['sensitivity']}。",f"弃权（全部有效活动）：{abstain}。",
             "落在区间外不等于出错或需要帮助；每周标记数描述复核负担，不作为改进证据。",
             "各类排除计数、分母和可计算的比例见 exclusions.csv；每户配对结果见 per_home.csv。",
             "每户点和总体置信区间见 forest.svg（不以单户内事件作为独立住户）。",
             "", "## 预定演示", json.dumps(result["demo"],ensure_ascii=False,indent=2),"",
             "活动边界由标注员根据传感器事件标注，并非现场观察；没有检验系统自主识别活动的能力。"
             "单人住户可能有访客。M0 是跨户常模，不代表真实部署时已有这些记录。"
             "约 80% 覆盖的顺序统计量解释以可交换性为前提，不保证纵向依赖数据的实际覆盖。",
             "", "来源：Cook, Crandall, Thomas & Krishnan (2013), IEEE Computer 46(7):62–69；"
             "CASAS/WSU, Zenodo 15708568、17180309，CC BY 4.0。本研究去重、筛选、归并标签并构建区间。"]
    (out/"REPORT.md").write_text("\n".join(report)+"\n")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--download",action="store_true",help="download absent archives after the tag/config checks")
    args=p.parse_args()
    logpath=ROOT/"inventory/formal_attempts.jsonl"
    def log(status,**info):
        with logpath.open("a") as f:
            f.write(json.dumps(dict(time=datetime.now(timezone.utc).isoformat(),status=status,**info))+"\n")
    try:
        cfg,commit=release()
        if args.download:
            fetch()
        else:
            for spec in cfg["sources"]:
                verify(CACHE/spec["filename"],spec)
        # Exclusive directory: never replace successful results or erase a failed attempt.
        out=ROOT/"formal"
        out.mkdir()
        log("formal_started",commit=commit,config_sha256=digest(CONFIG))
        compute(cfg,commit,out)
        log("formal_completed",commit=commit)
    except (Exception,SystemExit) as e:
        log("stopped",reason=str(e))
        raise SystemExit(f"STOP: {e}") from None


if __name__ == "__main__":
    main()
