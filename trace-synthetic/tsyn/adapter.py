"""Run the frozen TRACE ledger, E0, verifier and renderer on one invented scenario."""
from __future__ import annotations

import tsyn  # noqa: F401  (pins and isolates the reused core)
from trace_engine import config as C, data as D, e0, ledger as LG, renderer, schema, verifier

FROZEN = {"config": C, "e0": e0, "ledger": LG, "renderer": renderer, "schema": schema, "verifier": verifier}


def ledger_for(scn: dict):
    act = D.activate(scn)
    return act, LG.build(act)


def render(items, lg, outcome, verified):
    return renderer.render(items, lg["task"], ledger=lg, outcome=outcome, verified=verified)
