#!/usr/bin/env python3
"""The real CT pictures used on the front page, all from Lung1.

    workflow-coronal.jpg   LUNG1-001 from the front, lung outline and the T4 level
    workflow-axial.jpg     LUNG1-001 at the T4 mid-slice, with the outlined tissues
    patient-208.jpg, patient-037.jpg   the two patients of the opening, same slice level and brightness window

Slice choice and tissue limits are those of extract.py and of figures/fig2_measurements.png. Needs the scans from TCIA and
their TotalSegmentator label maps, so it does not run from this repository alone.

Run:  python docs/images/scan_slice.py folder_with_scans folder_with_label_maps     (one subfolder per patient in each)
"""
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "src"))
from ctbodycomp._features import ball  # noqa: E402

COLORS = {"muscle": (224, 72, 72), "fat": (242, 194, 48), "bone": (127, 211, 91)}
LUNG, LUNGS = (86, 200, 240), [10, 11, 12, 13, 14]
BICUBIC, NEAREST = Image.Resampling.BICUBIC, Image.Resampling.NEAREST


def load(scans, maps, patient):
    ct = nib.as_closest_canonical(nib.load(Path(scans) / patient / "ct.nii.gz"))
    seg = [np.asanyarray(nib.as_closest_canonical(nib.load(Path(maps) / patient / f"{n}.nii.gz")).dataobj)
           for n in ("total", "tissue", "vbody")]
    c, sp = np.asanyarray(ct.dataobj), tuple(float(v) for v in ct.header.get_zooms())
    zs = np.where((seg[0] == 40).any(axis=(0, 1)))[0]        # T4 is label 40
    return c, sp, *seg, int(zs[len(zs) // 2])


def body(sl):
    """Left, right, bottom and top of the body, in pixels."""
    lab, _ = ndimage.label(ndimage.binary_opening(sl > -500, iterations=2))
    ys, xs = np.where(lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1)
    return xs.min(), xs.max(), ys.min(), ys.max()


def crop(a, center, mm, sp, size, how):
    """The part of a slice around `center` (pixels) that is `mm` wide, with square pixels."""
    w, h = mm / sp[0], mm * size[1] / size[0] / sp[1]
    top = a.shape[0] - center[1]
    box = (center[0] - w / 2, top - h / 2, center[0] + w / 2, top + h / 2)
    out = np.asarray(Image.fromarray(a[::-1]).transform(size, Image.Transform.EXTENT, box, how))
    return out[:, ::-1]                                     # as radiologists read it: patient's right on the left


def gray(sl, low, high, *where):
    g = crop(((np.clip(sl, low, high) - low) / (high - low) * 255).astype(np.uint8), *where, BICUBIC)
    return np.repeat(g[..., None], 3, 2).astype(float)


def edge(mask, where, width):
    on = crop(mask.astype(np.uint8) * 255, *where, BICUBIC) > 127
    return ndimage.binary_dilation(on, iterations=width) & ~on


def save(name, a):
    Image.fromarray(a.astype(np.uint8)).save(OUT / name, quality=88)
    print(OUT / name)


def main(scans, maps):
    c, sp, total, tissue, vbody, z = load(scans, maps, "LUNG1-001")
    sl, ti = c[:, :, z].T, tissue[:, :, z].T
    x0, x1, y0, y1 = body(sl)
    where = ((x0 + x1) / 2, (y0 + y1) / 2), max((x1 - x0) * 1.04 * sp[0], (y1 - y0) * 1.06 * sp[1] / .62), sp[:2], (900, 558)
    a = gray(sl, -200, 250, *where)
    core = ndimage.binary_erosion((total == 40) & (vbody == 1), ball(2, sp, inplane_only=True))[:, :, z].T
    for name, m in (("muscle", (ti == 3) & (sl >= -29) & (sl <= 150)), ("fat", (ti == 1) & (sl >= -190) & (sl <= -30)),
                    ("bone", core)):
        on = crop(m.astype(np.uint8) * 255, *where, NEAREST) > 127
        a[on] = .4 * a[on] + .6 * np.array(COLORS[name])
    a[edge(np.isin(total[:, :, z].T, LUNGS), where, 4)] = LUNG
    save("workflow-axial.jpg", a)

    y = int(np.argmax(np.isin(total, LUNGS).sum(axis=(0, 2))))
    cor = c[:, y, :].T
    size = (560, 620)
    where = ((x0 + x1) / 2, cor.shape[0] / 2), cor.shape[0] * sp[2] * size[0] / size[1], (sp[0], sp[2]), size
    a = gray(cor, -1000, 400, *where)
    a[edge(np.isin(total[:, y, :].T, LUNGS), where, 4)] = LUNG
    level = size[1] * (1 - (z + .5) / cor.shape[0])
    im = Image.fromarray(a.astype(np.uint8))
    for x in range(0, size[0], 26):
        ImageDraw.Draw(im).line([(x, level), (x + 15, level)], fill="white", width=4)
    save("workflow-coronal.jpg", np.asarray(im))
    print("T4 level, share of the height from the top:", round(level / size[1], 3))

    for n in ("208", "037"):
        c, sp, total, tissue, vbody, z = load(scans, maps, f"LUNG1-{n}")
        sl = c[:, :, z].T
        x0, x1, y0, y1 = body(sl)
        where = ((x0 + x1) / 2, (y0 + y1) / 2), 440, sp[:2], (840, 520)       # both patients at the same scale
        save(f"patient-{n}.jpg", gray(sl, -120, 160, *where))


if __name__ == "__main__":
    main(*sys.argv[1:])
