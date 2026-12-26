"""Command line: ``ctbodycomp measure`` and ``ctbodycomp score``."""
from __future__ import annotations

import argparse
import json
import sys

import pandas as pd


def _measure(a):
    from .measure import measure, segment
    if a.segment:
        segment(a.ct, a.seg_dir, device=a.device)
    f = measure(a.ct, a.seg_dir, gtv_path=a.gtv, contrast_tag=a.contrast_tag)
    f.pop("vertebrae_present", None)
    text = json.dumps(f, indent=1)
    if a.out:
        with open(a.out, "w") as fh:
            fh.write(text)
    else:
        print(text)


def _score(a):
    from .model import score, MARKERS
    df = pd.read_csv(a.table)
    out = score(df, drop_arms_down=not a.keep_arms_down)
    cols = [c for c in ["dataset", "patient_id"] if c in out] + list(MARKERS) + ["score", "score_usable"]
    out[cols].to_csv(a.out or sys.stdout, index=False)
    n = int(out.score_usable.sum())
    print(f"scored {n} of {len(out)} rows (others: a marker missing or arms down at T4)", file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ctbodycomp", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure", help="measure the CT markers for one CT (NIfTI)")
    m.add_argument("ct", help="CT in HU, NIfTI")
    m.add_argument("seg_dir", help="folder with (or for) the TotalSegmentator label maps")
    m.add_argument("--segment", action="store_true", help="run TotalSegmentator first")
    m.add_argument("--device", default="gpu")
    m.add_argument("--gtv", help="optional tumour mask (NIfTI, same grid)")
    m.add_argument("--contrast-tag", action="store_true", help="DICOM header records contrast")
    m.add_argument("--out", help="write JSON here (default: stdout)")
    m.set_defaults(fn=_measure)
    s = sub.add_parser("score", help="apply the fixed Lung1 model to a CSV of measurements")
    s.add_argument("table", help="CSV with laa950_pct (or emphysema_laa950_log), t4_smm_cm2, t4_smm_hu, "
                                 "t4_sat_cm2, bone_hu_thoracic_mean, optional arms_down_t4")
    s.add_argument("--keep-arms-down", action="store_true")
    s.add_argument("--out", help="write CSV here (default: stdout)")
    s.set_defaults(fn=_score)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
