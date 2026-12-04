"""TRACE-Synthetic: isolated synthetic engineering evaluation.

Importing the package verifies that every reused TRACE file is byte-identical to its frozen hash and that
`trace_engine` resolves to this workspace's adapter package, never to the real-data TRACE checkout."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "core"


def verify_core() -> dict:
    pins = json.loads((ROOT / "locks/core.json").read_bytes())
    for rel, digest in pins.items():
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"reused TRACE file differs from its frozen hash: {rel}")
    return pins


def load_config() -> dict:
    return json.loads((ROOT / "config.json").read_bytes())


verify_core()
if any("Unspoken-trace" in p for p in sys.path):
    raise RuntimeError("the real-data TRACE checkout must not be importable from TRACE-Synthetic")
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))
import trace_engine  # noqa: E402

if Path(trace_engine.__file__).resolve().parent != CORE / "trace_engine":
    raise RuntimeError("trace_engine resolved outside the synthetic workspace")
