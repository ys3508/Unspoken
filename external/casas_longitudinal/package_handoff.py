"""Package existing closed-study results. No scoring, data loaders or network."""
import hashlib
import json
import os
import subprocess
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
FORMAL = ROOT / "formal"
TAG = "longitudinal-protocol-v1"
DEST = ROOT / "review_only" / "longitudinal-website-public-v3.zip"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fmt(x, places):
    return round(x, places)


def aggregates(r):
    arms = r["secondary_arm_means"]
    metrics = []

    def metric(key, role, definition, unit, scale=1, places=2):
        diff = r["paired_secondary"]["diff_"+key]
        metrics.append(dict(id=key, role=role, definition=definition, unit=unit, paired_households=diff["n"],
                            m0=fmt(arms["m0_"+key]["mean"]*scale,places),
                            m1=fmt(arms["m1_"+key]["mean"]*scale,places),
                            paired_difference=fmt(diff["mean"]*scale,places),
                            paired_ci95=[fmt(v*scale,places) for v in diff["ci95"]]))

    metric("IS","primary","在自然对数秒上：区间宽度 + 10 × 低于下限的距离 + 10 × 高于上限的距离；区间内两项距离均为零。越低越好。","区间评分",places=3)
    metric("coverage","supporting","共同活动时长落入闭区间的比例；目标为 80%。两臂为百分比，差值及区间为百分点。","%",100)
    metric("coverage_minus_target","supporting","覆盖率减 80%，保留正负号；不是户级绝对校准偏差。","百分点",100)
    metric("abs_coverage_gap","supporting_descriptive","每户先对纳入类别覆盖率等权取平均，再取与 80% 之差的绝对值，最后等权平均各户。不等于总体平均覆盖率与 80% 之差的绝对值。","百分点",100)
    metric("width_log","secondary","上限减下限（对数秒），按户内类别、再按户等权。","对数秒",places=3)
    metric("width_factor","secondary","逐活动计算 exp(对数宽度)，即上限/下限，再汇总。不是先平均再取指数。","倍")
    metric("flags_per_week","secondary_burden","每户有效周的全部区间外活动数/有效周数，再跨户等权；不测量人工工作时间。","次/有效周")
    metric("high_per_week","secondary_burden","每户每有效周高于上限次数，再跨户等权。","次/有效周")
    metric("low_per_week","secondary_burden","每户每有效周低于下限次数，再跨户等权。","次/有效周")
    metric("weekly_cv","secondary_burden","每户各有效周标记数的样本标准差/平均数，再跨户等权。","变异系数",places=3)
    metric("abstain_rate","availability_descriptive","每户以其全部有效活动为分母算弃权率，再将 28 个比例等权平均。与全部活动合并的 6.83% 不同；差值和区间为百分点。","%",100)
    return dict(
        status="closed_study_aggregate_only", arm_order=["M0：群体常模","M1：个人历史"],
        reference_design={
            "M0":"排除目标户。每类至少 5 个其他供体户，各有至少 20 次有效活动；取合格供体全部同类有效活动，各户总权重相同。每个目标户×类别的 10% 和 90% 加权分位数只算一次。是回顾性常模，不保证真实上线时该常模已经可用。",
            "M1":"每户每类前 20 次用于历史，不计分。只用结束时间严格早于当前活动开始的最近 60 次有效同类活动；20–59 次用全部可用历史，不足 20 次弃权，不把弃权算作未标记。"},
        denominators={
            "eligible_households":28,"valid_episodes":92316,"common_before_class_minimum":86013,
            "eligible_home_classes_before_common_minimum":327,"retained_home_classes":278,
            "analyzed_households":28,"common_scored_episodes":85801,
            "class_retention":"每个户×类至少有 20 次共同可评估活动；49 组中的 212 次未进入配对评分。每户至少 1 个合格类别。",
            "burden_episodes":84244,"eligible_household_weeks":329,
            "week":"从该户纳入类别的首个可评估活动日起分成 7 天块；至少 4 个传感器可用且有有效标注的日子才计该周。零标记周保留。周率先在户内计算，不用总标记数直接除以 329 来代替户等权均值。"},
        statistics="只有区间评分差值是预设主要估计量。共同记录配对，户内类别等权、住户等权。差值为 M1−M0；CI 为按住户重抽 10,000 次的配对百分位 95% 区间。其余指标与区间是辅助或描述性的。",
        metrics=metrics,
        pooled_activity_abstention={k:dict(abstentions=v["n"],valid_episodes=v["denominator"],percent=round(100*v["rate"],2))
                                    for k,v in r["abstentions"].items()},
        primary_interpretation={
            "favorable_household_point_estimates":r["M1_better_homes"],"households":r["households"],
            "individual_significance_established":False,"median_household_difference":round(r["home_D_median"],3),
            "relative_score_difference_percent":12.7,"relative_ci95":None,
            "relative_note":"相对 M0 的平均评分低 12.7%，仅作描述；不是预设主要估计量，未报告相对差异的 CI，不能写成准确率提高 12.7%。"},
        sensitivities={k:dict(definition={"S1":"户内按共同活动次数加权","S2":"M1 使用全部严格早于预测点的历史"}[k],
                              n_households=v["n"],delta=round(v["mean"],3),ci95=[round(x,3) for x in v["ci95"]])
                       for k,v in r["sensitivity"].items()},
        quality_and_negative_findings={
            "paired_marker_intervals":119438,"excluded_by_label":27095,"excluded_dst_conservative_window":16,
            "excluded_invalid_duration":1,"excluded_same_class_overlap":2,"relax_overlap_subset":0,
            "excluded_sensor_unavailable_endpoint":8,"valid_episodes":92316,
            "exceptions":"278 个户×类别组合中有 61 个 M1 评分更高（更差）。户均方向一致并不代表每户每类都更好。",
            "burden":"每周标记差值的描述性区间跨零。未证实每周标记更少，未测量实际照护工作量。"},
        approved_copy="对这 28 位独居老人，在两种参考均可用的已标注活动上，个人历史范围比其他住户的固定常模更准确地描述后续活动时长。落在参考范围之外，不代表出错或需要帮助。",
        limitations=["这是基于外部标注的回顾性比较；没有验证系统能否自己识别、分割活动或在家中前瞻部署。",
                     "边界来自标注员对传感器记录的判断，不是现场观察；独居不代表无访客。",
                     "共同样本不包括个人历史不足的活动；CI 针对本队列及固定供体常模，不保证新队列或新建常模的表现。",
                     "不得宣称识别临床异常、活动错误、求助、病情或跌倒风险；不能宣称降低照护负担或有临床获益。"])


