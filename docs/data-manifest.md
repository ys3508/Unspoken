# Unspoken — Data Manifest (Phase 0)

Generated 2026-12-02 by `scripts/audit_datasets.py`; raw numbers are in `data/audit/audit_results.json`.
All records are by Diane Cook (CASAS, Washington State University) and licensed **CC-BY-4.0**.

## 1. Records and versions actually downloaded

| Requested record | Version actually used | DOI used | Concept DOI | Published | Notes |
|---|---|---|---|---|---|
| 15712834 — *Scripted activities, with and without activity errors* | 15712834 (only version) | 10.5281/zenodo.15712834 | 10.5281/zenodo.15712833 | 2025-06-21 | |
| 15716889 — *Scripted complex activities with injected cognitive-related errors* | 15716889 (only version) | 10.5281/zenodo.15716889 | 10.5281/zenodo.15716888 | 2025-06-22 | Title says "injected"; see data-audit §2.2 — errors are actually naturally occurring. |
| 15713579 — *Scripted complex activities, activity scores, and cognitive diagnosis* | **15717153 (latest)** | **10.5281/zenodo.15717153** | 10.5281/zenodo.15713578 | 2025-06-22 | 15713579 is superseded. The latest version has the same `cognitive_assessment.zip` (identical MD5 `7357205e…`) **plus** a new `Chinook.jpg` floor plan. |
| 15708568 — *Free living, motion, door, activity labels* (optional) | 15708568 (only version) | 10.5281/zenodo.15708568 | 10.5281/zenodo.15708567 | 2025-06-20 | Only `floorplans.zip` downloaded. `data.zip` (2.7 GB) and `labeled_data.zip` (236 MB) were inventoried by fetching only their zip central directories (HTTP Range). |
| 16343844 — *Free living (raw)* (optional) | 16343844 (only version) | 10.5281/zenodo.16343844 | 10.5281/zenodo.16343843 | 2025-07-23 | Only `translatefiles.zip` downloaded. `rawdata.zip` (1.5 GB) inventoried from its central directory only. |

Zenodo version lists are in `data/raw/zenodo_meta/*_versions.json`, and full record metadata is in `*_latest.json`.

## 2. Files, checksums

Every downloaded file's MD5 matched the checksum Zenodo publishes (✔). SHA-256 was computed locally.

| Record (DOI) | File | Bytes | MD5 (verified = Zenodo) | SHA-256 |
|---|---|---:|---|---|
| 15708568 (10.5281/zenodo.15708568) | `floorplans.zip` | 15,140,892 | `f108101628fa24fae6ff8687c6d98d68` ✔ | `eeb40273de518418153145890da71fd43af1433b5973473b6be382a7e154523b` |
| 15712834 (10.5281/zenodo.15712834) | `Chinook.png` | 231,570 | `5700f03dd7626947914af5fee26e0684` ✔ | `9046870af8a044651636a3493536bf5d55dae3325778c88e96f2d98a49a8cd6e` |
| 15712834 (10.5281/zenodo.15712834) | `Chinook_Cabinet.png` | 55,108 | `ee9b325a7f0cae40472decd8494df904` ✔ | `7c72561b138543a24023986f109ce58795ad1627eba63e327d0a5fe67d0c8a7c` |
| 15712834 (10.5281/zenodo.15712834) | `adl_error.zip` | 66,934 | `37b5b5b4667874acd8237332febcb8f0` ✔ | `83854578ded5357444d7e1798b3af05ada0b39ff34c0c72624533987cc64e172` |
| 15712834 (10.5281/zenodo.15712834) | `adl_noerror.zip` | 84,251 | `07c9c499d0cb328432124dfd6605b30f` ✔ | `aee4e9dc7ff216f1b6a98561de7c48ef6bcf417fa81f4434dbf779cfba864cbf` |
| 15716889 (10.5281/zenodo.15716889) | `cognitive_errors.zip` | 26,658,417 | `7460f9c19fcaf3b76438022f1038cc43` ✔ | `0ee23ed32c3dd72418afb330c8afaa2e8adddb40d0ba7e5b53d6371421e2bfc7` |
| 15717153 (10.5281/zenodo.15717153) | `Chinook.jpg` | 265,866 | `3570aa1be61c5b71f8b2a2d7a81dcd10` ✔ | `92a8fe03454177665ac4612921efe9c9863fb6811b6837f87112379214da94ec` |
| 15717153 (10.5281/zenodo.15717153) | `cognitive_assessment.zip` | 12,635,022 | `7357205e9218523a8be966a74f3721cc` ✔ | `f377562f3c6a59791ba4207a86bab986ad075d73c3cd1bacf26953eb88eba71e` |
| 16343844 (10.5281/zenodo.16343844) | `translatefiles.zip` | 28,554 | `f62c2d9d7584ea91581d8835130f5cb4` ✔ | `2c86923bc52b1cda87a395038a8e41c3713b02aedd3aa4a6c932fca91b080ba7` |

Files **not** downloaded. Their sizes and MD5s come from Zenodo metadata, and their contents were listed remotely:

| Record | File | Bytes | MD5 (Zenodo) |
|---|---|---:|---|
| 15708568 | `data.zip` | 2,723,059,864 | `973a4ec0b67269566227ce8a5a3a9e21` |
| 15708568 | `labeled_data.zip` | 236,037,656 | `ec37d679e85a6ae39e84994888afd514` |
| 16343844 | `rawdata.zip` | 1,483,627,911 | `4ec752e9a6390bda88d533672899c7c7` |

