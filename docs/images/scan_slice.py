#!/usr/bin/env python3
"""The two real CT pictures in the pipeline figure: LUNG1-001 at the T4 mid-slice, as scanned and with the outlines.

Same patient, slice, brightness window and tissue limits as panel b of figures/fig2_measurements.png; the lung outline is
added. Needs the scan from TCIA and its TotalSegmentator label maps, so it does not run from this repository alone.

Run:  python docs/images/scan_slice.py ct.nii.gz segmentation_folder
"""
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image
from scipy import ndimage

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "src"))
from ctbodycomp._features import ball  # noqa: E402

RATIO, WIDTH = 0.6, 660
COLORS = {"muscle": (224, 72, 72), "fat": (242, 194, 48), "bone": (127, 211, 91)}
LUNG = (86, 200, 240)


def main(ct_path, seg):
    ct = nib.as_closest_canonical(nib.load(ct_path))
    c, sp = np.asanyarray(ct.dataobj), tuple(float(v) for v in ct.header.get_zooms())
    total, tissue, vbody = (np.asanyarray(nib.as_closest_canonical(nib.load(Path(seg) / f"{n}.nii.gz")).dataobj)
                            for n in ("total", "tissue", "vbody"))
    zs = np.where((total == 40).any(axis=(0, 1)))[0]        # T4, as in extract.py
    z = int(zs[len(zs) // 2])
    sl, ti = c[:, :, z].T, tissue[:, :, z].T
    core = ndimage.binary_erosion((total == 40) & (vbody == 1), ball(2, sp, inplane_only=True))[:, :, z].T
    masks = {"muscle": (ti == 3) & (sl >= -29) & (sl <= 150), "fat": (ti == 1) & (sl >= -190) & (sl <= -30), "bone": core}
    lung = np.isin(total[:, :, z].T, [10, 11, 12, 13, 14])

    lab, _ = ndimage.label(ndimage.binary_opening(sl > -500, iterations=2))
    ys, xs = np.where(lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1)
    w = max((xs.max() - xs.min()) * 1.06, (ys.max() - ys.min()) * 1.1 / RATIO)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    box = (cx - w / 2, sl.shape[0] - cy - w * RATIO / 2, cx + w / 2, sl.shape[0] - cy + w * RATIO / 2)
    size = (WIDTH, round(WIDTH * RATIO))

    def crop(a, how):
        return Image.fromarray(a[::-1]).transform(size, Image.Transform.EXTENT, box, how)

    gray = np.asarray(crop(((np.clip(sl, -200, 250) + 200) / 450 * 255).astype(np.uint8), Image.Resampling.BICUBIC))
    plain = np.repeat(gray[..., None], 3, 2).astype(float)
    color = plain.copy()
    for name, m in masks.items():
        on = np.asarray(crop(m.astype(np.uint8) * 255, Image.Resampling.NEAREST)) > 127
        color[on] = 0.4 * color[on] + 0.6 * np.array(COLORS[name])
    on = np.asarray(crop(lung.astype(np.uint8) * 255, Image.Resampling.BICUBIC)) > 127
    color[ndimage.binary_dilation(on, iterations=2) & ~ndimage.binary_erosion(on, iterations=2)] = LUNG
    for name, a in (("scan-plain", plain), ("scan-outlined", color)):
        Image.fromarray(a.astype(np.uint8)).save(OUT / f"{name}.jpg", quality=86)
        print(OUT / f"{name}.jpg")


if __name__ == "__main__":
    main(*sys.argv[1:])
