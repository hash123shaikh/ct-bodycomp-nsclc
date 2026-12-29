"""Write web/data/study.json: the fixed model, the measurements of the 780 patients and the reported results.

Reads only files of this repository. Outcomes are not in it: only the summary results of the reports.
Run:  python scripts/5_website/export_web.py
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from ctbodycomp import load_model  # noqa: E402

KEYS = ["dataset", "patient_id"]
RAW = {"emphysema_laa950_log": "laa950_pct"}        # the page shows %, the model uses log(1 + %)
SHORT = {"emphysema_laa950_log": "emphysema", "t4_smm_cm2": "muscle_area", "t4_smm_hu": "muscle_hu",
         "t4_sat_cm2": "fat", "bone_hu_thoracic_mean": "bone"}
NUM = r"(-?[\d.]+)"


def cells(text, start):
    line = next(ln for ln in text.splitlines() if ln.startswith("| " + start))
    return [c.strip() for c in line.strip("|").split("|")]


def interval(s):
    return [float(v) for v in re.match(rf"{NUM} \({NUM}-{NUM}\)", s).groups()]


def results(cohort, labels):
    """The prespecified test and the single measurements, from the report of one external cohort."""
    text = (ROOT / f"results/validation_{cohort}.md").read_text()
    p = cells(text, "PRIMARY")
    return {"n": int(p[1]), "deaths": int(p[2]), "score": interval(p[3]), "per_sd": float(p[4]), "p": float(p[5]),
            "c_before": float(p[6]), "c_after": float(p[7]),
            "markers": {SHORT[k]: interval(cells(text, label)[2]) for k, label in labels.items()}}


def export():
    m = load_model()
    hm = m["host_markers"]
    labels = {k: v["label"] for k, v in hm.items()}
    d = pd.read_csv(ROOT / "data/primary_analysis_sets.csv")
    d = d[d.primary_analysis_set].merge(pd.read_csv(ROOT / "data/ct_measurements_all.csv"), on=KEYS, validate="1:1")
    d = d.sort_values(KEYS)
    fields = [RAW.get(k, k) for k in hm]
    return {
        "model": [{"name": SHORT[k], "mean": v["lung1_mean"], "sd": v["lung1_sd"], "weight": v["weight_log_hr_per_sd"],
                   "log": k in RAW} for k, v in hm.items()],
        "lung1": {"n": m["development_cohort"]["n"], "deaths": m["development_cohort"]["deaths"],
                  "markers": {SHORT[k]: [v["hr_per_sd"], *v["hr_95ci"]] for k, v in hm.items()}},
        "tests": {c: results(c, labels) for c in ("radiogenomics", "acrin")},
        # one row per patient: cohort, TCIA ID, five measurements, contrast dye, body cut off at the image edge
        "patients": [[r.dataset, r.patient_id, *(round(getattr(r, f), 5) for f in fields), int(r.contrast),
                      int(r.t4_body_touches_fov)] for r in d.itertuples()],
    }


if __name__ == "__main__":
    out = ROOT / "web/data/study.json"
    out.write_text(json.dumps(export(), separators=(",", ":")) + "\n")
    print(out, out.stat().st_size)
