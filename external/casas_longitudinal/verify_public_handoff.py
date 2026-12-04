"""Audit the staged ZIP, not the builder's in-memory payload. No scoring or network."""
import hashlib
import json
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parent
FILES={"README.md","INTERNAL_HANDOFF.md","public/demo.json","public/aggregate.json","public/ATTRIBUTION.txt"}
BOUNDARY="边界不明确：数值已取整，显示时长与区间端点相同；标记保留未取整时的原始判断。"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def load_json(text):
    def unique(pairs):
        obj=dict(pairs)
        check(len(obj)==len(pairs),"duplicate JSON keys")
        return obj
    return json.loads(text,object_pairs_hook=unique,parse_float=Decimal)


def verify(path):
    formal=ROOT/"formal"
    for line in (formal/"SHA256SUMS").read_text().splitlines():
        h,name=line.split("  ",1)
        check(hashlib.sha256((formal/name).read_bytes()).hexdigest()==h,"saved artifact changed")
    original=load_json((formal/"demo.json").read_bytes())
    cfg=load_json((ROOT/"config.yaml").read_bytes())
    previous=ROOT/"longitudinal-website-public-v2.zip"
    check(hashlib.sha256(previous.read_bytes()).hexdigest()=="db5027d5947ea6a162e720ed30ffd032bebf2403bf686cbdfa30642923bee8eb","unexpected previous package")
    with ZipFile(previous) as old, ZipFile(path) as z:
        check(z.testzip() is None and len(z.infolist())==len(FILES) and set(z.namelist())==FILES,"unexpected ZIP contents")
        check(not z.comment and all(not i.extra and not i.comment and i.date_time==(1980,1,1,0,0,0) for i in z.infolist()),
              "unexpected ZIP metadata")
        check(z.read("public/aggregate.json")==old.read("public/aggregate.json"),"aggregate payload changed")
        check(z.read("README.md")==(ROOT/"README.md").read_bytes(),"disclosure mismatch")
        attrs=z.read("public/ATTRIBUTION.txt").decode()
        check(all(s in attrs for s in ("Diane Cook","Washington State University","10.5281/zenodo.15708568",
              "10.5281/zenodo.17180309","10.1109/MC.2012.328","Changes by Unspoken","https://creativecommons.org/licenses/by/4.0/")),
              "attribution missing")
        forbidden=re.compile(r"\b(?:\d{4}[-/]\d\d?[-/]\d\d?|\d{1,2}:\d\d:\d\d|hh\d{3})\b|/Users/|file://|<!--|data:;base64",re.I)
        for name in FILES:
            text=z.read(name).decode()
            check(not forbidden.search(text) and original["date"] not in text and
                  all(not re.search(r"\b"+re.escape(h)+r"\b",text,re.I) for h in cfg["households"]),
                  "source identifier, date, precise time or hidden content in "+name)
        d=load_json(z.read("public/demo.json"))
        olddemo=load_json(old.read("public/demo.json"))
    check(set(d)=={"episodes","focus_category","display_note","notice"} and
          d["focus_category"]==original["focus"]=="SLEEP" and d["notice"]==original["notice"] and
          d["display_note"]==olddemo["display_note"] and "数值已取整" in d["display_note"],"nonminimal or incorrect demo headers")
    check(len(d["episodes"])==len(original["episodes"])==len(olddemo["episodes"])==22,"episode count mismatch")
    notes=0
    def tenths(display,seconds):
        check(re.fullmatch(r"\d+\.\d min",display),"unexpected precision or hidden value")
        n=int(Decimal(display[:-4])*10)
        check(n==int((Decimal(seconds)+3)//6),"minutes differ from independent rounding")
        return n
    for idx,(e,o,prior) in enumerate(zip(d["episodes"],original["episodes"],olddemo["episodes"],strict=True),1):
        check(set(e)=={"order","local_start_approx","category","observed_approx","m0","m1"},"unexpected episode fields")
        t=datetime.fromisoformat(o["start"])
        hh,mm=divmod(((t.hour*3600+t.minute*60+t.second+450)//900*15)%1440,60)
        check(e["order"]==idx and e["category"]==o["category"] and e["local_start_approx"]==f"{hh:02}:{mm:02}","time/order/category mismatch")
        check(all(e[k]==prior[k] for k in ("order","category","local_start_approx","observed_approx")),"change in public granularity")
        y=tenths(e["observed_approx"],o["actual_seconds"])
        for arm in ("m0","m1"):
            a=e[arm]
            l,u=[tenths(s,x) for s,x in zip(a["reference_approx"],o[arm]["seconds"],strict=True)]
            flag=a["position"]
            check(flag==o[arm]["flag"] and flag==prior[arm]["position"] and a["reference_approx"]==prior[arm]["reference_approx"],
                  "classification or endpoint precision changed")
            check(l<=u and ((flag=="inside" and l<=y<=u) or (flag=="low" and y<=l) or (flag=="high" and y>=u)),
                  "display contradicts original")
            keys={"reference_approx","position"}
            if y in (l,u):
                keys.add("boundary_note")
                check(a.get("boundary_note")==BOUNDARY,"ambiguous boundary is not explicitly labeled")
                notes+=1
            check(set(a)==keys,"hidden or unnecessary arm fields")
    return notes


if __name__=="__main__":
    path=ROOT/"review_only/longitudinal-website-public-v3.zip"
    print(f"22 episodes, 44 classifications, 110 numeric displays verified; boundary ambiguities: {verify(path)}")
