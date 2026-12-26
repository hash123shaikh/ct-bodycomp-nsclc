#!/usr/bin/env python3
"""ACRIN-NSCLC-FDG-PET: read DICOM headers of every downloaded CT series and choose ONE CT per patient.

Outputs (ACRIN-NSCLC-FDG-PET/metadata/):
  ct_candidates.csv   one row per series: geometry, kernel, contrast evidence, eligibility, rank
  ct_selected.csv     the chosen series per patient (read by build_ready.py --only acrin)

Selection rule (fixed 2026-12-23, BEFORE any ACRIN outcome analysis; uses image headers only):
  eligible  = axial, original/primary (or lossy-decompressed), not prone, >= 40 slices, near-uniform spacing, slice spacing <= 5 mm,
              z-extent >= 250 mm (whole thorax); if < 450 mm, description not abdominal/head/neck-only
  rank by   0) lossless before lossy-compressed (DERIVED|DECOMPRESSED; allowed only as last resort)
            1) no IV-contrast evidence in header/description before explicit contrast
            2) PET/CT CT before diagnostic CT (v2, 2026-12-23: the header contrast tag proved unreliable - the
               first two 'unenhanced' diagnostic CTs had aortic blood 166/253 HU on the image; trial PET/CT CTs
               are acquired without IV contrast and usually arms-up. Image-based contrast is checked in extract.py)
            2b) soft-tissue kernel before sharp/lung kernel (Lung1 planning CTs are soft-kernel; HU-based markers)
            3b) regular slice spacing before series needing resampling (<= 3x gaps, <= 5% irregular slices allowed)
            4) thinner slice spacing (<= 3 mm vs > 3 mm), 5) earliest study, 6) more slices
  v3 (2026-12-24, anatomy QC after segmentation, still before any outcome analysis): a series listed in
            metadata/ct_anatomy_qc.csv (no T4 vertebra / lung bases only on TotalSegmentator, i.e. the abdominal piece
            of a chest/abdomen/pelvis exam) is excluded and the next-ranked series is used. If a patient then has no
            eligible series, a series whose ONLY exclusion is z-extent 200-249 mm is accepted as a last resort.
Usage: python -I acrin_ct_candidates.py
"""
import glob, os, re
from multiprocessing import Pool
import numpy as np, pandas as pd, pydicom

ROOT = "/mnt/data2/ACRIN-NSCLC-FDG-PET"
SHARP = re.compile(r"LUNG|BONE|SHARP|DETAIL|EDGE|HIGH|\bB[5-9]\d|\bB[5-9]\d[fsh]?|\bFC5\d|\bFC8\d|\bYC|\bL\b|\bD\b|BL57|BR6|BR5", re.I)
SOFT = re.compile(r"STANDARD|SOFT|\bB[1-4]\d|FC1\d|FC0\d|FC2\d|\bA\b|\bB\b|\bC\b|BODY", re.I)
CONTRAST_DESC = re.compile(r"CONTRAST|\bPOST\b|ARTERIAL|PORTAL|VENOUS|DELAY|\bC\+|W/ ?C|WITH|ANGIO|\bPE\b|CTA|ENHANC|ISOVUE|OMNI|OPTIRAY|VISIPAQUE|ULTRAVIST", re.I)
NONCON_DESC = re.compile(r"NON ?CON|W/?O|WITHOUT|NO CONTRAST|PRE\b|UNENH", re.I)
BAD_REGION = re.compile(r"^(?!.*(CHEST|THORAX|LUNG|WB|WHOLE|BODY|CTAC|ATTEN|PET|C/A/P|CAP)).*(ABD|PELV|LIVER|KIDNEY|HEAD|BRAIN|NECK|SINUS)", re.I)
PETCT = re.compile(r"CTAC|ATTEN|\bAC\b|PET|\bWB\b|WHOLE ?BODY|FUSION|CT/WB", re.I)


def geometry(files, h):
    """slice-position statistics for a list of files (normal from header h)."""
    iop = np.array([float(v) for v in h.ImageOrientationPatient])
    nrm = np.cross(iop[:3], iop[3:])
    z = sorted(float(np.dot(nrm, [float(v) for v in pydicom.dcmread(
        f, stop_before_pixels=True, specific_tags=["ImagePositionPatient"]).ImagePositionPatient])) for f in files)
    dz = np.diff(z)
    med = float(np.median(dz)) if len(dz) else 0.0
    n_close = int((dz < 0.5 * med).sum()) if med else 0
    n_gap = int((dz > 1.5 * med).sum()) if med else 0
    return dict(axial=bool(abs(nrm[2]) > 0.9), n_files=len(files), n_irregular=n_close + n_gap,
                max_gap_mm=round(float(dz.max()), 2) if len(dz) else np.nan,
                slice_spacing=round(med, 3) if len(dz) else np.nan,
                spacing_uniform=bool(med > 0.3 and n_close + n_gap == 0 and np.ptp(dz) < 0.1 * med),
                z_extent_mm=round(z[-1] - z[0], 1) if z else 0.0)


