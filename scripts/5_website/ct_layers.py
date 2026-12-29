"""The CT slice of every patient on the website, with the tissue found on it (T4 mid-slice, the study's own limits).

For each patient of the main analysis:  web/ct/ID.webp  the slice, patient's right on the left, window -200 to 250 HU
                                        web/ct/ID.png   what was found, added up per pixel: 1 muscle, 2 fat, 4 vertebra, 8 lung
and web/ct/index.json: ID -> width of the picture in mm. A patient is written only if muscle and fat on the slice are the
values of data/ct_measurements_all.csv. Needs the scans from TCIA and their TotalSegmentator label maps, so it does not run
from this repository alone. Finished patients are skipped.

Run:  python scripts/5_website/ct_layers.py folder_with_scans folder_with_label_maps [--only ID ID ...] [--workers 4]
      (both folders: one subfolder per cohort, then one per patient)
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import nibabel as nib
import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "web/ct"
sys.path.insert(0, str(ROOT / "docs/images"))
from scan_slice import LUNGS, NEAREST, ball, body, crop, edge, gray  # noqa: E402

SIZE = (720, 450)
KEYS = ["dataset", "patient_id"]


class Volume:
    """A NIfTI file read slice by slice, turned as nib.as_closest_canonical would turn it."""
    def __init__(self, path):
        self.im = nib.load(path)
        axes = nib.io_orientation(self.im.affine)
        assert list(axes[:, 0]) == [0, 1, 2], path
        self.flip, self.n, self.sp = axes[:, 1], self.im.shape[2], tuple(float(v) for v in self.im.header.get_zooms()[:3])

    def slices(self, a, b):
        """Slices a to b (not included), as x, y, z."""
        if self.flip[2] < 0:
            a, b = self.n - b, self.n - a
        return np.asanyarray(self.im.dataobj[:, :, a:b])[::int(self.flip[0]), ::int(self.flip[1]), ::int(self.flip[2])]

    def at(self, z):
        return self.slices(z, z + 1)[:, :, 0].T


def one(job):
    scans, maps, cohort, pid, muscle_cm2, fat_cm2 = job
    note = OUT / f"{pid}.json"
    if note.exists():
        return pid, "already there"
    ct = Volume(Path(scans) / cohort / pid / "ct.nii.gz")
    total, tissue, vbody = (Volume(Path(maps) / cohort / pid / f"{n}.nii.gz") for n in ("total", "tissue", "vbody"))
    whole, sp = total.slices(0, total.n), ct.sp
    zs = np.where((whole == 40).any(axis=(0, 1)))[0]                      # T4 is label 40
    z = int(zs[len(zs) // 2])
    sl, ti, to = ct.at(z), tissue.at(z), whole[:, :, z].T
    muscle, fat = (ti == 3) & (sl >= -29) & (sl <= 150), (ti == 1) & (sl >= -190) & (sl <= -30)
    cm2 = sp[0] * sp[1] / 100
    if abs(muscle.sum() * cm2 - muscle_cm2) > .01 or abs(fat.sum() * cm2 - fat_cm2) > .01:
        return pid, f"DIFFERENT: muscle {muscle.sum() * cm2:.2f} / {muscle_cm2:.2f}, fat {fat.sum() * cm2:.2f} / {fat_cm2:.2f}"
    core = ndimage.binary_erosion((to == 40) & (vbody.at(z) == 1), ball(2, (sp[1], sp[0], sp[2]), inplane_only=True)[:, :, 0])
    lungs, near = np.isin(to, LUNGS), np.zeros(sl.shape, bool)
    gtv = Path(scans) / cohort / pid / "masks/gtv.nii.gz"
    if gtv.exists():                                                      # tumor and 5 mm around it are not measured
        b = ball(5, sp)
        k = b.shape[2] // 2
        g = Volume(gtv).slices(max(0, z - k), min(ct.n, z + k + 1)) > 0
        near = ndimage.binary_dilation(g, b)[:, :, z - max(0, z - k)].T
    x0, x1, y0, y1 = body(sl)
    mm = max((x1 - x0) * 1.04 * sp[0], (y1 - y0) * 1.05 * sp[1] * SIZE[0] / SIZE[1])
    where = ((x0 + x1) / 2, (y0 + y1) / 2), mm, sp[:2], SIZE
    found = np.zeros(SIZE[::-1], np.uint8)
    for bit, m in ((1, muscle), (2, fat), (4, core), (8, lungs & ~near & (sl < -950))):
        found[crop(m.astype(np.uint8) * 255, *where, NEAREST) > 127] |= bit
    found[edge(lungs, where, 1)] |= 8
    Image.fromarray(gray(sl, -200, 250, *where).astype(np.uint8)).convert("L").save(OUT / f"{pid}.webp", quality=76, method=6)
    im = Image.fromarray(found, "P")
    im.putpalette([v for i in range(16) for v in (i * 16,) * 3])
    im.save(OUT / f"{pid}.png", bits=4, optimize=True)
    note.write_text(json.dumps(round(float(mm), 1)))
    return pid, "ok"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scans"), ap.add_argument("maps"), ap.add_argument("--only", nargs="*"), ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    d = pd.read_csv(ROOT / "data/primary_analysis_sets.csv").merge(pd.read_csv(ROOT / "data/ct_measurements_all.csv"), on=KEYS)
    d = d[d.primary_analysis_set & (d.patient_id.isin(a.only) if a.only else True)]
    jobs = [(a.scans, a.maps, r.dataset, r.patient_id, r.t4_smm_cm2, r.t4_sat_cm2) for r in d.itertuples()]
    with ProcessPoolExecutor(a.workers) as pool:
        for i, (pid, said) in enumerate(pool.map(one, jobs), 1):
            if said not in ("ok", "already there") or i % 50 == 0 or a.only:
                print(i, pid, said, flush=True)
    notes = sorted(OUT.glob("*-*.json"))
    if not a.only and len(notes) == len(jobs):
        (OUT / "index.json").write_text(json.dumps({n.stem: json.loads(n.read_text()) for n in notes}, separators=(",", ":")) + "\n")
        for n in notes:
            n.unlink()
        print("index written:", len(notes))


if __name__ == "__main__":
    main()
