#!/usr/bin/env python3
"""Opportunistic host biomarkers from planning/diagnostic chest CT.

For each patient in /mnt/data2/NSCLC_ready:
  1. TotalSegmentator 'total' (multilabel) + 'vertebrae_body'  (open, no licence)
  2. Features:
       emphysema   : lung volume, %LAA<-950 HU, 15th percentile lung HU (tumour excluded)
       cardiac     : heart volume, cardiac calcium Agatston-like proxy (non-contrast only),
                     aortic calcium volume (non-contrast only)
       bone        : trabecular HU of vertebral body at T12 (fallback T11, T10, L1),
                     plus mean over all fully-covered thoracic bodies
       muscle      : erector spinae (autochthon) area + mean HU at the bone level mid-slice
Outputs per patient: <OUT>/<dataset>/<pid>/{total.nii.gz, vbody.nii.gz, features.json}

Usage: python -I extract.py --dataset lung1 [--patients A B ...] [--limit N]
"""
import argparse, json, os, sys, time, traceback
import numpy as np, nibabel as nib, pandas as pd
from scipy import ndimage as ndi

READY = "/mnt/data2/NSCLC_ready"
OUT = "/mnt/data2/projects/host_biomarkers/segs"

T = {"heart": 51, "aorta": 52, "esophagus": 15, "autochthon_left": 86, "autochthon_right": 87}
LUNG = [10, 11, 12, 13, 14]
VERT = {f"T{i}": 44 - i for i in range(1, 13)}          # T1=43 ... T12=32
VERT.update({"L1": 31, "L2": 30, "L3": 29})
BONES = list(range(25, 51)) + list(range(92, 118))       # vertebrae, ribs, sternum, cartilages
BONE_LEVELS = ["T12", "T11", "T10", "L1"]


def load(p):
    im = nib.load(p)
    return np.asanyarray(im.dataobj), im.header.get_zooms()[:3]


def ball(r_mm, sp, inplane_only=False):
    r = [max(1, int(round(r_mm / s))) for s in sp]
    if inplane_only:
        r[2] = 0
    g = np.ogrid[tuple(slice(-k, k + 1) for k in r)]
    d = sum((g[i] / r[i]) ** 2 for i in range(3) if r[i])
    return np.broadcast_to(d <= 1, tuple(2 * k + 1 for k in r)).copy()


def truncated(mask):
    """True if mask touches the first or last axial slice (structure cut by scan range)."""
    return bool(mask[:, :, 0].any() or mask[:, :, -1].any())


def agatston(ct, region, sp, thick):
    px_area = sp[0] * sp[1]
    total, n_les = 0.0, 0
    cand = (ct >= 130) & region
    lab, n = ndi.label(cand, structure=np.ones((3, 3, 3)))
    if n == 0:
        return 0.0, 0
    sizes = ndi.sum(cand, lab, range(1, n + 1)) * px_area * sp[2]
    keep = np.isin(lab, np.where(sizes >= 1.0 * sp[2])[0] + 1)   # >= 1 mm^2 equivalent
    for z in np.where(keep.any(axis=(0, 1)))[0]:
        sl, l2 = ndi.label(keep[:, :, z])
        for k in range(1, l2 + 1):
            m = sl == k
            area = m.sum() * px_area
            if area < 1.0:
                continue
            peak = ct[:, :, z][m].max()
            w = 1 if peak < 200 else 2 if peak < 300 else 3 if peak < 400 else 4
            total += area * w
            n_les += 1
    return float(total * thick / 3.0), n_les


def tissue_at_slice(ct, tis, z, sp, prefix, f):
    """Body composition on one axial slice (licensed tissue_types task)."""
    a = sp[0] * sp[1] / 100.0                      # cm^2 per pixel
    c, t = ct[:, :, z], tis[:, :, z]
    sat = (t == 1) & (c >= -190) & (c <= -30)
    tfat = (t == 2) & (c >= -190) & (c <= -30)
    smm = (t == 3) & (c >= -29) & (c <= 150)
    f[f"{prefix}_sat_cm2"] = float(sat.sum() * a)
    f[f"{prefix}_torsofat_cm2"] = float(tfat.sum() * a)
    f[f"{prefix}_smm_cm2"] = float(smm.sum() * a)
    f[f"{prefix}_smm_hu"] = float(c[smm].mean()) if smm.any() else None
    f[f"{prefix}_body_touches_fov"] = bool((t[[0, -1], :] > 0).any() or (t[:, [0, -1]] > 0).any())


