#!/usr/bin/env python3
"""Build an analysis-ready NIfTI + harmonized-clinical layer from the clean TCIA DICOM folders.

Datasets (DICOM, read-only):  /mnt/data2/NSCLC-Radiomics, /mnt/data2/NSCLC-Radiogenomics,
                              /mnt/data2/NSCLC-Radiomics-Genomics
Output:                       /mnt/data2/NSCLC_ready

Usage: python -I build_ready.py [--limit N] [--workers W] [--only lung1,radiogenomics,lung3,acrin]
With --only, rows of the other datasets are kept from the existing image_index.csv.
ACRIN: the CT per patient is chosen beforehand by acrin_ct_candidates.py (metadata/ct_selected.csv).
"""
import argparse, csv, glob, os, re, sys, traceback
from datetime import datetime
from multiprocessing import Pool

import numpy as np
import pandas as pd
import pydicom
import SimpleITK as sitk

D2 = "/mnt/data2"
SRC = {"lung1": f"{D2}/NSCLC-Radiomics", "radiogenomics": f"{D2}/NSCLC-Radiogenomics",
       "lung3": f"{D2}/NSCLC-Radiomics-Genomics", "acrin": f"{D2}/ACRIN-NSCLC-FDG-PET"}
ALL_DATASETS = "lung1,radiogenomics,lung3,acrin"
OUT = f"{D2}/NSCLC_ready"

# Lung1 RTSTRUCT names -> standard mask names
LUNG1_ORGANS = {"lung-left": "lung_left", "lung-right": "lung_right", "lungs-total": "lungs_total",
                "heart": "heart", "esophagus": "esophagus", "spinal-cord": "spinal_cord"}
EXCLUDE_DESC = re.compile(r"scout|topo|locali|mip|mpr|3d|\bvr\b", re.I)  # never usable (orientation is checked separately)
PETCT_DESC = re.compile(r"fusion|atten|\bac\b|pet", re.I)  # low-dose CT from PET/CT: fallback only


# ---------------------------------------------------------------- DICOM helpers
def read_ct(series_dir):
    r = sitk.ImageSeriesReader()
    files = r.GetGDCMSeriesFileNames(series_dir)
    if not files:
        raise RuntimeError(f"no DICOM series in {series_dir}")
    # drop exact duplicate slices (same position AND identical pixels); fail on conflicting duplicates
    seen, keep, dropped = {}, [], []
    for f in files:
        ds = pydicom.dcmread(f)
        key = tuple(round(float(v), 3) for v in ds.ImagePositionPatient)
        if key in seen:
            if seen[key] == ds.PixelData:
                dropped.append(os.path.basename(f))
                continue
            raise RuntimeError(f"two different slices at position {key}")
        seen[key] = ds.PixelData
        keep.append(f)
    r.SetFileNames(keep)
    img = r.Execute()
    hdr = pydicom.dcmread(keep[0], stop_before_pixels=True)
    note = f"dropped duplicate slice(s): {';'.join(dropped)}" if dropped else ""
    return img, list(keep), hdr, note


def sop_index(files):
    return {pydicom.dcmread(f, stop_before_pixels=True, specific_tags=["SOPInstanceUID"]).SOPInstanceUID: i
            for i, f in enumerate(files)}


def ct_meta(img, hdr):
    g = lambda k: str(getattr(hdr, k, "") or "").replace(",", ";")
    kern = getattr(hdr, "ConvolutionKernel", "")
    kern = "|".join(kern) if isinstance(kern, (list, pydicom.multival.MultiValue)) else str(kern)
    sx, sy, sz = img.GetSpacing()
    nx, ny, nz = img.GetSize()
    return dict(spacing_x=round(sx, 4), spacing_y=round(sy, 4), spacing_z=round(sz, 4),
                size_x=nx, size_y=ny, size_z=nz, slice_thickness=g("SliceThickness"), kernel=kern.replace(",", ";"),
                manufacturer=g("Manufacturer"), model=g("ManufacturerModelName"), kvp=g("KVP"),
                contrast_agent=g("ContrastBolusAgent"), ct_series_uid=g("SeriesInstanceUID"))