def quarter(stamp):
    t=datetime.fromisoformat(stamp)
    start=t.replace(hour=0, minute=0, second=0, microsecond=0)
    n=(t-start+timedelta(minutes=7,seconds=30))//timedelta(minutes=15)
    return (start+n*timedelta(minutes=15)).strftime("%H:%M")


def duration(x):
    minutes=(Decimal(str(x))/60).quantize(Decimal("0.1"),rounding=ROUND_HALF_UP)
    return f"{minutes:.1f} min"


def check_display(order, arm, observed, bounds, flag):
    y,l,u=(Decimal(s.removesuffix(" min")) for s in (observed,*bounds))
    require(l<=u and flag in {"inside","low","high"}, f"invalid bounds or flag: {order}, {arm}")
    actual="low" if y<l else "high" if y>u else "inside"
    if y in (l,u) and (actual==flag or (flag=="low" and y==l) or (flag=="high" and y==u)):
        return "边界不明确：数值已取整，显示时长与区间端点相同；标记保留未取整时的原始判断。"
    require(actual==flag,f"episode {order}, {arm}: rounded display contradicts frozen flag")


def sanitize(d):
    require(d["focus"]=="SLEEP" and len(d["episodes"])==22, "wrong demonstration")
    episodes=[]
    for i,e in enumerate(d["episodes"],1):
        observed=duration(e["actual_seconds"])
        row=dict(order=i,local_start_approx=quarter(e["start"]),category=e["category"],observed_approx=observed)
        for arm in ("m0","m1"):
            bounds=[duration(v) for v in e[arm]["seconds"]]
            flag=e[arm]["flag"]
            note=check_display(i,arm,observed,bounds,flag)
            row[arm]=dict(reference_approx=bounds,position=flag)
            if note:
                row[arm]["boundary_note"]=note
        episodes.append(row)
    return dict(focus_category=d["focus"],notice=d["notice"],
                display_note="数值已取整：实际时长和区间端点均以分钟显示，保留一位小数；开始时刻取最近的 15 分钟。标记沿用冻结判断，区间包含两端。",episodes=episodes)


