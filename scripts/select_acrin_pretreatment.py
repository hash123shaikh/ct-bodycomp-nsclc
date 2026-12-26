#!/usr/bin/env python3
"""Select ACRIN-NSCLC-FDG-PET pre-treatment volumetric CT series for download.

Rule (written 2026-12-23, before any ACRIN outcome analysis):
  d0 = the patient's earliest CT or PET StudyDate (dates are shifted but consistent within a patient)
  pre-treatment cluster = studies with StudyDate <= d0 + 60 days
     (post-treatment PET is protocol-timed 12-16 weeks after radiotherapy, so it falls outside)
  keep CT series with >= 40 images, excluding scouts/topograms/localizers/dose reports/bolus tracking.
All candidate series are downloaded; the single series used per patient is chosen later from DICOM headers.

Usage: python -I select_acrin_pretreatment.py   -> writes metadata/selected_series.csv and selected_uids.txt
"""
import json, os
import pandas as pd

ROOT = "/mnt/data2/ACRIN-NSCLC-FDG-PET"
WINDOW_DAYS = 60
MIN_IMAGES = 40
EXCLUDE = "SCOUT|TOPOGRAM|LOCALIZER|LOCATOR|SMART ?PREP|BOLUS|DOSE|REPORT|SCREEN|MONITOR|TRACKER"

s = pd.DataFrame(json.load(open(os.path.join(ROOT, "metadata", "series_metadata_full.json"))))
s["study_date"] = pd.to_datetime(s["StudyDate"].str[:10], errors="coerce")
img = s[s.Modality.isin(["CT", "PT"])]
d0 = img.groupby("PatientID").study_date.min().rename("d0")
s = s.join(d0, on="PatientID")
s["days_from_first"] = (s.study_date - s.d0).dt.days

desc = s.SeriesDescription.fillna("").str.upper()
sel = s[(s.Modality == "CT") & (s.ImageCount >= MIN_IMAGES) & ~desc.str.contains(EXCLUDE, regex=True)
        & (s.days_from_first <= WINDOW_DAYS)].copy()
sd = sel.StudyDesc.fillna("").str.upper()
sel["kind"] = "other CT"
sel.loc[sd.str.contains("CHEST|THORAX|LUNG|CT ") & ~sd.str.contains("PET"), "kind"] = "diagnostic chest CT"
sel.loc[sd.str.contains("PET") | desc.str.contains("CTAC|ATTEN|AC ", regex=True), "kind"] = "PET/CT CT"

cols = ["PatientID", "kind", "days_from_first", "StudyDesc", "SeriesDescription", "ImageCount", "FileSize",
        "Manufacturer", "ManufacturerModelName", "StudyInstanceUID", "SeriesInstanceUID"]
sel = sel.sort_values(["PatientID", "days_from_first", "kind"])[cols]
sel.to_csv(os.path.join(ROOT, "metadata", "selected_series.csv"), index=False)
open(os.path.join(ROOT, "metadata", "selected_uids.txt"), "w").write("\n".join(sel.SeriesInstanceUID) + "\n")

per = sel.groupby("PatientID").kind.agg(set)
print(f"patients in collection: {s.PatientID.nunique()} | with >=1 selected CT: {len(per)}")
print(f"  with diagnostic chest CT: {per.apply(lambda k: 'diagnostic chest CT' in k).sum()}"
      f" | with PET/CT CT: {per.apply(lambda k: 'PET/CT CT' in k).sum()}"
      f" | only 'other CT': {per.apply(lambda k: k == {'other CT'}).sum()}")
print(f"selected series: {len(sel)} | size: {sel.FileSize.sum() / 1e9:.1f} GB "
      f"(full collection {s.FileSize.sum() / 1e9:.1f} GB)")
print("patients without any selected CT:", sorted(set(s.PatientID) - set(per.index)))
