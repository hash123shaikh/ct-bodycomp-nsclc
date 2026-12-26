#!/usr/bin/env python3
"""Segmentation QC: TotalSegmentator vs. Lung1 manual RT organ contours.

Dice is computed on the axial slices where the manual contour exists (RT contours of
cord/oesophagus/heart often cover only part of the scan). GTV (+0) is removed from both
lung masks because RT lung contours exclude the tumour.
Output: results/qc_dice_lung1.csv and a summary table on stdout.
"""
import glob, os
import numpy as np, nibabel as nib, pandas as pd

READY = "/mnt/data2/NSCLC_ready/lung1"
SEGS = "/mnt/data2/projects/host_biomarkers/segs/lung1"
RES = "/mnt/data2/projects/host_biomarkers/results"
PAIRS = {"lung_left": [10, 11], "lung_right": [12, 13, 14], "heart": [51],
         "esophagus": [15], "spinal_cord": [79]}


def arr(p):
    return np.asanyarray(nib.load(p).dataobj)


rows = []
for tp in sorted(glob.glob(os.path.join(SEGS, "*", "total.nii.gz"))):
    pid = tp.split("/")[-2]
    seg = arr(tp)
    gp = os.path.join(READY, pid, "masks", "gtv.nii.gz")
    gtv = arr(gp) > 0 if os.path.exists(gp) else np.zeros(seg.shape, bool)
    for organ, labs in PAIRS.items():
        mp = os.path.join(READY, pid, "masks", f"{organ}.nii.gz")
        if not os.path.exists(mp):
            continue
        man = arr(mp) > 0
        auto = np.isin(seg, labs)
        if organ.startswith("lung"):
            man &= ~gtv; auto &= ~gtv
        zs = man.any(axis=(0, 1))
        a, m = auto[:, :, zs], man[:, :, zs]
        denom = a.sum() + m.sum()
        rows.append(dict(patient_id=pid, organ=organ,
                         dice=2 * (a & m).sum() / denom if denom else np.nan,
                         voxels_manual=int(m.sum()), voxels_auto=int(a.sum())))
df = pd.DataFrame(rows)
os.makedirs(RES, exist_ok=True)
df.to_csv(os.path.join(RES, "qc_dice_lung1.csv"), index=False)
s = df.groupby("organ").dice.describe(percentiles=[.25, .5, .75])[["count", "25%", "50%", "75%", "min"]].round(3)
print(s.to_string())
low = df[df.dice < 0.6].sort_values("dice")
print(f"\nLow-Dice cases (<0.6), n={len(low)}:")
print(low.head(20).to_string(index=False))
