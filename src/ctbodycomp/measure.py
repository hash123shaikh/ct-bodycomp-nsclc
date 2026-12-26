"""Measure the five CT markers (plus contrast and arm position) for one chest CT.

Two steps:
  1. ``segment()`` runs TotalSegmentator (tasks: total, vertebrae_body, tissue_types, coronary_arteries).
     ``tissue_types`` needs a free academic licence from the TotalSegmentator authors.
  2. ``measure()`` reads the CT and the label maps and returns the study's features, computed with the exact
     functions used in the study (``ctbodycomp._features``).
"""
from __future__ import annotations

import os

import numpy as np

from . import _features as F

HUMERUS = (69, 70)        # TotalSegmentator 'total' labels, humerus left/right
T4_LABEL = F.VERT["T4"]
SEG_FILES = {"total": "total.nii.gz", "vertebrae_body": "vbody.nii.gz",
             "tissue_types": "tissue.nii.gz", "coronary_arteries": "coronary.nii.gz"}


def segment(ct_path: str, out_dir: str, device: str = "gpu") -> dict:
    """Run the four TotalSegmentator tasks used in the study (skips outputs that already exist)."""
    from totalsegmentator.python_api import totalsegmentator
    os.makedirs(out_dir, exist_ok=True)
    paths = {}
    for task, fn in SEG_FILES.items():
        p = os.path.join(out_dir, fn)
        if not os.path.exists(p):
            totalsegmentator(ct_path, p, ml=True, task=task, device=device, quiet=True)
        paths[task] = p
    return paths


def arms_down_t4(seg: np.ndarray, spacing) -> bool | None:
    """Study rule (scripts/arm_position.py): humerus > 0.5 cm2 on either side of the T4 mid-slice."""
    zs = np.where((seg == T4_LABEL).any(axis=(0, 1)))[0]
    if not len(zs):
        return None
    sl = seg[:, :, int(zs[len(zs) // 2])]
    px = spacing[0] * spacing[1] / 100
    return bool((sl == HUMERUS[0]).sum() * px > 0.5 or (sl == HUMERUS[1]).sum() * px > 0.5)


def measure(ct_path: str, seg_dir: str, gtv_path: str | None = None, contrast_tag: bool = False) -> dict:
    """Compute the features for one CT from the label maps in ``seg_dir`` (file names as in ``SEG_FILES``).

    ``gtv_path``: optional tumour mask; the tumour plus a 5-mm margin is removed from the lungs before the
    emphysema measurement, as in the study. ``contrast_tag``: True if the DICOM header records contrast; the
    image-based check (aortic blood > 100 HU) is applied in any case.
    """
    ct, sp = F.load(ct_path)
    seg, _ = F.load(os.path.join(seg_dir, SEG_FILES["total"]))
    vb, _ = F.load(os.path.join(seg_dir, SEG_FILES["vertebrae_body"]))
    tis, _ = F.load(os.path.join(seg_dir, SEG_FILES["tissue_types"]))
    cor_p = os.path.join(seg_dir, SEG_FILES["coronary_arteries"])
    cor = F.load(cor_p)[0] if os.path.exists(cor_p) else None
    gtv = F.load(gtv_path)[0] if gtv_path else None
    f = F.features(ct.astype(np.int16), seg, vb, gtv, sp, contrast_tag, tis, cor)
    f["arms_down_t4"] = arms_down_t4(seg, sp)
    f["spacing"] = [float(s) for s in sp]
    return f