def mask_like(arr, ref):
    m = sitk.GetImageFromArray(arr.astype(np.uint8))
    m.CopyInformation(ref)
    return m


def seg_to_masks(seg_path, files, ref):
    """DICOM-SEG -> {segment_label: zyx uint8 array} on the CT grid, matched by referenced SOP UID."""
    d = pydicom.dcmread(seg_path)
    px = d.pixel_array
    if px.ndim == 2:
        px = px[None]
    idx = sop_index(files)
    nz, ny, nx = sitk.GetArrayViewFromImage(ref).shape
    if px.shape[1:] != (ny, nx):
        raise RuntimeError(f"SEG in-plane size {px.shape[1:]} != CT {(ny, nx)}")
    labels = {s.SegmentNumber: s.SegmentLabel for s in d.SegmentSequence}
    out = {}
    shared = d.SharedFunctionalGroupsSequence[0]
    for i, fg in enumerate(d.PerFrameFunctionalGroupsSequence):
        sid = getattr(fg, "SegmentIdentificationSequence", None) or getattr(shared, "SegmentIdentificationSequence")
        segno = sid[0].ReferencedSegmentNumber
        z = None
        try:  # preferred: explicit reference to the source CT slice
            uid = fg.DerivationImageSequence[0].SourceImageSequence[0].ReferencedSOPInstanceUID
            z = idx.get(uid)
        except AttributeError:
            pass
        if z is None:  # fallback: match the frame's physical position to the CT grid
            ipp = [float(v) for v in fg.PlanePositionSequence[0].ImagePositionPatient]
            ci = ref.TransformPhysicalPointToContinuousIndex(ipp)
            if abs(ci[0]) > 0.05 or abs(ci[1]) > 0.05 or abs(ci[2] - round(ci[2])) > 0.05 or not 0 <= round(ci[2]) < nz:
                raise RuntimeError(f"SEG frame at {ipp} does not fall on a CT slice (index {ci})")
            z = int(round(ci[2]))
        a = out.setdefault(labels[segno], np.zeros((nz, ny, nx), np.uint8))
        a[z] |= (px[i] > 0).astype(np.uint8)
    return out


def rtstruct_to_masks(rt_path, ct_dir, files, ref):
    """RTSTRUCT -> {roi_name: zyx uint8 array} on the CT grid (rasterised with rt-utils)."""
    from rt_utils import RTStructBuilder
    import tempfile
    tmp = None
    if len(files) != len(glob.glob(os.path.join(ct_dir, "*.dcm"))):  # duplicates were dropped: give rt-utils only kept slices
        tmp = tempfile.mkdtemp(prefix="rtu_")
        for f in files:
            os.symlink(f, os.path.join(tmp, os.path.basename(f)))
        ct_dir = tmp
    try:
        rt = RTStructBuilder.create_from(dicom_series_path=ct_dir, rt_struct_path=rt_path)
        warn = ""
    except Exception as e:  # e.g. RTSTRUCT references a slice missing from the CT series
        rt = RTStructBuilder.create_from(dicom_series_path=ct_dir, rt_struct_path=rt_path, warn_only=True)
        warn = f"rtstruct warn_only: {e}"
    # rt-utils orders slices by its own sort; map them back to our (GDCM-sorted) order by SOP UID
    rt_order = [s.SOPInstanceUID for s in rt.series_data]
    idx = sop_index(files)
    perm = [idx[u] for u in rt_order]
    out = {}
    for name in rt.get_roi_names():
        try:
            m = rt.get_roi_mask_by_name(name)  # (rows, cols, slices) in rt order
        except Exception as e:
            print(f"   ! could not rasterise ROI '{name}': {e}", flush=True)
            continue
        arr = np.zeros((len(files),) + m.shape[:2], np.uint8)
        arr[perm] = np.moveaxis(m, 2, 0).astype(np.uint8)
        out[name] = arr
    if tmp:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    return out, warn