ATTRIBUTION = """Source: Diane Cook and the CASAS team, Washington State University.
CASAS Smart Home dataset - free living, motion, door, activity labels (v1):
https://doi.org/10.5281/zenodo.15708568
CASAS Smart Home companion dataset - free living, motion, door, temperature, activity labels (v1; full title at DOI):
https://doi.org/10.5281/zenodo.17180309
Original records credit the data collectors. Please also cite: Cook, D. J., Crandall, A. S.,
Thomas, B. L., & Krishnan, N. C. (2013). CASAS: A Smart Home in a Box.
IEEE Computer, 46(7), 62–69. https://doi.org/10.1109/MC.2012.328
Data license: Creative Commons Attribution 4.0 International (CC BY 4.0):
https://creativecommons.org/licenses/by/4.0/
Changes by Unspoken: subset selection, event de-duplication, activity-label harmonization,
quality exclusions and duration reference intervals; this derivative rounds aggregate metrics,
removes source home/date from the example, rounds start times to 15 minutes and durations and range endpoints to 0.1 minute,
and preserves the order and original within/below/above designations. No endorsement implied.
Display this attribution with any licensed material (a visible, accessible credits link is suitable).
Licensing and attribution do not establish anonymity, ethics clearance or permission for third-party API processing.
"""


def main():
    checks=[line.split("  ",1) for line in (FORMAL/"SHA256SUMS").read_text().splitlines()]
    require(all(digest(FORMAL/n)==h for h,n in checks),"original output checksum mismatch")
    r=json.loads((FORMAL/"results.json").read_bytes())
    d=json.loads((FORMAL/"demo.json").read_bytes())
    require(r["demo"]==d,"demo differs from original")
    protocol=subprocess.check_output(["git","-C",str(ROOT),"show",TAG+":external/casas_longitudinal/PROTOCOL.md"]).decode()
    quote=next(l.split(" M0: ",1)[1] for l in protocol.splitlines() if " M0: fixed once per target home/class" in l)
    guide=f"""# 纵向研究网站交接

网站使用 public/ 中的汇总、脱敏演示与署名文件，读取 README.md 的显示约定。
研究已结题，无新分析、无重跑。原始研究产物、负面结果、排除、两项敏感性和复现文件原位保存。

## M0 议题：已关闭，无协议偏差

冻结标签 `{TAG}`，提交 `{r['commit']}`，PROTOCOL.md 第 33 行原文：

> M0: {quote}

“All episodes” 指其他合格供体的全部同类有效记录，而非所有未筛选原始行。实现中先排除目标户，
对各合格供体的全部同类有效时长赋等户权重，在目标活动循环之前算一次区间。
M1 的严格历史限制不适用于这张固定离线常模。这不意味着 prospective 部署时已备有这张表。

## 演示变换与隐私决定

public/demo.json 是同一预设日的全部 22 条，不是模拟记录。未挑选、删行、重排或更换关注类别。
使用字段白名单：无住户代号、绝对日期、精确时间、原始秒值、源文件名或对照键；
order 是本列表内部的 1–22，SLEEP 仍是预设关注类别。开始时刻取最近的本地 15 分钟；
恰在中点向后取整，时刻相同仍保持原顺序。实际时长和两个区间端点使用同一显示规则：
统一换算为分钟、保留一位小数，恰在中点向上舍入，页面注明“数值已取整”。
保留原始判定 inside / low / high，逐条检查显示值与冻结判断一致后才出包。

**技术评估：** 已移除直接标识，但活动序列、节律和区间仍可辅助匹配；网页还可能增加可发现性。
边界值如因舍入不可区分，必须显示 boundary_note，原始标记不变。不能以数据许可推断匿名性。

**所有者决定：** 所有者接受上述风险，仅批准此衍生版本的项目网站展示。这不是机构伦理批准，
也不授权第三方 API、TRACE 调用、原始演示或逐户产物的发布或处理。

## 读数约定

主结论只用配对的绝对区间评分差。绝对校准偏差、标记、宽度等为辅助或描述性；
不要为 12.7% 相对差异附上绝对差值的 CI。11.67% 是每户弃权率的等权平均，
6.83% 是全部活动合并的弃权率，不能互换。请随网站展示来源和变换说明。
"""
    payload={
        "README.md":(ROOT/"README.md").read_text(),
        "INTERNAL_HANDOFF.md":guide,
        "public/aggregate.json":json.dumps(aggregates(r),ensure_ascii=False,indent=2)+"\n",
        "public/ATTRIBUTION.txt":ATTRIBUTION,
        "public/demo.json":json.dumps(sanitize(d),ensure_ascii=False,indent=2)+"\n"}
    require(all(d["home"].lower() not in v.lower() and d["date"] not in v for v in payload.values()),"source identifier/date in derivative")
    DEST.parent.mkdir(mode=0o700,exist_ok=True)
    with os.fdopen(os.open(DEST,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"wb") as f, ZipFile(f,"w") as z:
        for path,text in payload.items():
            info=ZipInfo(path)
            info.external_attr=0o600<<16
            z.writestr(info,text.encode("utf-8"),compress_type=ZIP_DEFLATED)


if __name__=="__main__":
    main()