def features(ct, seg, vb, gtv, sp, contrast, tis=None, cor=None):
    f = {}
    vox_ml = np.prod(sp) / 1000.0
    # ---- lungs / emphysema
    lung = np.isin(seg, LUNG)
    if gtv is not None:
        lung &= ~ndi.binary_dilation(gtv > 0, ball(5, sp))
    lv = ct[lung]
    f["lung_vol_ml"] = float(lung.sum() * vox_ml)
    f["lung_truncated"] = truncated(lung)
    if lv.size:
        f["laa950_pct"] = float((lv < -950).mean() * 100)
        f["lung_p15_hu"] = float(np.percentile(lv, 15))
        f["lung_mean_hu"] = float(lv.mean())
    # ---- heart / calcium
    heart = seg == T["heart"]
    f["heart_vol_ml"] = float(heart.sum() * vox_ml)
    f["heart_truncated"] = truncated(heart)
    # Image-based contrast detection: the DICOM ContrastBolusAgent tag is empty for many
    # contrast-enhanced Lung1 scans. Unenhanced blood ~30-50 HU; enhanced > 100 HU.
    a_core = ndi.binary_erosion(seg == T["aorta"], iterations=2)
    h_core = ndi.binary_erosion(heart, iterations=3)
    f["aorta_blood_hu"] = float(np.median(ct[a_core])) if a_core.sum() > 50 else None
    f["heart_blood_hu"] = float(np.median(ct[h_core])) if h_core.sum() > 50 else None
    blood = f["aorta_blood_hu"] if f["aorta_blood_hu"] is not None else f["heart_blood_hu"]
    f["contrast_tag"] = bool(contrast)
    f["contrast_image"] = None if blood is None else bool(blood > 100)
    contrast = bool(contrast) or bool(f["contrast_image"])
    f["contrast"] = contrast
    if not contrast and blood is not None and heart.any():
        excl = ndi.binary_dilation(np.isin(seg, BONES), ball(3, sp))
        excl |= ndi.binary_dilation(seg == T["esophagus"], ball(2, sp))
        excl |= ndi.binary_dilation(seg == T["aorta"], ball(2, sp))
        region = ndi.binary_dilation(heart, ball(3, sp, inplane_only=True)) & ~excl
        f["cac_agatston_proxy"], f["cac_lesions"] = agatston(ct, region, sp, sp[2])
        aorta = seg == T["aorta"]
        f["aortic_calc_ml"] = float(((ct >= 130) & aorta).sum() * vox_ml)
        if cor is not None:
            # true coronary calcium: coronary-artery mask dilated 2 mm, bones/aorta excluded
            creg = ndi.binary_dilation(cor > 0, ball(2, sp)) & ~excl
            f["coronary_vol_ml"] = float((cor > 0).sum() * vox_ml)
            f["cac_coronary_agatston"], f["cac_coronary_lesions"] = agatston(ct, creg, sp, sp[2])
    # ---- bone + muscle at one level
    f["vertebrae_present"] = [k for k, v in VERT.items() if (seg == v).any() and not truncated(seg == v)]
    body = vb == 1
    for lvl in BONE_LEVELS:
        v = seg == VERT[lvl]
        if not v.any() or truncated(v):
            continue
        core = ndi.binary_erosion(v & body, ball(2, sp, inplane_only=True))
        if core.sum() * vox_ml < 1.0:
            continue
        f["bone_level"] = lvl
        f["bone_hu"] = float(np.median(ct[core]))
        zs = np.where(v.any(axis=(0, 1)))[0]
        zm = int(zs[len(zs) // 2])
        m = np.isin(seg[:, :, zm], [T["autochthon_left"], T["autochthon_right"]])
        mm = m & (ct[:, :, zm] >= -29) & (ct[:, :, zm] <= 150)
        f["muscle_area_cm2"] = float(mm.sum() * sp[0] * sp[1] / 100)
        f["muscle_hu"] = float(ct[:, :, zm][mm].mean()) if mm.any() else None
        if tis is not None:
            tissue_at_slice(ct, tis, zm, sp, "lvl", f)
        break
    # T4 level (pectoralis / upper-chest body composition; present on almost every chest CT)
    if tis is not None:
        v4 = seg == VERT["T4"]
        if v4.any() and not truncated(v4):
            zs = np.where(v4.any(axis=(0, 1)))[0]
            tissue_at_slice(ct, tis, int(zs[len(zs) // 2]), sp, "t4", f)
    th = []
    for i in range(1, 13):
        v = seg == VERT[f"T{i}"]
        if v.any() and not truncated(v):
            core = ndi.binary_erosion(v & body, ball(2, sp, inplane_only=True))
            if core.sum() * vox_ml >= 1.0:
                th.append(float(np.median(ct[core])))
    f["bone_hu_thoracic_mean"] = float(np.mean(th)) if th else None
    f["n_thoracic_bodies"] = len(th)
    return f


def run_one(dataset, pid, idx_row, device):
    from totalsegmentator.python_api import totalsegmentator
    od = os.path.join(OUT, dataset, pid)
    os.makedirs(od, exist_ok=True)
    ct_p = os.path.join(READY, idx_row["ct_path"])
    t0 = time.time()
    tot_p, vb_p = os.path.join(od, "total.nii.gz"), os.path.join(od, "vbody.nii.gz")
    if not os.path.exists(tot_p):
        totalsegmentator(ct_p, tot_p, ml=True, task="total", device=device, quiet=True)
    if not os.path.exists(vb_p):
        totalsegmentator(ct_p, vb_p, ml=True, task="vertebrae_body", device=device, quiet=True)
    tis_p, cor_p = os.path.join(od, "tissue.nii.gz"), os.path.join(od, "coronary.nii.gz")
    if not os.path.exists(tis_p):
        totalsegmentator(ct_p, tis_p, ml=True, task="tissue_types", device=device, quiet=True)
    if not os.path.exists(cor_p):
        totalsegmentator(ct_p, cor_p, ml=True, task="coronary_arteries", device=device, quiet=True)
    t_seg = time.time() - t0
    ct, sp = load(ct_p)
    seg, _ = load(tot_p)
    vb, _ = load(vb_p)
    tis, _ = load(tis_p)
    cor, _ = load(cor_p)
    assert ct.shape == seg.shape == vb.shape == tis.shape == cor.shape
    gtv = None
    if isinstance(idx_row.get("gtv_path"), str):
        gtv, _ = load(os.path.join(READY, idx_row["gtv_path"]))
    contrast = isinstance(idx_row.get("contrast_agent"), str) and idx_row["contrast_agent"].strip() != ""
    f = features(ct.astype(np.int16), seg, vb, gtv, sp, contrast, tis, cor)
    f.update(dataset=dataset, patient_id=pid, seg_seconds=round(t_seg, 1),
             spacing=[float(s) for s in sp])
    with open(os.path.join(od, "features.json"), "w") as fh:
        json.dump(f, fh, indent=1)
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--patients", nargs="*")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--device", default="gpu")
    ap.add_argument("--shard", default="0/1", help="k/n: process every n-th patient starting at k")
    a = ap.parse_args()
    idx = pd.read_csv(os.path.join(READY, "image_index.csv"))
    idx = idx[(idx.dataset == a.dataset) & idx.ct_path.notna()]
    if a.patients:
        idx = idx[idx.patient_id.isin(a.patients)]
    if a.limit:
        idx = idx.head(a.limit)
    k, n = map(int, a.shard.split("/"))
    idx = idx.iloc[k::n]
    ok = err = 0
    for _, r in idx.iterrows():
        done = os.path.join(OUT, a.dataset, r.patient_id, "features.json")
        if os.path.exists(done) and not os.environ.get("HB_RECOMPUTE"):
            ok += 1  # already finished; set HB_RECOMPUTE=1 to force recomputing features
            print(f"OK {r.patient_id} seg=0.0s skipped", flush=True)
            continue
        try:
            f = run_one(a.dataset, r.patient_id, r.to_dict(), a.device)
            ok += 1
            print(f"OK {r.patient_id} seg={f['seg_seconds']}s", flush=True)
        except Exception:
            err += 1
            print(f"ERR {r.patient_id}\n{traceback.format_exc()}", flush=True)
    print(f"DONE ok={ok} err={err}", flush=True)


if __name__ == "__main__":
    main()
