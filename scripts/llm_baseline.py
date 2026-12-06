"""Unspoken - LLM baseline scaffolding (protocol-v1 section 6). DESIGN ONLY: makes no API call.

Status: incomplete. No budget has been authorised.

Rules enforced here:
  * the key is read from UNSPOKEN_ANTHROPIC_KEY in the git-ignored .env and is never printed or logged;
  * no call is possible unless UNSPOKEN_LLM_BUDGET_USD is set to an authorised amount (> 0);
  * holdout records are never sent during development (instances come from unspoken_data.load_instances('dev')).
"""
from __future__ import annotations

import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ENV_PATH = os.path.join(ROOT, ".env")
KEY_VAR = "UNSPOKEN_ANTHROPIC_KEY"
BUDGET_VAR = "UNSPOKEN_LLM_BUDGET_USD"
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-opus-5-5": (4.00, 20.00)}  # USD/MTok, public docs 2026-11-03


class BudgetNotAuthorised(RuntimeError):
    pass


def authorised_budget() -> float:
    try:
        b = float(os.environ.get(BUDGET_VAR, "0"))
    except ValueError:
        b = 0.0
    if b <= 0:
        raise BudgetNotAuthorised("no LLM budget authorised; the LLM baseline stays incomplete")
    return b


def _read_key() -> str:
    """Return the key from .env without printing it. Called only after a budget check."""
    authorised_budget()
    with open(ENV_PATH) as fh:
        for line in fh:
            name, sep, value = line.strip().partition("=")
            if sep and name.strip() == KEY_VAR:
                return value.strip().strip('"').strip("'")
    raise KeyError(f"{KEY_VAR} not found in .env")


def estimate_cost(model: str, input_tokens: float, output_tokens: float, batch: bool = False) -> float:
    pi, po = PRICES[model]
    c = input_tokens * pi / 1e6 + output_tokens * po / 1e6
    return c / 2 if batch else c


if __name__ == "__main__":
    try:
        authorised_budget()
    except BudgetNotAuthorised as e:
        print(e)
