import csv
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from analysis import crosses_dst, demo, episodes, home_metrics, metrics, personal, population, predictions, interval
from run import compute, release


class TestSyntheticMethods(unittest.TestCase):
    def test_relax_overlap_and_dst_disjoint_counts(self):
        here=Path(__file__).resolve().parent
        (here/"cache").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=here/"cache") as tmp:
            td=Path(tmp)
            with ZipFile(td/"q.zip","w") as z:
                rows=[(0,"Relax","begin"),(1,"Read","begin"),(2,"Read","end"),(3,"Relax","end"),
                      (4,"Sleep","begin"),(5,"Sleep","end")]
                text="".join(f'2012-11-03,12:00:{i:02d},M,ON,{l}="{k}"\n' for i,l,k in rows)
                text+='2012-11-04,02:10:00,M,ON,Sleep="begin"\n2012-11-04,02:11:00,M,OFF,Sleep="end"\n'
                z.writestr("labeled/hh101.csv",text)
            with patch("analysis.CACHE",td):
                _,_,q=episodes("hh101",{"filename":"q.zip"},{"Relax":"RELAX","Read":"RELAX","Sleep":"SLEEP"},
                               json.loads((here/"config.yaml").read_bytes()))
            self.assertEqual((q["valid_episodes"],q["excluded_dst"],q["relax_overlap_excluded"],q["excluded_same_class_overlap"]),(1,1,2,2))

    def test_demo_not_selected_by_flags(self):
        d=datetime(2012,1,1)
        r=lambda i:dict(start=d+timedelta(days=i),end=d+timedelta(days=i,seconds=1),
                        limits=[(0,0),(0,0)],m0=dict(high=0,low=0),m1=dict(high=0,low=0))
        classes={"SLEEP":[r(0),r(2),r(3)],"WORK":[r(2),r(3)],"RELAX":[r(2),r(3)]}
        obj=demo({h:classes for h in ("hh101","hh102")},{h:{"common_n":7} for h in ("hh102","hh101")})
        self.assertEqual((obj["home"],obj["focus"],obj["date"],len(obj["episodes"])),("hh101","SLEEP","2012-01-03",3))

    def test_order_stats_and_group_weights(self):
        self.assertEqual(personal(list(range(20))), (1,18))
        self.assertEqual(personal(list(range(60))), (5,54))
        self.assertEqual(population([[0]*200,[1]*20,[1]*20,[1]*20,[1]*20],5),(0,1))
        self.assertIsNone(population([[0]*400]*4,5))
        # Inclusive endpoints and unit of IS is log-seconds.
        self.assertEqual(metrics(2,(2,5),10)["IS"],3)
        self.assertEqual(metrics(1,(2,5),10)["IS"],13)

    def test_strict_past_and_warmup_eligibility(self):
        t=datetime(2021,1,1)
        def rows(offset):
            return [(t+timedelta(days=i),t+timedelta(days=i,hours=1),float(i+offset)) for i in range(42)]
        rs=rows(0)
        rs[19]=(rs[19][0],rs[20][0],rs[19][2])
        homes={"hh101":{"SLEEP":rs},**{f"hh{i}":{"SLEEP":rows(100)} for i in range(102,107)}}
        cfg=dict(m0_min_episodes_per_donor=20,m0_min_other_homes=5,warmup_episodes=20,m1_min_history=20,
                 m1_max_history=60,out_of_range_penalty=10,common_min_per_home_class=20)
        a,attr=predictions(homes,cfg)
        self.assertEqual(attr["hh101"]["SLEEP"]["m1_abstain"],21)
        self.assertEqual(a["hh101"]["SLEEP"][0]["start"],rs[21][0])
        self.assertGreater(a["hh101"]["SLEEP"][0]["limits"][0][0],90)
        self.assertLess(a["hh101"]["SLEEP"][0]["limits"][1][1],21)

    def test_week_denominator_and_class_weights(self):
        a=datetime(2022,1,1)
        def row(i,x,y):
            return dict(start=a+timedelta(days=i),m0=metrics(x,(0.,1.),10),m1=metrics(x,(0.,y),10),all_IS=1.)
        rs={"A":[row(0,1.5,2.)],"B":[row(1,.5,1.),row(1,.5,1.),row(1,.5,1.)]}
        days={date(2022,1,i) for i in (1,2,3,4,8,9,10,11,15,16,17)}
        s,_=home_metrics(rs,days,dict(min_valid_days_per_week=4,target_coverage=.8))
        self.assertEqual(s["valid_weeks"],2)
        self.assertEqual(s["m0_high_per_week"],.5)
        self.assertEqual(s["m1_flags_per_week"],0.)
        self.assertIsNone(s["m1_weekly_cv"])
        self.assertEqual(s["D"],-2.)
        self.assertEqual(s["S1_delta"],-1.)

    def test_dst_bootstrap_and_guard(self):
        rule=json.loads((Path(__file__).parent/"config.yaml").read_text())["dst"]
        for month,day in ((3,11),(11,4)):
            d=datetime(2012,month,day)
            for a,b,expected in ((0,1,True),(3,4,True),(1,2,True),(0,4,True),(4,5,False),(2,2,False)):
                self.assertEqual(crosses_dst(d+timedelta(hours=a),d+timedelta(hours=b),rule),expected)
            self.assertFalse(crosses_dst(d+timedelta(days=7),d+timedelta(days=7,hours=4),rule))
        cfg=dict(minimum_homes_for_inference=10,bootstrap_seed=20261203,bootstrap_replicates=10000,ci_percentiles=[2.5,97.5])
        self.assertEqual(interval([-1.]*10,cfg,True)["ci95"],[-1.,-1.])
        self.assertIsNone(interval([-1.]*9,cfg,True)["ci95"])
        import subprocess
        with patch("run.git",side_effect=subprocess.CalledProcessError(1,"git")),self.assertRaisesRegex(ValueError,"no approved"):
            release()

    def test_synthetic_archives_to_report(self):
        # No real archives or outputs. Model knowable from data: identical, constant-length home episodes.
        here=Path(__file__).resolve().parent
        (here/"cache").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=here/"cache") as tmp:
            td=Path(tmp)
            cfg=json.loads((here/"config.yaml").read_text())
            homes=[f"hh{i}" for i in range(101,107)]
            cfg.update(households=homes,sources=[dict(record=15708568,filename="fixture.zip")])
            (td/"mapping.csv").write_text("raw_label,canonical_or_EXCLUDE\n,EXCLUDE\nSleep,SLEEP\n")
            config=td/"config.yaml"
            config.write_text(json.dumps(cfg))
            with ZipFile(td/"fixture.zip","w") as z:
                for h in homes:
                    text=""
                    for i in range(45):
                        d=date(2021,1,1)+timedelta(days=i)
                        text+=f'{d},01:00:00,M1,ON,Sleep="begin"\n{d},01:01:00,M1,OFF,Sleep="end"\n'
                    z.writestr(f"labeled/{h}.csv",text)
            out=td/"formal"
            out.mkdir()
            with patch("analysis.CACHE",td),patch("run.ROOT",td),patch("run.CONFIG",config):
                compute(cfg,"synthetic-test",out)
            r=json.loads((out/"results.json").read_text())
            self.assertEqual((r["households"],r["decision"],r["primary_delta"]["mean"]),(6,"descriptive_only",0))
            self.assertEqual(r["class_results"]["hh101"]["SLEEP"]["common_n"],25)
            self.assertEqual(r["abstentions"]["m1"]["n"],120)
            self.assertIsNone(r["demo"]["date"])
            with (out/"per_home.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),6)
            self.assertEqual({p.name for p in out.iterdir()},
                             {"results.json","exclusions.csv","per_home.csv","forest.svg","REPORT.md","demo.json"})
