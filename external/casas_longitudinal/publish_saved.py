"""Format saved formal outputs only. No scoring, archive access, network, or date selection."""
import csv
import hashlib
import json
from collections import defaultdict
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "formal"
LABEL = {"inside":"范围内","high":"高于范围","low":"低于范围"}


def demo_html(d):
    title="一户的一天：同一活动，两种时长参考"
    top=f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<style>
:root{{--ink:#203d37;--muted:#48665f;--line:#bbcec4;--paper:#faf9f3}}
*{{box-sizing:border-box}}body{{margin:0;color:var(--ink);background:linear-gradient(120deg,#e9f0e6,var(--paper) 55%);font:1rem/1.6 "Noto Serif CJK SC",Songti SC,serif}}
main{{max-width:72rem;margin:auto;padding:clamp(1rem,4vw,3rem)}}h1{{line-height:1.2}}
aside{{border-left:4px solid #b27535;padding:.55rem 1rem;background:#fff8e9}}
table{{border-collapse:collapse;width:100%;background:var(--paper);font-variant-numeric:tabular-nums}}caption{{text-align:left;margin:1.2rem 0 .5rem}}
td,th{{border-bottom:1px solid var(--line);text-align:left;padding:.45rem .7rem;white-space:nowrap}}th{{background:#e2ece3}}.scroll{{overflow:auto}}footer{{margin-top:1.2rem;color:var(--muted)}}</style>
<main><p>UNSPOKEN · 纵向研究 / 预设演示</p><h1>{title}</h1>
<aside>这是时长落在参考范围之外，不代表出错或需要帮助。</aside>"""
    if not d.get("date"):
        return top+"<p>无符合条件的日期；没有替换案例。</p></main></html>"
    rows=[]
    for e in d["episodes"]:
        cols=[e["start"].split("T")[1],e["category"],f'{e["actual_seconds"]:.3f}']
        for arm in ("m0","m1"):
            l,u=e[arm]["seconds"]
            cols.extend((f"{l:.3f} – {u:.3f}",LABEL[e[arm]["flag"]]))
        rows.append("<tr>"+ "".join(f"<td>{escape(x)}</td>" for x in cols)+"</tr>")
    return top+f"""<p>{escape(d['home'].upper())} · {escape(d['date'])} · 预设关注类别 {escape(d['focus'])}。
列出当日全部 {len(rows)} 次共同可评估活动，不按是否标记筛选。M0 来自其他住户；M1 仅用本户此前已结束的活动。</p>
<div class="scroll" tabindex="0" aria-label="可横向滚动的活动表"><table><caption>时长和区间单位为秒，显示值四舍五入，标记由原精度判断。</caption>
<thead><tr><th>本地开始时间</th><th>类别</th><th>实际时长</th><th>M0 区间</th><th>M0 标记</th><th>M1 区间</th><th>M1 标记</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div><footer>CASAS / Washington State University，Zenodo 15708568、17180309（CC BY 4.0）；
Cook 等，IEEE Computer 46(7):62–69, 2013。本页呈现研究者由已有标注计算的时长区间，不演示自动活动识别。</footer></main></html>"""


def main():
    result=json.loads((OUT/"results.json").read_bytes())
    d=json.loads((OUT/"demo.json").read_bytes())
    if d!=result["demo"]:
        raise ValueError("demo does not match locked output")
    (OUT/"demo.html").write_text(demo_html(d))
    grouped=defaultdict(list)
    with (OUT/"exclusions.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            grouped[row["reason"]].append(row)
    with (OUT/"exclusions_total.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["reason","count","denominator","fraction"])
        for reason,rows in sorted(grouped.items()):
            n=sum(int(r["count"]) for r in rows)
            if n!=result["qc_counts"][reason]:
                raise ValueError("exclusion counts do not reconcile")
            den=sum(int(r["denominator"]) for r in rows) if all(r["denominator"]!="" for r in rows) else None
            w.writerow([reason,n,den,n/den if den else None])
    with (OUT/"home_class_contrasts.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["home","category","common_n","m0_IS","m1_IS","D_home_class"])
        for h,classes in result["class_results"].items():
            for c,v in classes.items():
                a,b=v["m0"]["IS"],v["m1"]["IS"]
                w.writerow([h,c,v["common_n"],a,b,b-a])
    files=sorted(p for p in OUT.iterdir() if p.is_file() and p.name!="SHA256SUMS")
    (OUT/"SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files))


if __name__=="__main__":
    main()