def write(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sitk.WriteImage(img, path, useCompression=True)


def mask_stats(ct_arr, m, spacing):
    n = int(m.sum())
    vol = n * np.prod(spacing) / 1000.0
    hu = float(ct_arr[m > 0].mean()) if n else float("nan")
    return round(vol, 2), round(hu, 1)


# ---------------------------------------------------------------- per-dataset jobs
def job_lung1(pid):
    root = SRC["lung1"]
    ct_dir = f"{root}/patients/{pid}/CT"
    img, files, hdr, dup = read_ct(ct_dir)
    ct_arr = sitk.GetArrayViewFromImage(img)
    od = f"{OUT}/lung1/{pid}"
    write(sitk.Cast(img, sitk.sitkInt16), f"{od}/ct.nii.gz")
    rec = dict(dataset="lung1", patient_id=pid, ct_path=f"lung1/{pid}/ct.nii.gz",
               ct_source=os.path.relpath(ct_dir, D2), ct_selection="only CT", **ct_meta(img, hdr))
    masks, warn = rtstruct_to_masks(f"{root}/patients/{pid}/RTSTRUCT/rtstruct.dcm", ct_dir, files, img)
    rec["qc_note"] = ";".join(filter(None, [warn, dup]))
    gtv_other = np.zeros(ct_arr.shape, np.uint8)
    saved, other_names = [], []
    for name, a in masks.items():
        low = name.strip().lower()
        if low == "gtv-1":
            std = "gtv"
        elif low.startswith("gtv"):
            gtv_other |= a
            other_names.append(name)
            continue
        elif low in LUNG1_ORGANS:
            std = LUNG1_ORGANS[low]
        else:
            continue
        write(mask_like(a, img), f"{od}/masks/{std}.nii.gz")
        saved.append(std)
        if std == "gtv":
            rec["gtv_volume_ml"], rec["gtv_mean_hu"] = mask_stats(ct_arr, a, img.GetSpacing())
    if other_names:
        write(mask_like(gtv_other, img), f"{od}/masks/gtv_other.nii.gz")
        saved.append("gtv_other")
    rec.update(masks=";".join(sorted(saved)), gtv_other_rois=";".join(other_names),
               gtv_path=f"lung1/{pid}/masks/gtv.nii.gz" if "gtv" in saved else "")
    # QC: compare our RTSTRUCT GTV-1 with the independent DICOM-SEG GTV-1 (different conversion path)
    seg = glob.glob(f"{root}/patients/{pid}/SEG/seg.dcm")
    if seg and "gtv" in saved:
        try:
            sm = seg_to_masks(seg[0], files, img)
            g = next((v for k, v in sm.items() if k.lower().startswith("gtv") or "neoplasm" in k.lower()), None)
            a = masks[next(k for k in masks if k.strip().lower() == "gtv-1")]
            if g is not None:
                rec["qc_dice_rtstruct_vs_seg"] = round(2 * float((a & g).sum()) / max(1, float(a.sum() + g.sum())), 3)
        except Exception as e:
            rec["qc_dice_rtstruct_vs_seg"] = f"err:{e}"
    return rec


def rg_pick_ct(pid, idx_rows, ct_date):
    cands = []
    for r in idx_rows:
        if r["modality"] != "CT" or EXCLUDE_DESC.search(r["series_description"] or ""):
            continue
        if int(r["n_files"] or 0) < 40:
            continue
        hdr = pydicom.dcmread(sorted(glob.glob(f"{SRC['radiogenomics']}/{r['path']}/*.dcm"))[0], stop_before_pixels=True)
        iop = [float(x) for x in getattr(hdr, "ImageOrientationPatient", [1, 0, 0, 0, 1, 0])]
        if abs(np.cross(iop[:3], iop[3:])[2]) < 0.9:  # not axial
            continue
        th = float(getattr(hdr, "SliceThickness", 99) or 99)
        sd = (r["series_date"] or r["study_date"] or "")[:10].replace("-", "")
        try:
            gap = abs((datetime.strptime(sd, "%Y%m%d") - datetime.strptime(ct_date, "%Y%m%d")).days)
        except ValueError:
            gap = 9999
        tier = 1 if PETCT_DESC.search(r["series_description"] or "") else 0
        cands.append((tier, gap > 1, gap, th, -int(r["n_files"]), r["path"]))
    if not cands:
        return None, "no axial CT found"
    cands.sort()
    t, off, gap, th, n, path = cands[0]
    kind = "PET/CT low-dose CT (no diagnostic CT available)" if t else "diagnostic axial CT"
    when = "on clinical CT date (+/-1 day)" if not off else f"NOT on clinical CT date ({gap if gap < 9999 else '?'} days away)"
    return path, f"auto: {kind}; {when}; {th} mm; {-n} slices; {len(cands)} candidates"


def job_rg(args):
    pid, ct_date = args
    root = SRC["radiogenomics"]
    rows = [r for r in csv.DictReader(open(f"{root}/metadata/series_index.csv")) if r["patient_id"] == pid]
    seg_path = f"{root}/patients/{pid}/SEG/seg.dcm"
    rec = dict(dataset="radiogenomics", patient_id=pid)
    if os.path.exists(seg_path):
        ref = pydicom.dcmread(seg_path, stop_before_pixels=True).ReferencedSeriesSequence[0].SeriesInstanceUID
        ct_rel = next(r["path"] for r in rows if r["series_uid"] == ref)
        sel = "series referenced by the tumour SEG"
    else:
        ct_rel, sel = rg_pick_ct(pid, rows, ct_date)
        if ct_rel is None:
            rec.update(ct_selection=sel)
            return rec
    ct_dir = f"{root}/{ct_rel}"
    img, files, hdr, dup = read_ct(ct_dir)
    od = f"{OUT}/radiogenomics/{pid}"
    write(sitk.Cast(img, sitk.sitkInt16), f"{od}/ct.nii.gz")
    rec.update(ct_path=f"radiogenomics/{pid}/ct.nii.gz", ct_source=os.path.relpath(ct_dir, D2), ct_selection=sel,
               **ct_meta(img, hdr))
    if os.path.exists(seg_path):
        sm = seg_to_masks(seg_path, files, img)
        g = np.zeros(sitk.GetArrayViewFromImage(img).shape, np.uint8)
        for a in sm.values():
            g |= a
        write(mask_like(g, img), f"{od}/masks/gtv.nii.gz")
        rec["gtv_volume_ml"], rec["gtv_mean_hu"] = mask_stats(sitk.GetArrayViewFromImage(img), g, img.GetSpacing())
        rec.update(masks="gtv", gtv_path=f"radiogenomics/{pid}/masks/gtv.nii.gz",
                   seg_label_in_dicom=";".join(sm))
    return rec


def read_ct_resampled(files):
    """Irregular series (a missing or extra slice): drop near-duplicate positions, then interpolate
    linearly onto a uniform grid at the median slice spacing. Returns image, kept files, header, note."""
    hs = [(pydicom.dcmread(f, stop_before_pixels=True), f) for f in files]
    h0 = hs[0][0]
    iop = np.array([float(v) for v in h0.ImageOrientationPatient]); nrm = np.cross(iop[:3], iop[3:])
    hs.sort(key=lambda t: float(np.dot(nrm, [float(v) for v in t[0].ImagePositionPatient])))
    z = np.array([float(np.dot(nrm, [float(v) for v in h.ImagePositionPatient])) for h, _ in hs])
    med = float(np.median(np.diff(z)))
    keep = [0]
    for i in range(1, len(z)):
        if z[i] - z[keep[-1]] >= 0.5 * med:
            keep.append(i)
    z = z[keep]; hs = [hs[i] for i in keep]
    vol = np.stack([sitk.GetArrayFromImage(sitk.ReadImage(f))[0].astype(np.float32) for _, f in hs])
    zt = np.arange(z[0], z[-1] + 0.01 * med, med)
    j = np.clip(np.searchsorted(z, zt, side="right") - 1, 0, len(z) - 2)
    w = np.clip((zt - z[j]) / (z[j + 1] - z[j]), 0, 1)[:, None, None]
    out = (1 - w) * vol[j] + w * vol[j + 1]
    img = sitk.GetImageFromArray(np.round(out).astype(np.int16))
    ps = [float(v) for v in h0.PixelSpacing]
    img.SetSpacing((ps[1], ps[0], med))
    img.SetOrigin(tuple(float(v) for v in hs[0][0].ImagePositionPatient))
    img.SetDirection(tuple(np.concatenate([iop[:3], iop[3:], nrm]).reshape(3, 3).T.flatten()))
    note = f"resampled to uniform {med:.2f} mm: dropped {len(files) - len(keep)} near-duplicate slice(s), " \
           f"{len(zt)} slices from {len(keep)}"
    return img, [f for _, f in hs], h0, note


def job_acrin(pid):
    root = SRC["acrin"]
    sel = pd.read_csv(f"{root}/metadata/ct_selected.csv", dtype={"acquisition": str})
    r = sel[sel.patient_id == pid]
    if r.empty:
        return dict(dataset="acrin", patient_id=pid, ct_selection="no eligible CT (acrin_ct_candidates.py)")
    r = r.iloc[0]
    ct_dir = f"{root}/{r.path}"
    files = sorted(glob.glob(f"{ct_dir}/*.dcm"))
    acq = r.acquisition if isinstance(r.acquisition, str) and r.acquisition not in ("", "nan") else None
    if acq is not None:
        files = [f for f in files if str(pydicom.dcmread(f, stop_before_pixels=True,
                 specific_tags=["AcquisitionNumber"]).get("AcquisitionNumber")) == acq]
    if bool(r.needs_resample):
        img, files, hdr, note = read_ct_resampled(files)
    else:
        rd = sitk.ImageSeriesReader()
        ids = rd.GetGDCMSeriesIDs(ct_dir)
        gd = rd.GetGDCMSeriesFileNames(ct_dir, ids[0]) if len(ids) == 1 else files
        gd = [f for f in gd if f in set(files)] if acq is not None else gd
        rd.SetFileNames(list(gd)); img = rd.Execute()
        hdr = pydicom.dcmread(gd[0], stop_before_pixels=True); note = ""
    od = f"{OUT}/acrin/{pid}"
    write(sitk.Cast(img, sitk.sitkInt16), f"{od}/ct.nii.gz")
    meta = ct_meta(img, hdr)
    meta["contrast_agent_raw"] = meta.pop("contrast_agent")
    # extract.py treats a non-empty contrast_agent as IV contrast: store the selection-rule decision there
    meta["contrast_agent"] = (r.contrast_agent if isinstance(r.contrast_agent, str) and r.contrast_agent.strip()
                              else "IV contrast per series description") if bool(r.contrast_iv) else ""
    flags = ";".join(filter(None, [note, "LOSSY 6:1 compressed source" if bool(r.lossy) else "",
                                   f"acquisition {acq} only" if acq else ""]))
    return dict(dataset="acrin", patient_id=pid, ct_path=f"acrin/{pid}/ct.nii.gz",
                ct_source=os.path.relpath(ct_dir, D2), ct_selection=r.selection, qc_note=flags,
                ct_kind="PET/CT CT" if bool(r.petct) else "diagnostic CT", kernel_class=r.kernel_class,
                ct_study_date=r.study_date, **meta)


def job_lung3(pid):
    ct_dir = f"{SRC['lung3']}/patients/{pid}/CT"
    img, files, hdr, dup = read_ct(ct_dir)
    write(sitk.Cast(img, sitk.sitkInt16), f"{OUT}/lung3/{pid}/ct.nii.gz")
    return dict(dataset="lung3", patient_id=pid, ct_path=f"lung3/{pid}/ct.nii.gz",
                ct_source=os.path.relpath(ct_dir, D2), ct_selection="only CT", **ct_meta(img, hdr))


def run(task):
    fn, arg = task
    pid = arg[0] if isinstance(arg, tuple) else arg
    try:
        r = fn(arg)
        print(f"ok   {r['dataset']:13s} {pid}  {r.get('masks', '')}", flush=True)
        return r
    except Exception as e:
        print(f"FAIL {pid}: {e}\n{traceback.format_exc()}", flush=True)
        return dict(patient_id=pid, error=str(e))


# ---------------------------------------------------------------- clinical harmonisation
def d(s):
    try:
        return datetime.strptime(str(s), "%m/%d/%Y")
    except Exception:
        return None


def histo(s):
    s = str(s).lower()
    if "adeno" in s: return "adenocarcinoma"
    if "squamous" in s: return "squamous"
    if "large" in s: return "large_cell"
    if s in ("nan", "", "not collected", "na"): return ""
    return "nos_other"


def clin_lung1():
    a = pd.read_csv(f"{SRC['lung1']}/clinical/NSCLC-Radiomics-Lung1.clinical-version3-Oct-2019.csv")
    st = lambda v, p: "" if pd.isna(v) else f"{p}{int(v)}" if float(v) < 5 else ""  # T5 is a placeholder = missing
    return pd.DataFrame(dict(
        patient_id=a.PatientID, dataset="lung1", site="MAASTRO", age=a.age.round(1), sex=a.gender.str.lower(),
        histology=a.Histology.map(histo), t_stage=a["clinical.T.Stage"].map(lambda v: st(v, "T")),
        n_stage=a["Clinical.N.Stage"].map(lambda v: st(v, "N")), m_stage=a["Clinical.M.Stage"].map(lambda v: st(v, "M")),
        overall_stage=a["Overall.Stage"].fillna(""), stage_type="clinical",
        treatment="radiotherapy (+/- chemotherapy)", os_days=a["Survival.time"], os_event=a["deadstatus.event"],
        os_origin="start of treatment (per dataset)", raw_t_stage=a["clinical.T.Stage"]))


def clin_rg():
    b = pd.read_csv(f"{SRC['radiogenomics']}/clinical/NSCLCR01Radiogenomic_DATA_LABELS_2018-05-22_1500-shifted.csv")
    nc = lambda v: "" if str(v).strip() in ("Not Collected", "nan", "Unknown") else str(v).strip()
    rows = []
    for _, r in b.iterrows():
        ct, death, alive = d(r["CT Date"]), d(r["Date of Death"]), d(r["Date of Last Known Alive"])
        dead = str(r["Survival Status"]).strip() == "Dead"
        end = death if dead else alive
        rec = d(r["Date of Recurrence"])
        w = pd.to_numeric(r["Weight (lbs)"], errors="coerce")
        rows.append(dict(
            patient_id=r["Case ID"], dataset="radiogenomics", site=r["Patient affiliation"],
            age=r["Age at Histological Diagnosis"], sex=str(r["Gender"]).lower(), histology=histo(r["Histology "]),
            t_stage=nc(r["Pathological T stage"]), n_stage=nc(r["Pathological N stage"]), m_stage=nc(r["Pathological M stage"]),
            overall_stage="", stage_type="pathological", grade=nc(r["Histopathological Grade"]),
            treatment="surgery" + (" + adjuvant" if r["Adjuvant Treatment"] == "Yes" else ""),
            adjuvant_chemo=nc(r["Chemotherapy"]), adjuvant_radiation=nc(r["Radiation"]),
            smoking_status=str(r["Smoking status"]).lower(), pack_years=pd.to_numeric(r["Pack Years"], errors="coerce"),
            weight_kg=round(w * 0.4536, 1) if pd.notna(w) else np.nan,
            egfr=nc(r["EGFR mutation status"]), kras=nc(r["KRAS mutation status"]), alk=nc(r["ALK translocation status"]),
            os_days=(end - ct).days if (ct and end) else np.nan, os_event=int(dead), os_origin="CT date",
            recurrence=nc(r["Recurrence"]), rfs_days=((rec if rec else end) - ct).days if (ct and (rec or end)) else np.nan,
            ct_date=ct.strftime("%Y-%m-%d") if ct else ""))
    return pd.DataFrame(rows)


def clin_acrin():
    """ACRIN 6668 case-report forms -> harmonized rows. Days are relative to Base_dt (registration).
    OS origin = date of first treatment (T1 t1e2d), as for Lung1 (start of treatment)."""
    root = f"{SRC['acrin']}/clinical"
    def load(f):
        x = pd.concat([pd.read_csv(f"{root}/file_set_{i}/{f}.csv", low_memory=False) for i in (1, 2)], ignore_index=True)
        x.columns = x.columns.str.lower()
        return x
    a0 = load("A0").drop_duplicates("cn").set_index("cn")
    i1 = load("I1").drop_duplicates("cn").set_index("cn")
    t1 = load("T1").drop_duplicates("cn").set_index("cn")
    o1 = load("O1").drop_duplicates("cn").set_index("cn")
    f1, f2 = load("F1"), load("F2")
    fu = pd.concat([f1.rename(columns={"f1e1d": "assess", "f1e2": "vital", "f1e3d": "contact"}),
                    f2.rename(columns={"f2e1d": "assess", "f2e2": "vital", "f2e3d": "contact"})])[["cn", "assess", "vital", "contact"]]
    hist = {1: "squamous", 2: "adenocarcinoma", 3: "large_cell", 4: "nos_other", 5: "nos_other", 6: "adenocarcinoma",
            7: "nos_other", 8: "nos_other"}
    rows = []
    for cn in sorted(set(a0.index) | set(i1.index)):
        g = fu[fu.cn == cn]
        dead = g[g.vital == 2]
        t0 = t1.t1e2d.get(cn, np.nan)
        if len(dead) and dead.contact.notna().any():
            end, ev = dead.contact.max(), 1
        elif len(dead) or (g.vital == 9).any():
            end, ev = np.nan, 1            # dead, date unknown -> no usable time
        elif len(g):
            end, ev = np.nanmax([g.assess.max(), g.contact.max()]), 0
        else:
            end, ev = np.nan, np.nan
        ps = i1.i1e5.get(cn, np.nan)
        rows.append(dict(
            patient_id=f"ACRIN-NSCLC-FDG-PET-{int(cn):03d}", dataset="acrin", site="ACRIN 6668 multicentre",
            age=a0.entryage.get(cn, np.nan), sex={1: "male", 2: "female"}.get(a0.a0e11.get(cn), ""),
            histology=hist.get(o1.o1e50.get(cn), "") if cn in o1.index else "",
            overall_stage={1: "IIB", 2: "IIIA", 3: "IIIB", 4: "other"}.get(i1.i1e6.get(cn), ""), stage_type="clinical",
            performance_status=ps if ps in (0, 1, 2, 3, 4) else np.nan,
            weight_kg=i1.i1e2.get(cn, np.nan), weight_loss_pct_3m=i1.i1e3.get(cn, np.nan),
            treatment="concurrent platinum-based chemoradiotherapy",
            os_days=(end - t0) if pd.notna(end) and pd.notna(t0) else np.nan, os_event=ev,
            os_origin="date of first treatment (T1 form)"))
    return pd.DataFrame(rows)


def clin_lung3():
    c = pd.read_excel(f"{SRC['lung3']}/clinical/Lung3.metadata.xls")
    k = lambda s: "characteristics.tag." + s
    return pd.DataFrame(dict(
        patient_id=c["sample.name"], dataset="lung3", site="MAASTRO", sex=c[k("gender")].str.lower().map({"m": "male", "f": "female"}),
        histology=c[k("histology")].map(histo), t_stage=c[k("stage.primary.tumor")].str.replace("p", "", regex=False),
        n_stage=c[k("stage.nodes")].str.replace("p", "", regex=False), m_stage=c[k("stage.mets")].str.replace("p", "", regex=False),
        stage_type="pathological", grade=c[k("grade")], tumor_max_diameter_cm=c[k("tumor.size.maximumdiameter")],
        treatment="surgery", geo_cel_file=c["CEL.file"]))


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--only", default=ALL_DATASETS)
    ap.add_argument("--patients", default="", help="comma list: rerun only these, merging into existing CSVs")
    a = ap.parse_args()
    sitk.ProcessObject_SetGlobalDefaultNumberOfThreads(2)
    os.makedirs(OUT, exist_ok=True)
    only = a.only.split(",")

    clin = pd.concat([clin_lung1(), clin_rg(), clin_lung3(), clin_acrin()], ignore_index=True)
    rg_date = dict(zip(clin.patient_id, clin.get("ct_date", pd.Series(dtype=str)).fillna("").str.replace("-", "")))

    tasks = []
    sel = set(filter(None, a.patients.split(",")))
    lim = lambda xs: [x for x in xs if x in sel] if sel else (xs[:a.limit] if a.limit else xs)
    if "lung1" in only:
        tasks += [(job_lung1, p) for p in lim(sorted(os.listdir(f"{SRC['lung1']}/patients")))]
    if "radiogenomics" in only:
        tasks += [(job_rg, (p, rg_date.get(p, ""))) for p in lim(sorted(os.listdir(f"{SRC['radiogenomics']}/patients")))]
    if "lung3" in only:
        tasks += [(job_lung3, p) for p in lim(sorted(os.listdir(f"{SRC['lung3']}/patients")))]
    if "acrin" in only:
        tasks += [(job_acrin, p) for p in lim(sorted(os.listdir(f"{SRC['acrin']}/patients")))]

    with Pool(a.workers) as pool:
        recs = pool.map(run, tasks, chunksize=1)
    img = pd.DataFrame(recs)
    tag = "" if not a.limit else "_test"
    if sel and os.path.exists(f"{OUT}/image_index.csv"):
        old = pd.read_csv(f"{OUT}/image_index.csv")
        img = pd.concat([old[~old.patient_id.isin(sel)], img], ignore_index=True).sort_values(["dataset", "patient_id"])
    elif set(only) != set(ALL_DATASETS.split(",")) and not a.limit and os.path.exists(f"{OUT}/image_index.csv"):
        old = pd.read_csv(f"{OUT}/image_index.csv")   # keep the datasets not rebuilt in this run
        img = pd.concat([old[~old.dataset.isin(only)], img], ignore_index=True).sort_values(["dataset", "patient_id"])
    sel_txt = img.get("ct_selection", pd.Series("", index=img.index)).fillna("")
    gap = sel_txt.str.extract(r"\((\d+) days away\)")[0].astype(float)
    img["ct_date_gap_days"] = np.where(sel_txt.str.contains(r"on clinical CT date \(\+/-1 day\)"), 0, gap)
    img.to_csv(f"{OUT}/image_index{tag}.csv", index=False)

    clin = clin.drop(columns=["raw_t_stage"], errors="ignore")
    keep = img[["patient_id", "ct_path", "gtv_path"]] if "gtv_path" in img else img[["patient_id", "ct_path"]]
    clin = clin.merge(keep, on="patient_id", how="left")
    clin["has_ct"] = clin.ct_path.notna() & (clin.ct_path.astype(str) != "nan")
    clin["has_tumor_mask"] = clin.get("gtv_path", pd.Series("", index=clin.index)).fillna("").astype(str).str.len() > 0
    clin.to_csv(f"{OUT}/clinical_harmonized{tag}.csv", index=False)
    n_err = int(img.get("error", pd.Series(dtype=str)).notna().sum())
    print(f"DONE. patients processed: {len(img)}  errors: {n_err}", flush=True)


if __name__ == "__main__":
    main()
