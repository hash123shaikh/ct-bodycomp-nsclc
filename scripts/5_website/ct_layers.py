"""The CT slice of the website and its four color layers: patient LUNG1-001, T4 mid-slice.

Same slice, crop and tissue limits as docs/images/scan_slice.py. Needs the scan from TCIA, its tumor mask and the
TotalSegmentator label maps, so it does not run from this repository alone.
Run:  python scripts/5_website/ct_layers.py folder_with_scans folder_with_label_maps
"""
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs/images"))
from scan_slice import LUNGS, NEAREST, ball, body, crop, edge, gray, load  # noqa: E402

COLORS = {"muscle": (232, 84, 84), "fat": (244, 196, 48), "bone": (120, 214, 88), "lung": (86, 200, 240)}


def main(scans, maps, patient="LUNG1-001"):
    c, sp, total, tissue, vbody, z = load(scans, maps, patient)
    sl, ti = c[:, :, z].T, tissue[:, :, z].T
    x0, x1, y0, y1 = body(sl)
    where = ((x0 + x1) / 2, (y0 + y1) / 2), max((x1 - x0) * 1.04 * sp[0], (y1 - y0) * 1.06 * sp[1] / .62), sp[:2], (900, 558)
    Image.fromarray(gray(sl, -200, 250, *where).astype(np.uint8)).convert("L").save(ROOT / "web/ct.jpg", quality=85)

    gtv = np.asanyarray(nib.as_closest_canonical(nib.load(Path(scans) / patient / "masks/gtv.nii.gz")).dataobj) > 0
    near = ndimage.distance_transform_edt(~gtv, sampling=sp)[:, :, z].T <= 5      # tumor and 5 mm around it
    lungs = np.isin(total[:, :, z].T, LUNGS)
    core = ndimage.binary_erosion((total == 40) & (vbody == 1), ball(2, sp, inplane_only=True))[:, :, z].T
    masks = {"muscle": (ti == 3) & (sl >= -29) & (sl <= 150), "fat": (ti == 1) & (sl >= -190) & (sl <= -30), "bone": core,
             "lung": lungs & ~near & (sl < -950)}
    for name, m in masks.items():
        alpha = (crop(m.astype(np.uint8) * 255, *where, NEAREST) > 127) * (230 if name == "lung" else 150)
        if name == "lung":
            alpha[edge(lungs, where, 2)] = 255
        a = np.zeros((*alpha.shape, 4), np.uint8)
        a[..., :3], a[..., 3] = COLORS[name], alpha
        Image.fromarray(a).quantize(8, method=Image.Quantize.FASTOCTREE).save(ROOT / f"web/layer-{name}.png", optimize=True)
        print(name, int(m.sum()), "voxels,", round(float(m.sum() * sp[0] * sp[1] / 100), 2), "square cm")


if __name__ == "__main__":
    main(*sys.argv[1:])
