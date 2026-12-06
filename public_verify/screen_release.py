"""Automated release screen. Scans every file under a root (text, JSON, CSV, NPZ string arrays, pickles by
opcode string scan, ZIP members). Prints JSON findings; exit 1 if any finding is not in --allow (a JSON file of
{"path": ["rule", ...]} with documented reasons). No network."""
import argparse
import io
import json
import pickletools
import re
import sys
import zipfile
from pathlib import Path

RULES = {
    "casas_participant_id": re.compile(rb"\bCA\d{3}\b"),
    "ce_participant_file": re.compile(rb"\bP\d{3}\b"),
    "activity_key": re.compile(rb"\bCA\d{3}-t\d+\b"),
    "household_id": re.compile(rb"\bhh\d{3}\b"),
    "absolute_user_path": re.compile(rb"/(?:Users|home)/[A-Za-z0-9._-]+/"),
    "email": re.compile(rb"[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "anthropic_key": re.compile(rb"sk-ant-[A-Za-z0-9_-]{10,}"),
    "generic_secret": re.compile(rb"(?i)(?:api[_-]?key|secret|token)\s*[=:]\s*['\"][A-Za-z0-9_\-]{16,}['\"]"),
    "provider_batch_id": re.compile(rb"msgbatch_[A-Za-z0-9]{8,}"),
    "provider_request_id": re.compile(rb"\breq_[A-Za-z0-9]{16,}"),
    "salt_file": re.compile(rb"\.id_salt"),
}
NAME_RULES = {"env_file": re.compile(r"(^|/)\.env(\.|$)"), "pickle": re.compile(r"\.pkl$"),
              "npz": re.compile(r"\.npz$"), "source_map": re.compile(r"\.map$"), "git_dir": re.compile(r"(^|/)\.git(/|$)")}


def blobs(path):
    data = path.read_bytes()
    yield "", data
    if path.suffix == ".zip":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for n in z.namelist():
                yield "!" + n, z.read(n)
    if path.suffix == ".pkl":
        out = io.StringIO()
        try:
            pickletools.dis(data, out=out)
            yield "!pickle-strings", out.getvalue().encode()
        except Exception as e:  # report, do not hide
            yield "!pickle-unreadable", str(e).encode()


def scan(root):
    findings = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        for rule, rx in NAME_RULES.items():
            if rx.search(rel):
                findings.append({"path": rel, "rule": rule, "count": 1})
        for sub, data in blobs(p):
            for rule, rx in RULES.items():
                hits = rx.findall(data)
                if hits:
                    findings.append({"path": rel + sub, "rule": rule, "count": len(hits),
                                     "examples": sorted({h.decode(errors="replace")[:4] + "…" for h in hits})[:3]})
    return findings


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--allow", type=Path)
    a = ap.parse_args()
    allow = json.loads(a.allow.read_text()) if a.allow else {}
    f = scan(a.root)
    unexplained = [x for x in f if x["rule"] not in allow.get(x["path"].split("!")[0], [])]
    print(json.dumps({"root": str(a.root.name), "findings": len(f), "unexplained": unexplained,
                      "allowed": [x for x in f if x not in unexplained]}, indent=1))
    sys.exit(1 if unexplained else 0)
