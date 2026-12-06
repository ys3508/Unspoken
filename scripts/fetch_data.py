"""Unspoken - download the CASAS source data from Zenodo, verify checksums, and unpack it.

  python scripts/fetch_data.py               # download what is missing (~56 MB), verify MD5 + SHA-256, unpack
  python scripts/fetch_data.py --verify-only # no network: verify and unpack files already in data/raw/
  python scripts/fetch_data.py --meta        # also save Zenodo record metadata (needed only by the Phase 0 audit)

Layout written (all git-ignored):
  data/raw/zenodo_<record>/<file>              original downloads
  data/extracted/zenodo_<record>/<zip stem>/   unpacked archives
  data/raw/zenodo_meta/<record>[_latest|_versions].json   with --meta

Data: Diane Cook, CASAS, Washington State University; CC BY 4.0. Checksums as in docs/data-manifest.md
(MD5 published by Zenodo, SHA-256 computed when the project first downloaded the files).
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
EX = os.path.join(ROOT, "data", "extracted")
UA = {"User-Agent": "unspoken-fetch/1"}

# record, file, bytes, md5 (Zenodo), sha256, used by
FILES = [
    ("15716889", "cognitive_errors.zip", 26658417, "7460f9c19fcaf3b76438022f1038cc43",
     "0ee23ed32c3dd72418afb330c8afaa2e8adddb40d0ba7e5b53d6371421e2bfc7", "Study A (tasks 1-8), split"),
    ("15717153", "cognitive_assessment.zip", 12635022, "7357205e9218523a8be966a74f3721cc",
     "f377562f3c6a59791ba4207a86bab986ad075d73c3cd1bacf26953eb88eba71e", "Study B (tasks 9-16), diagnosis, split"),
    ("15717153", "Chinook.jpg", 265866, "3570aa1be61c5b71f8b2a2d7a81dcd10",
     "92a8fe03454177665ac4612921efe9c9863fb6811b6837f87112379214da94ec", "floor plan (website, sensor locations)"),
    ("15712834", "adl_error.zip", 66934, "37b5b5b4667874acd8237332febcb8f0",
     "83854578ded5357444d7e1798b3af05ada0b39ff34c0c72624533987cc64e172", "Phase 2d Part D"),
    ("15712834", "adl_noerror.zip", 84251, "07c9c499d0cb328432124dfd6605b30f",
     "aee4e9dc7ff216f1b6a98561de7c48ef6bcf417fa81f4434dbf779cfba864cbf", "Phase 2d Part D"),
    ("15712834", "Chinook.png", 231570, "5700f03dd7626947914af5fee26e0684",
     "9046870af8a044651636a3493536bf5d55dae3325778c88e96f2d98a49a8cd6e", "Phase 0 audit"),
    ("15712834", "Chinook_Cabinet.png", 55108, "ee9b325a7f0cae40472decd8494df904",
     "7c72561b138543a24023986f109ce58795ad1627eba63e327d0a5fe67d0c8a7c", "Phase 0 audit"),
    ("15708568", "floorplans.zip", 15140892, "f108101628fa24fae6ff8687c6d98d68",
     "eeb40273de518418153145890da71fd43af1433b5973473b6be382a7e154523b", "Phase 0 audit"),
    ("16343844", "translatefiles.zip", 28554, "f62c2d9d7584ea91581d8835130f5cb4",
     "2c86923bc52b1cda87a395038a8e41c3713b02aedd3aa4a6c932fca91b080ba7", "Phase 0 audit"),
]
META_RECORDS = ["15708568", "15712834", "15713579", "15716889", "16343844"]


def hashes(path):
    md5, sha = hashlib.md5(), hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            md5.update(chunk)
            sha.update(chunk)
    return md5.hexdigest(), sha.hexdigest()


def download(url, dest):
    tmp = dest + ".part"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(tmp, "wb") as fh:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            fh.write(b)
    os.replace(tmp, dest)


def unpack(zpath, dest):
    if os.path.isdir(dest) and os.listdir(dest):
        return "already unpacked"
    os.makedirs(dest, exist_ok=True)
    base = os.path.realpath(dest)
    with zipfile.ZipFile(zpath) as z:
        for m in z.namelist():                      # refuse paths that would leave the target folder
            if not os.path.realpath(os.path.join(dest, m)).startswith(base + os.sep):
                sys.exit(f"refused: unsafe path in {zpath}: {m}")
        z.extractall(dest)
    return "unpacked"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-only", action="store_true", help="no network")
    ap.add_argument("--meta", action="store_true", help="also save Zenodo record metadata (Phase 0 audit)")
    a = ap.parse_args()
    bad = 0
    for rid, fn, size, md5, sha, use in FILES:
        d = os.path.join(RAW, f"zenodo_{rid}")
        p = os.path.join(d, fn)
        os.makedirs(d, exist_ok=True)
        if not os.path.exists(p):
            if a.verify_only:
                print(f"MISSING  {rid}/{fn}")
                bad += 1
                continue
            print(f"download {rid}/{fn} ({size / 1e6:.1f} MB) ...", flush=True)
            download(f"https://zenodo.org/records/{rid}/files/{fn}?download=1", p)
        got_md5, got_sha = hashes(p)
        ok = os.path.getsize(p) == size and got_md5 == md5 and got_sha == sha
        msg = ""
        if ok and fn.endswith(".zip"):
            msg = unpack(p, os.path.join(EX, f"zenodo_{rid}", fn[:-4]))
        print(f"{'ok' if ok else 'CHECKSUM MISMATCH':8s} {rid}/{fn}  [{use}] {msg}")
        bad += not ok
    if a.meta and not a.verify_only:
        md = os.path.join(RAW, "zenodo_meta")
        os.makedirs(md, exist_ok=True)
        for rid in META_RECORDS:
            for suffix, url in (("", f"https://zenodo.org/api/records/{rid}"),
                                ("_latest", f"https://zenodo.org/api/records/{rid}/versions/latest"),
                                ("_versions", f"https://zenodo.org/api/records/{rid}/versions?allversions=true&size=20&sort=version")):
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                    json.dump(json.load(r), open(os.path.join(md, f"{rid}{suffix}.json"), "w"), indent=1)
        print(f"metadata saved for {len(META_RECORDS)} records in data/raw/zenodo_meta/")
    print("all files verified" if not bad else f"{bad} file(s) missing or failed verification")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
