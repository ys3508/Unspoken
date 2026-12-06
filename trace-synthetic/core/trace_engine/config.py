"""TRACE v1.1 constants, fixed by docs/protocol-amendment-6-trace.md before any LLM call."""
from __future__ import annotations

import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "data", "trace")
MANIFESTS = os.path.join(OUT, "manifests")
VERSION = "trace-v1.1"
SEED = 20261203            # TRACE samples, bootstrap
PHASE2_SEED = 20261202     # the frozen ranking pipeline

# 6.2 references
QUANTILES = (10, 50, 90)
MIN_N_PRIOR = 30
MIN_N_DURATION = 20
MIN_N_SILENCE = 20
MIN_N_REPEAT = 20
SILENCE_COMMON_SHARE = 0.20
RANK_SAME_EPS = 0.005
SECONDS_TOL = 0.05

# 6.5 budget
MAX_STATEMENTS = 5
MAX_CANNOT_CONFIRM = 3

# 6.8 samples
GROUP_SHARES = (("evaluation", 0.55), ("pilot", 0.15), ("suite_dev", 0.15), ("suite_test", 0.15))
N_PILOT = 20
EVAL_PER_TASK = 25
EVAL_MAX_POS_PER_TASK = 12
AUDIT_PER_TASK = 3
SUITE_PER_TASK = 3

# 6.7 model and settings (same for E1-E3; Message Batches API)
MODEL = "claude-opus-5-5"
MAX_TOKENS = 1200
EFFORT = "low"
PRICE_IN_BATCH, PRICE_OUT_BATCH = 2.0, 10.0   # USD per MTok, Opus 5.5 batch (50% of 4/20)
BUDGET_TOTAL_USD = 20.0
SPENT_USD = 7.55
BUDGET_REMAINING_USD = round(BUDGET_TOTAL_USD - SPENT_USD, 2)   # 12.45

# 6.11 statistics
N_BOOT = 2000

FOOTER = ("Ranking uses task and duration only. Sensor context did not affect the ranking. "
          "An activity not ranked high is not confirmed to be fine. "
          "These are sensor records, not observations of the person.")