def scan(row):
    """one row per series; a series that mixes several acquisitions with irregular spacing also gets
    one row per acquisition (acquisition = AcquisitionNumber; build_ready reads only those files)."""
    d = os.path.join(ROOT, row["path"])
    files = sorted(glob.glob(os.path.join(d, "*.dcm")))
    base = dict(patient_id=row["patient_id"], path=row["path"], series_uid=row["series_uid"], acquisition="",
                description=row["series_description"], study_date=str(row["study_date"])[:10], n_files=len(files))
    try:
        h = pydicom.dcmread(files[len(files) // 2], stop_before_pixels=True)
        kern = h.get("ConvolutionKernel", "")
        kern = "|".join(kern) if isinstance(kern, pydicom.multival.MultiValue) else str(kern)
        base.update(image_type="|".join(h.get("ImageType", [])), kernel=kern,
                    slice_thickness=float(h.get("SliceThickness", np.nan) or np.nan),
                    pixel_mm=float(h.PixelSpacing[0]), rows=int(h.Rows),
                    kvp=h.get("KVP", ""), ma=h.get("XRayTubeCurrent", ""), manufacturer=h.get("Manufacturer", ""),
                    contrast_agent=str(h.get("ContrastBolusAgent", "") or "").strip(),
                    contrast_route=str(h.get("ContrastBolusRoute", "") or "").strip(),
                    body_part=str(h.get("BodyPartExamined", "") or ""), study_desc=str(h.get("StudyDescription", "") or ""))
        rows = [dict(base, **geometry(files, h))]
        if not rows[0]["spacing_uniform"]:
            acq = {}
            for f in files:
                a = pydicom.dcmread(f, stop_before_pixels=True, specific_tags=["AcquisitionNumber"]).get("AcquisitionNumber")
                acq.setdefault(str(a), []).append(f)
            if len(acq) > 1:
                for a, fs in sorted(acq.items()):
                    if len(fs) >= 40:
                        rows.append(dict(base, acquisition=a, **geometry(fs, h)))
        return rows
    except Exception as e:
        return [dict(base, error=str(e)[:200])]


def classify(c):
    desc = (c.description.fillna("") + " " + c.study_desc.fillna(""))
    agent = c.contrast_agent.fillna("").str.upper()
    agent_yes = agent.ne("") & ~agent.str.match(r"^(NONE|NO|N/A|NA|0|-)$|NON|ORAL")  # oral-only != IV enhancement
    c["contrast_iv"] = agent_yes | (c.description.fillna("").str.contains(CONTRAST_DESC) & ~c.description.fillna("").str.contains(NONCON_DESC))
    c["contrast_evidence"] = np.where(agent_yes, "DICOM ContrastBolusAgent",
                                      np.where(c.contrast_iv, "series description", "none"))
    c["petct"] = desc.str.contains(PETCT)
    k = c.kernel.fillna("")
    c["kernel_class"] = np.where(k.str.contains(SHARP) | c.description.fillna("").str.contains(r"LUNG|BONE|HR\b", case=False), "sharp",
                                 np.where(k.str.contains(SOFT), "soft", "unknown"))
    it = c.image_type.fillna("").str.upper()
    reason = []
    for _, r in c.iterrows():
        why = []
        if isinstance(r.get("error"), str): why.append("header error")
        else:
            if not r.axial: why.append("not axial")
            t = str(r.image_type).upper()
            if "DERIVED" in t and "PRIMARY" not in t and "DECOMPRESSED" not in t: why.append("derived image")
            if "REFORMAT" in t or "AVERAGE" in t or "MIP" in t: why.append("reformat/average")
            if r.n_files < 40: why.append("< 40 slices")
            if not r.spacing_uniform and not (r.slice_spacing > 0.3 and r.max_gap_mm <= 3.01 * r.slice_spacing
                                              and r.n_irregular <= 0.05 * r.n_files):
                why.append("irregular slice spacing")
            if r.slice_spacing > 5.01: why.append("slice spacing > 5 mm")
            if r.z_extent_mm < 250: why.append("z-extent < 250 mm")
            if r.z_extent_mm < 450 and re.search(BAD_REGION, str(r.description)): why.append("non-thoracic region")
            if re.search(r"MIP|MPR|3D|\bVR\b|SCOUT|AVERAGE|AVG|EXP\b|EXPIR|PRONE", str(r.description), re.I): why.append("MIP/avg/expiratory/prone")
        reason.append("; ".join(why))
    c["exclusion"] = reason
    c["eligible"] = c.exclusion.eq("")
    return c


def main():
    idx = pd.read_csv(os.path.join(ROOT, "metadata", "series_index.csv"))
    idx = idx[idx.modality == "CT"]
    with Pool(8) as p:
        c = pd.DataFrame([r for rows in p.map(scan, idx.to_dict("records"), chunksize=2) for r in rows])
    c = classify(c)
    # v3 anatomy QC: series shown by segmentation not to contain the thorax
    qf = os.path.join(ROOT, "metadata", "ct_anatomy_qc.csv")
    if os.path.exists(qf):
        q = pd.read_csv(qf, dtype=str)
        key = lambda d: d.series_uid.astype(str) + "|" + d.acquisition.fillna("").astype(str).str.replace(r"\.0$", "", regex=True)
        bad = c.series_uid.notna() & key(c).isin(set(key(q)))
        c.loc[bad, "exclusion"] = c.loc[bad, "exclusion"].where(c.loc[bad, "exclusion"].eq(""), c.loc[bad, "exclusion"] + "; ") \
            + "anatomy QC: no thorax on segmentation"
        c["eligible"] = c.exclusion.eq("")
        print("anatomy-QC excluded series:", int(bad.sum()), "of", len(q))
    # v3 last resort: patient with no eligible series -> accept one whose only problem is z-extent 200-249 mm
    noel = set(c.patient_id) - set(c[c.eligible].patient_id)
    lr = c.patient_id.isin(noel) & c.exclusion.eq("z-extent < 250 mm") & (c.z_extent_mm >= 200)
    c.loc[lr, "eligible"] = True
    c["last_resort_short"] = lr
    print("last-resort short series made eligible:", sorted(c.loc[lr, "patient_id"].unique()))
    c["lossy"] = c.image_type.fillna("").str.upper().str.contains("DECOMPRESSED")
    c["needs_resample"] = ~c.spacing_uniform.astype(bool)
    c["rank_key"] = list(zip(c.lossy.astype(int), c.contrast_iv.astype(int), (~c.petct).astype(int),
                             c.kernel_class.map({"soft": 0, "unknown": 1, "sharp": 2}), c.needs_resample.astype(int), (c.slice_spacing > 3).astype(int),
                             c.study_date, -c.n_files))
    e = c[c.eligible].sort_values(["patient_id", "rank_key"])
    sel = e.groupby("patient_id").head(1).copy()
    n_el = e.groupby("patient_id").size()
    sel["n_eligible"] = sel.patient_id.map(n_el)
    sel["selection"] = sel.apply(lambda r: f"auto: {'contrast' if r.contrast_iv else 'unenhanced'}; {r.kernel_class} kernel; "
                                           f"{'PET/CT CT' if r.petct else 'diagnostic CT'}; {r.slice_spacing} mm; "
                                           f"{r.n_files} slices; {r.n_eligible} eligible"
                                           f"{'; LOSSY 6:1 compressed' if r.lossy else ''}"
                                           f"{'; resampled to uniform spacing' if r.needs_resample else ''}"
                                           f"{'; LAST RESORT z-extent ' + str(r.z_extent_mm) + ' mm' if r.last_resort_short else ''}"
                                           f"{'; acquisition ' + str(r.acquisition) + ' only' if str(r.acquisition) not in ('', 'nan') else ''}", axis=1)
    c.drop(columns="rank_key").to_csv(os.path.join(ROOT, "metadata", "ct_candidates.csv"), index=False)
    sel.drop(columns="rank_key").to_csv(os.path.join(ROOT, "metadata", "ct_selected.csv"), index=False)
    allp = sorted(idx.patient_id.unique())
    print(f"series {len(c)} | eligible {int(c.eligible.sum())} | patients {len(allp)} | selected {len(sel)}")
    print("no eligible CT:", sorted(set(allp) - set(sel.patient_id)))
    print(sel.groupby(["contrast_iv", "kernel_class", "petct"]).size().to_string())
    print("exclusion reasons:\n" + c.loc[~c.eligible, "exclusion"].str.split("; ").explode().value_counts().to_string())


if __name__ == "__main__":
    main()
