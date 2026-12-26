#!/usr/bin/env python3
"""Detect arms-down scans: humerus (TotalSegmentator labels 69/70) present on the T4 mid-slice.

With arms down, the tissue_types skeletal-muscle and fat masks at T4 include shoulder/arm tissue,
inflating T4 muscle and fat areas and mixing arm muscle into T4 muscle density.
Writes results/arm_position.csv (all datasets).  Usage: python -I arm_position.py
"""
import glob, os
from multiprocessing import Pool
import numpy as np, nibabel as nib, pandas as pd

SEGS = "/mnt/data2/projects/host_biomarkers/segs"
RES = "/mnt/data2/projects/host_biomarkers/results"
T4, HUM = 40, (69, 70)


def one(p):
    ds, pid = p.split(os.sep)[-3:-1]
    seg = np.asanyarray(nib.load(p).dataobj)
    zs = np.where((seg == T4).any(axis=(0, 1)))[0]
    if not len(zs):
        return dict(dataset=ds, patient_id=pid, t4_found=False)
    z = int(zs[len(zs) // 2])
    sl = seg[:, :, z]
    sp = nib.load(p).header.get_zooms()
    px = sp[0] * sp[1] / 100
    l, r = (sl == HUM[0]).sum() * px, (sl == HUM[1]).sum() * px
    hum_any = np.isin(seg, HUM).any(axis=(0, 1))
    return dict(dataset=ds, patient_id=pid, t4_found=True, humerus_t4_left_cm2=round(l, 2),
                humerus_t4_right_cm2=round(r, 2), arms_down_t4=bool(l > 0.5 or r > 0.5),
                humerus_slices_in_scan=int(hum_any.sum()))


if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(SEGS, "*", "*", "total.nii.gz")))
    with Pool(8) as pool:
        rows = pool.map(one, files, chunksize=4)
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(RES, "arm_position.csv"), index=False)
    print(d.groupby("dataset").arms_down_t4.agg(["sum", "count"]))
