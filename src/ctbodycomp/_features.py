"""Feature extraction copied verbatim from scripts/extract.py (sha256 4eac0d0975e1adfc...), the code used in the study.

Do not edit: tests/test_features_verbatim.py checks that every function here is identical to scripts/extract.py.
Inputs are TotalSegmentator label maps on the CT grid ('total', 'vertebrae_body', 'tissue_types', optional
'coronary_arteries') and the CT in HU.
"""
import numpy as np
import nibabel as nib
from scipy import ndimage as ndi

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