## 3. Directory structure and formats

```
data/raw/zenodo_<record>/            original downloads (git-ignored)
data/extracted/zenodo_<record>/      unzipped (git-ignored)
data/splits/split_v0.csv             provisional participant split (tracked)
data/splits/linkage_cognitive_errors_to_assessment.csv
data/audit/audit_results.json        all counts
data/audit/dev_examples.txt          representative raw records (dev participants only)
```

**15712834 — `adl_noerror.zip` (120 files), `adl_error.zip` (100 files)**
- `adl_noerror/pNN.tT.csv` and `adl_error/pNN.tT.csv`: one file per participant × task. Each file is CSV with the header `date,time,sensor,message` and one sensor event per row.
- `Chinook.png` is the floor plan with sensor positions, and `Chinook_Cabinet.png` is a close-up of the cabinet sensors.

**15716889 — `cognitive_errors.zip` (2,565 members, 117 MB uncompressed)**
- `RawData/P###.txt` (328 files): tab-separated `date time<TAB>sensor<TAB>message[<TAB>activity/step annotation][<TAB>error annotation]`.
- `Data_IndividualActivities/<activity>/{normal,abnormal}/P###.txt`: per-activity cuts for 8 activities, plus derived features:
  - `trainData.csv` / `train.arff`: one-class training features (normal participants)
  - `P###-TestData.csv` / `P###-Test.arff`: test features, where error events have class `?`
  - `arff_header.txt`
- `ErrorAnnotation.csv` (723 rows) and `ErrorTypes_AllActivities.csv` (212 rows × 111 columns).
- `Chinook.jpg`, `README.txt`.
- Junk files: 11 `.DS_Store` and 2 vim `.swp` files.
- The README mentions `OneClassErrors_AllActivities.arff` and `ErrorTypes_AllActivities.arff`, but **neither is in the archive**.

**15717153 — `cognitive_assessment.zip` (404 members, 42 MB uncompressed)**
- `data/###.txt` (400 files, IDs 001–400): space-separated `time sensor message [annotation]`. **The rows have no date field.** 50 of the 400 files are empty.
- `documents/`:
  - `activitylist.txt`: the 24-task protocol with numbered steps
  - `activityscores.txt`: 388 rows; columns are ID, scores for tasks 1–8, their sum, Day-Out-Task accuracy, and Day-Out-Task sequencing; `?` = missing
  - `diagnosis.txt`: 400 rows, ID → code 1–10
  - `sensorlayout.png`

**15708568 (free-living), inventory only**
- `data.zip`: 189 CSVs, one per home. Site prefixes: hh 30, ihs 47, tm 37, mn 18, kyoto 13, shib 12, atmo 8, rw 8, mva 4, plus one each of aruba, cairo, milan, tulum, navan, paris, laval, mv, mb, ras, lc, shiblsdf. 14.7 GB uncompressed.
- `labeled_data.zip`: 81 CSVs (hh 30, tm 26, mn 8, rw 7, ihs 5, mva 4, mv 2) plus `mv001.txt`. 1.26 GB uncompressed.
- `floorplans.zip`: **55 floor-plan images** covering:
  - hh101–hh130 (30)
  - atmo (9)
  - rw (8)
  - aruba, cairo, kyoto, laval, milan, navan, paris, tulum
- Per the Zenodo description, sensors are PIR motion and magnetic door sensors, named by location (e.g. `BedroomA`, `KitchenArea`). Not every home has a floor plan; ihs, tm, mn, shib and mva have none in the zip.

**16343844 (free-living raw), inventory only**
- `rawdata.zip`: 49 TXT files, one per home (hh 30, rw 7, mva 4, plus aruba, cairo, milan, navan, paris, tulum, laval, mv). 7.25 GB uncompressed.
- `translatefiles.zip`: 41 `.translate` files that map raw sensor IDs (M, D, LS, MA, T, BATP/BATV, ZB…) to a location region. **No floor-plan images** are included; the floor plans are in 15708568.

## 4. Citations

- Cook, D. (2025). *CASAS Smart Home dataset – scripted activities, with and without activity errors* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15712834
- Cook, D. (2025). *CASAS Smart Home dataset – scripted complex activities with injected cognitive-related errors* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15716889
- Cook, D. (2025). *CASAS Smart Home dataset – scripted complex activities, activity scores, and cognitive diagnosis* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15717153 (supersedes 10.5281/zenodo.15713579)
- Cook, D. (2025). *CASAS Smart Home dataset – free living, motion, door, activity labels*. Zenodo. https://doi.org/10.5281/zenodo.15708568
- Cook, D. (2025). *CASAS Smart Home dataset (raw) – free living, motion, door, activity labels*. Zenodo. https://doi.org/10.5281/zenodo.16343844
- Paper requested by the 15716889 README: B. Das, D. J. Cook, N. C. Krishnan, M. Schmitter-Edgecombe, "One-class classification-based real-time activity error detection in smart homes," *IEEE J. Sel. Topics Signal Process.*, 10(5):914–923, 2016. doi:10.1109/JSTSP.2016.2535972 (author manuscript: PMC5061461).

## 5. Reproduce

```bash
python3 -I scripts/make_split.py .
python3 -I scripts/audit_datasets.py . --remote-zip
```
