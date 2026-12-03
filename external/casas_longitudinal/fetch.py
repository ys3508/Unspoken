"""Fetch exact public releases, or verify existing compressed archives. No extraction."""
import argparse
import hashlib
import json
import re
import subprocess
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
CONFIG = ROOT / "config.yaml"  # JSON syntax is a subset of YAML 1.2; no third-party loader.
SOURCES = [(15708568, "labeled_data.zip"), (17180309, "new_labeled_data.zip")]
HH = [f"hh{i:03}" for i in range(101, 131) if i not in (107, 121, 124)]
HOMES = HH + ["aruba"]


def verify(path, spec):
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "md5").hexdigest()
    if path.stat().st_size != spec["bytes"] or digest != spec["md5"]:
        raise SystemExit(f"STOP: size/MD5 mismatch: {path.name}. No parsing or replacement.")


def metadata(record, filename):
    url = f"https://zenodo.org/api/records/{record}"
    data = json.loads(subprocess.check_output(["curl", "-q", "-fsSL", "--max-time", "60",
                      "-H", "Accept: application/vnd.inveniordm.v1+json", url]))
    item = data["files"]["entries"][filename]
    if str(data["id"]) != str(record) or "cc-by-4.0" not in [r["id"] for r in data["metadata"]["rights"]]:
        raise SystemExit("STOP: release identity or license mismatch")
    checksum = item["checksum"]
    if not re.fullmatch(r"md5:[0-9a-f]{32}", checksum):
        raise SystemExit("STOP: MD5 unavailable")
    if record == 17180309 and checksum != "md5:86954063e1d2099d288f59227b19a749":
        raise SystemExit("STOP: Aruba release differs from protocol")
    descr = data["metadata"]["description"]
    if record == 15708568:
        table = []
        for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", descr, re.S | re.I):
            table.append([" ".join(unescape(re.sub("<[^>]+>", " ", c)).split()) for c in
                          re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S | re.I)])
        if not any(row[:3] == ["hh101-hh106 hh108-hh120 hh122-hh130", "1",
                               "hh: older adults living independently in retirement community"] for row in table):
            raise SystemExit("STOP: missing HH cohort evidence")
        if not any(row[:3] == ["aruba", "1", "community-dwelling older adult"] for row in table):
            raise SystemExit("STOP: missing Aruba cohort evidence")
    return {"record": record, "api": url, "doi": data["pids"]["doi"]["identifier"],
            "version": f"v{data['versions']['index']}", "filename": item["key"], "md5": checksum[4:],
            "bytes": item["size"], "url": item["links"]["content"], "license": "CC BY 4.0"}


def fetch(refresh=False):
    cfg = json.loads(CONFIG.read_text())
    if refresh or not cfg.get("sources"):
        specs = [metadata(*s) for s in SOURCES]
        if cfg.get("sources") and cfg["sources"] != specs:
            raise SystemExit("STOP: API metadata differs from pinned configuration")
        if not cfg.get("sources"):
            cfg["sources"] = specs
            CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False)+"\n")
    CACHE.mkdir(exist_ok=True)
    for spec in cfg["sources"]:
        path = CACHE / spec["filename"]
        if not path.exists():
            part = path.with_suffix(".zip.partial")
            if part.exists():
                raise SystemExit("STOP: interrupted download exists; inspect before retry")
            subprocess.run(["curl", "-q", "-fLsS", "--retry", "2", "--connect-timeout", "20",
                            "--max-time", "1200", "-o", str(part), spec["url"]], check=True)
            verify(part, spec)
            part.rename(path)
        verify(path, spec)
    return cfg


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check-api", action="store_true")
    args = p.parse_args()
    fetch(args.check_api)
    print("Both pinned archives verified.")
