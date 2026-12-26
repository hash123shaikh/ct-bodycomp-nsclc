#!/usr/bin/env python3
"""Copy the raw NSCLC-Radiomics download into a clean analysis layout and verify it.

Usage: python3 -I reorganize_nsclc_radiomics.py SRC DST
"""
import csv, filecmp, json, os, shutil, sys

SRC, DST = map(os.path.abspath, sys.argv[1:3])
CLIN = "NSCLC-Radiomics-Lung1.clinical-version3-Oct-2019.csv"

series = json.load(open(os.path.join(SRC, "series_metadata.json")))
for d in ("clinical", "metadata", "patients"):
    os.makedirs(os.path.join(DST, d), exist_ok=True)
shutil.copy2(os.path.join(SRC, CLIN), os.path.join(DST, "clinical", CLIN))
shutil.copy2(os.path.join(SRC, "series_metadata.json"), os.path.join(DST, "metadata"))

rows, pairs, license_done = {}, [], False
for s in series:
    pid, mod = s["PatientID"], s["Modality"]
    src_dir = os.path.join(SRC, pid, f'{mod}_{s["SeriesInstanceUID"]}')
    dst_dir = os.path.join(DST, "patients", pid, mod)
    os.makedirs(dst_dir, exist_ok=True)
    dcms = sorted(f for f in os.listdir(src_dir) if f.endswith(".dcm"))
    if not license_done and os.path.exists(os.path.join(src_dir, "LICENSE")):
        shutil.copy2(os.path.join(src_dir, "LICENSE"), os.path.join(DST, "metadata", "LICENSE"))
        license_done = True
    for f in dcms:
        name = f if mod == "CT" or len(dcms) > 1 else f"{mod.lower()}.dcm"
        a, b = os.path.join(src_dir, f), os.path.join(dst_dir, name)
        shutil.copy2(a, b)
        pairs.append((a, b))
    r = rows.setdefault(pid, {"patient_id": pid})
    r[f"{mod.lower()}_series_uid"] = s["SeriesInstanceUID"]
    r[f"{mod.lower()}_n_files"] = len(dcms)
    r[f"{mod.lower()}_path"] = os.path.relpath(dst_dir, DST)
    if mod == "CT":
        r.update(study_uid=s["StudyInstanceUID"], study_date=s.get("StudyDate", ""),
                 ct_manufacturer=s.get("Manufacturer", ""), ct_model=s.get("ManufacturerModelName", ""))

cols = ["patient_id", "study_uid", "study_date", "ct_manufacturer", "ct_model",
        "ct_path", "ct_n_files", "ct_series_uid",
        "rtstruct_path", "rtstruct_n_files", "rtstruct_series_uid",
        "seg_path", "seg_n_files", "seg_series_uid"]
with open(os.path.join(DST, "metadata", "series_index.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, cols)
    w.writeheader()
    for pid in sorted(rows):
        w.writerow(rows[pid])

bad = [a for a, b in pairs if not filecmp.cmp(a, b, shallow=False)]
print(f"patients: {len(rows)}  files copied: {len(pairs)}  mismatched: {len(bad)}")
sys.exit(1 if bad else 0)
