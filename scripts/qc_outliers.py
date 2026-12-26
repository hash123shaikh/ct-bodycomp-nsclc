#!/usr/bin/env python3
"""Visual QC images for host-marker outliers (> 3 SD) plus typical reference patients.

One PNG per patient, 4 panels:
  a) T4 mid-slice, soft-tissue window, no overlay
  b) same slice with the masks exactly as measured: muscle red, subcutaneous fat yellow, other torso fat orange
  c) sagittal through the spine: thoracic vertebrae coloured, T4 measurement slice marked
  d) mid-thoracic vertebral body (bone window) with the vertebral-body mask used for bone density
Also writes qc/outliers/index.html (all images on one page) and review.csv (verdict to fill in).

Usage: python -I qc_outliers.py
"""
import os, sys
import numpy as np, nibabel as nib, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import VERT, READY, OUT  # noqa: E402
from analyze import HOST, collect, prep  # noqa: E402

QC = "/mnt/data2/projects/host_biomarkers/qc/outliers"


def canon(p):
    im = nib.as_closest_canonical(nib.load(p))
    return np.asanyarray(im.dataobj), im.header.get_zooms()[:3]


def win(a, level, width):
    lo, hi = level - width / 2, level + width / 2
    return np.clip((a - lo) / (hi - lo), 0, 1)


def axial(a):   # canonical RAS -> display: anterior up, patient right on image left (radiological)
    return a.T[::-1, ::-1]


def sagittal(a):  # a[y, z] -> superior up, anterior left
    return a.T[::-1, ::-1]


def mid_slice(mask):
    zs = np.where(mask.any(axis=(0, 1)))[0]
    return int(zs[len(zs) // 2]) if len(zs) else None


def panel(pid, flags, row, out):
    d = os.path.join(OUT, "lung1", pid)
    ct, sp = canon(os.path.join(READY, "lung1", pid, "ct.nii.gz"))
    seg, _ = canon(os.path.join(d, "total.nii.gz"))
    tis, _ = canon(os.path.join(d, "tissue.nii.gz"))
    vb, _ = canon(os.path.join(d, "vbody.nii.gz"))
    z4 = mid_slice(seg == VERT["T4"])
    fig, ax = plt.subplots(1, 4, figsize=(22, 6.2))
    for a in ax:
        a.axis("off")
    if z4 is not None:
        c, t = ct[:, :, z4], tis[:, :, z4]
        img = win(c, 40, 400)
        asp = sp[1] / sp[0]
        ax[0].imshow(axial(img), cmap="gray", aspect=asp)
        ax[0].set_title(f"a) T4 slice z={z4} (soft tissue)")
        lab = np.zeros(c.shape, np.uint8)
        lab[(t == 1) & (c >= -190) & (c <= -30)] = 1   # subcutaneous fat
        lab[(t == 2) & (c >= -190) & (c <= -30)] = 2   # other torso fat
        lab[(t == 3) & (c >= -29) & (c <= 150)] = 3    # skeletal muscle
        ax[1].imshow(axial(img), cmap="gray", aspect=asp)
        ov = np.ma.masked_equal(axial(lab), 0)
        ax[1].imshow(ov, cmap=ListedColormap(["yellow", "orange", "red"]), vmin=1, vmax=3, alpha=0.45,
                     aspect=asp, interpolation="nearest")
        ax[1].set_title("b) as measured: muscle red, SAT yellow, torso fat orange")
    # sagittal through spine centre
    th = np.isin(seg, [VERT[f"T{i}"] for i in range(1, 13)])
    if th.any():
        x = int(np.round(np.where(th)[0].mean()))
        s_ct = win(ct[x], 300, 1500)
        lab = np.zeros(seg[x].shape, np.uint8)
        for i in range(1, 13):
            lab[seg[x] == VERT[f"T{i}"]] = i
        ax[2].imshow(sagittal(s_ct), cmap="gray", aspect=sp[2] / sp[1])
        ax[2].imshow(np.ma.masked_equal(sagittal(lab), 0), cmap="tab20", vmin=1, vmax=12, alpha=0.5,
                     aspect=sp[2] / sp[1], interpolation="nearest")
        if z4 is not None:
            ax[2].axhline(seg.shape[2] - 1 - z4, color="cyan", lw=1.5)
        for i in (1, 4, 8, 12):
            m = sagittal(lab) == i
            if m.any():
                r, cc = np.argwhere(m).mean(axis=0)
                ax[2].text(cc + 25, r, f"T{i}", color="white", fontsize=10, weight="bold")
        ax[2].set_title("c) sagittal: thoracic vertebrae, cyan = T4 slice")
    # bone: middle present thoracic vertebra
    present = [i for i in range(1, 13) if (seg == VERT[f"T{i}"]).any()]
    if present:
        i = present[len(present) // 2]
        v = (seg == VERT[f"T{i}"]) & (vb == 1)
        zb = mid_slice(v)
        if zb is not None:
            ax[3].imshow(axial(win(ct[:, :, zb], 300, 1500)), cmap="gray", aspect=sp[1] / sp[0])
            ax[3].imshow(np.ma.masked_equal(axial(v[:, :, zb].astype(np.uint8)), 0), cmap=ListedColormap(["lime"]),
                         alpha=0.35, aspect=sp[1] / sp[0], interpolation="nearest")
            ax[3].set_title(f"d) T{i} vertebral body (bone window)")
    vals = (f"muscle area {row.t4_smm_cm2:.0f} cm² | muscle HU {row.t4_smm_hu:.1f} | SAT {row.t4_sat_cm2:.0f} cm² | "
            f"bone HU {row.bone_hu_thoracic_mean:.0f} | contrast {bool(row.contrast)} | "
            f"pixel {sp[0]:.2f} mm, slice {sp[2]:.1f} mm")
    fig.suptitle(f"{pid}   —   {flags}\n{vals}", fontsize=13)
    fig.tight_layout()
    fig.savefig(out, dpi=80)
    plt.close(fig)


def main():
    os.makedirs(QC, exist_ok=True)
    df = prep(collect())   # same analysis set as analyze.py / sensitivity.py
    L = df[(df.dataset == "lung1") & df.os_days.notna() & df.log_gtv.notna()].dropna(subset=list(HOST)).reset_index(drop=True)
    z = (L[list(HOST)] - L[list(HOST)].mean()) / L[list(HOST)].std()
    out = (z.abs() > 3).any(axis=1)
    rows = []
    for i in L.index[out]:
        rows.append((L.patient_id[i], ", ".join(f"{c} z={z.loc[i, c]:+.1f}" for c in HOST if abs(z.loc[i, c]) > 3)))
    typical = z.abs().max(axis=1).sort_values().index[:2]   # closest to average on all markers
    rows += [(L.patient_id[i], "REFERENCE (typical patient)") for i in typical]
    html = ["<html><body style='background:#111;color:#eee;font-family:sans-serif'><h2>Host-marker outlier QC</h2>"]
    for pid, flags in rows:
        p = os.path.join(QC, f"{pid}.png")
        panel(pid, flags, L.set_index("patient_id").loc[pid], p)
        html.append(f"<h3>{pid} — {flags}</h3><img src='{pid}.png' style='max-width:100%'>")
        print("wrote", p, flush=True)
    open(os.path.join(QC, "index.html"), "w").write("\n".join(html) + "</body></html>")
    pd.DataFrame([{"patient_id": p, "flag": fl, "verdict (ok / seg_error / exclude)": "", "note": ""}
                  for p, fl in rows]).to_csv(os.path.join(QC, "review.csv"), index=False)


if __name__ == "__main__":
    main()
