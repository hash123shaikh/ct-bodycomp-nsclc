#!/usr/bin/env python3
"""Freeze the final Lung1 development model for external validation (ACRIN, Radiogenomics).

Writes projects/host_biomarkers/model/lung1_frozen_<date>.json (read-only) containing everything needed to apply
the model without refitting: analysis-set rule, marker definitions, Lung1 means/SDs, M2 coefficients
(host-score weights) and the secondary coronary-calcium model, plus SHA-256 hashes of the code and inputs.
External cohorts must use ONLY this file (validate_external.py).  Usage: python -I freeze_model.py
"""
import datetime, hashlib, json, os, platform, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lifelines  # noqa: E402
from analyze import HOST, CAC, RES, INCLUDE_ARMS, collect, prep, clinical_design, fit  # noqa: E402

CODE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = "/mnt/data2/projects/host_biomarkers/model"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    assert not INCLUDE_ARMS, "freeze the primary model (arms-down excluded): unset HB_INCLUDE_ARMS_DOWN"
    df = prep(collect())
    L = df[(df.dataset == "lung1") & df.os_days.notna() & df.log_gtv.notna()].dropna(subset=list(HOST))
    L = L[~L.arms_down_t4].reset_index(drop=True)
    mu, sd = L[list(HOST)].mean(), L[list(HOST)].std()
    Z = (L[list(HOST)] - mu) / sd
    X2 = pd.concat([clinical_design(L, "lung1").assign(log_gtv=L["log_gtv"], contrast=L["contrast_f"]), Z], axis=1)
    m2 = fit(X2, L)
    s = m2.summary

    U = L[(~L.contrast.astype(bool)) & L[CAC].notna()].reset_index(drop=True)
    cmu, csd = float(U[CAC].mean()), float(U[CAC].std())
    Xu = clinical_design(U, "lung1").assign(log_gtv=U["log_gtv"], cac=(U[CAC] - cmu) / csd)
    mc = fit(Xu, U).summary.loc["cac"]

    today = datetime.date.today().isoformat()
    model = {
        "name": "Lung1 host-biomarker model (M2), frozen for external validation",
        "frozen_on": today,
        "development_cohort": {"dataset": "NSCLC-Radiomics (Lung1)", "n": int(len(L)), "deaths": int(L.os_event.sum())},
        "analysis_set_rule": ("Lung1 patients with OS, tumour volume and all 5 host markers; arms-down scans excluded "
                              "(humerus > 0.5 cm2 on the T4 mid-slice, arm_position.py). Apply the same exclusion "
                              "to every external cohort."),
        "host_markers": {k: {"label": v, "lung1_mean": float(mu[k]), "lung1_sd": float(sd[k]),
                             "weight_log_hr_per_sd": float(m2.params_[k]),
                             "hr_per_sd": float(s.loc[k, "exp(coef)"]),
                             "hr_95ci": [float(s.loc[k, "exp(coef) lower 95%"]), float(s.loc[k, "exp(coef) upper 95%"])]}
                         for k, v in HOST.items()},
        "marker_definitions": {
            "emphysema_laa950_log": "log(1 + % lung voxels < -950 HU), lungs minus tumour + 5 mm (extract.py)",
            "t4_smm_cm2": "tissue_types skeletal muscle, -29..150 HU, T4 mid-slice, cm2",
            "t4_smm_hu": "mean HU of that muscle mask",
            "t4_sat_cm2": "tissue_types subcutaneous fat, -190..-30 HU, T4 mid-slice, cm2",
            "bone_hu_thoracic_mean": "mean over T1-T12 (not truncated) of median HU of eroded vertebral-body core"},
        "host_score": ("sum over markers of weight * (value - lung1_mean) / lung1_sd; higher = higher hazard. "
                       "Validate as one covariate added to the cohort's own clinical model (+ contrast flag)."),
        "m2_all_coefficients_log_hr": {k: float(v) for k, v in m2.params_.items()},
        "secondary_coronary_calcium": {
            "variable": "log(1 + coronary Agatston), unenhanced scans only",
            "lung1_mean": cmu, "lung1_sd": csd, "n": int(len(U)), "deaths": int(U.os_event.sum()),
            "hr_per_sd": float(mc["exp(coef)"]),
            "hr_95ci": [float(mc["exp(coef) lower 95%"]), float(mc["exp(coef) upper 95%"])],
            "categories_agatston": ["0", "1-100", "101-400", ">400"]},
        "provenance": {
            "code_sha256": {f: sha(os.path.join(CODE, f)) for f in
                            ["extract.py", "analyze.py", "arm_position.py", "freeze_model.py"]},
            "input_sha256": {"features_all.csv": sha(os.path.join(RES, "features_all.csv")),
                             "arm_position.csv": sha(os.path.join(RES, "arm_position.csv")),
                             "clinical_harmonized.csv": sha("/mnt/data2/NSCLC_ready/clinical_harmonized.csv")},
            "python": platform.python_version(), "lifelines": lifelines.__version__, "pandas": pd.__version__,
            "numpy": np.__version__, "cox_penalizer": 0.01},
    }
    os.makedirs(MODEL_DIR, exist_ok=True)
    out = os.path.join(MODEL_DIR, f"lung1_frozen_{today}.json")
    if os.path.exists(out):
        sys.exit(f"{out} exists; a frozen model is never overwritten")
    json.dump(model, open(out, "w"), indent=1)
    os.chmod(out, 0o444)
    print(out, "sha256", sha(out))
    for k, v in model["host_markers"].items():
        print(f"  {k:24s} HR/SD {v['hr_per_sd']:.3f}  weight {v['weight_log_hr_per_sd']:+.4f}")


if __name__ == "__main__":
    main()
