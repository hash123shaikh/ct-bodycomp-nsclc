#!/usr/bin/env python3
"""Survival analysis for the host-biomarker study (pre-specified in PROTOCOL.md).

Lung1 (development):
  M0 clinical      : age, sex, stage, histology
  M1 = M0 + log tumour volume + contrast flag
  M2 = M1 + host markers (primary set, all-scan markers)
  (2026-12-23 correction: contrast was previously in M2 only, which mixed it into the M2-vs-M1 test)
Primary analysis set excludes arms-down scans (humerus on the T4 slice; results/arm_position.csv), all cohorts.
  Set HB_INCLUDE_ARMS_DOWN=1 to include them (sensitivity analysis).
  -> HR per SD, LR test M2 vs M1, Harrell C (apparent + bootstrap optimism-corrected)
  Secondary: coronary calcium in unenhanced scans only.
Radiogenomics (external): host score with FROZEN Lung1 weights/standardisation,
  tested on top of the cohort's own clinical model (age, sex, pT, pN).

Usage: python -I analyze.py [--boot 200]
"""
import argparse, glob, json, os, warnings
import numpy as np, pandas as pd
from lifelines import CoxPHFitter
from lifelines.utils import concordance_index
from scipy import stats

warnings.filterwarnings("ignore")
READY = "/mnt/data2/NSCLC_ready"
PRJ = "/mnt/data2/projects/host_biomarkers"
RES = os.path.join(PRJ, "results")

# Primary host markers (pre-specified; available on unenhanced AND enhanced scans)
HOST = {
    "emphysema_laa950_log": "Emphysema, log(1+%LAA-950)",
    "t4_smm_cm2": "Skeletal muscle area at T4 (cm²)",
    "t4_smm_hu": "Skeletal muscle density at T4 (HU)",
    "t4_sat_cm2": "Subcutaneous fat area at T4 (cm²)",
    "bone_hu_thoracic_mean": "Thoracic vertebral bone density (HU)",
}
INCLUDE_ARMS = bool(os.environ.get("HB_INCLUDE_ARMS_DOWN"))
CAC = "cac_log"   # log(1+coronary Agatston), unenhanced only


def collect():
    rows = []
    for p in glob.glob(os.path.join(PRJ, "segs", "*", "*", "features.json")):
        d = json.load(open(p))
        d.pop("vertebrae_present", None); d.pop("spacing", None)
        rows.append(d)
    f = pd.DataFrame(rows)
    f.to_csv(os.path.join(RES, "features_all.csv"), index=False)
    return f


def prep(f):
    c = pd.read_csv(os.path.join(READY, "clinical_harmonized.csv"))
    i = pd.read_csv(os.path.join(READY, "image_index.csv"))[["dataset", "patient_id", "gtv_volume_ml"]]
    df = c.merge(i, on=["dataset", "patient_id"], how="left").merge(f, on=["dataset", "patient_id"], how="inner")
    df["emphysema_laa950_log"] = np.log1p(df["laa950_pct"])
    df["cac_log"] = np.log1p(df.get("cac_coronary_agatston"))
    df["log_gtv"] = np.log(df["gtv_volume_ml"])
    df["male"] = (df["sex"] == "male").astype(float)
    df["contrast_f"] = df["contrast"].astype(float)
    arm = pd.read_csv(os.path.join(RES, "arm_position.csv"))[["dataset", "patient_id", "arms_down_t4"]]
    df = df.merge(arm, on=["dataset", "patient_id"], how="left")
    df["arms_down_t4"] = df["arms_down_t4"].fillna(False).astype(bool)
    return df


def clinical_design(df, cohort):
    X = pd.DataFrame(index=df.index)
    X["age"] = df["age"].fillna(df["age"].median())
    X["age_missing"] = df["age"].isna().astype(float)
    X["male"] = df["male"]
    if cohort == "lung1":
        st = df["overall_stage"].fillna("IIIb")
        X["stage_IIIa"] = (st == "IIIa").astype(float)
        X["stage_IIIb"] = (st == "IIIb").astype(float)
        X["stage_I_II"] = 0.0  # reference
        X = X.drop(columns="stage_I_II")
        h = df["histology"].fillna("missing")
        for k in ["adenocarcinoma", "large_cell", "nos_other", "missing"]:
            X[f"hist_{k}"] = (h == k).astype(float)
    else:
        t = df["t_stage"].fillna("NA").str[:2]
        X["pT2"] = (t == "T2").astype(float)
        X["pT3_4"] = t.isin(["T3", "T4"]).astype(float)
        X["pN_pos"] = df["n_stage"].isin(["N1", "N2"]).astype(float)
        X["stage_missing"] = (df["t_stage"].isna()).astype(float)
    X = X.loc[:, X.std() > 0]
    return X


def fit(X, df, pen=0.01):
    d = X.copy(); d["T"] = df["os_days"].values; d["E"] = df["os_event"].values
    m = CoxPHFitter(penalizer=pen).fit(d, "T", "E")
    return m


def cidx(m, X, df):
    return concordance_index(df["os_days"], -m.predict_partial_hazard(X), df["os_event"])


def boot_optimism(X, df, B, seed=0):
    rng = np.random.default_rng(seed); opt = []
    for _ in range(B):
        idx = rng.integers(0, len(df), len(df))
        Xb, db = X.iloc[idx].reset_index(drop=True), df.iloc[idx].reset_index(drop=True)
        Xb = Xb.loc[:, Xb.std() > 0]
        try:
            m = fit(Xb, db)
        except Exception:
            continue
        opt.append(cidx(m, Xb, db) - cidx(m, X[Xb.columns], df))
    return float(np.mean(opt))


def lr_test(m_small, m_big):
    lr = 2 * (m_big.log_likelihood_ - m_small.log_likelihood_)
    k = len(m_big.params_) - len(m_small.params_)
    return lr, k, stats.chi2.sf(lr, k)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--boot", type=int, default=200)
    a = ap.parse_args()
    os.makedirs(RES, exist_ok=True)
    df = prep(collect())
    out = []
    L = df[(df.dataset == "lung1") & df.os_days.notna() & df.log_gtv.notna()].copy()
    L = L.dropna(subset=list(HOST))
    n_arms = int(L.arms_down_t4.sum())
    if not INCLUDE_ARMS:
        L = L[~L.arms_down_t4]
    L = L.reset_index(drop=True)
    mu, sd = L[list(HOST)].mean(), L[list(HOST)].std()
    Z = (L[list(HOST)] - mu) / sd
    Xc = clinical_design(L, "lung1")
    X0 = Xc; X1 = Xc.assign(log_gtv=L["log_gtv"], contrast=L["contrast_f"]); X2 = pd.concat([X1, Z], axis=1)
    m0, m1, m2 = fit(X0, L), fit(X1, L), fit(X2, L)
    out.append(f"# Lung1 development  n={len(L)}  events={int(L.os_event.sum())}  "
               f"(of {int((df.dataset=='lung1').sum())} segmented; arms-down scans "
               f"{'included' if INCLUDE_ARMS else 'excluded'}: {n_arms})\n")
    out.append("| Model | Apparent C | Optimism-corrected C |\n|---|---|---|")
    for name, m, X in [("M0 clinical", m0, X0), ("M1 + tumour volume + contrast", m1, X1), ("M2 + host markers", m2, X2)]:
        ca = cidx(m, X, L); oc = ca - boot_optimism(X, L, a.boot)
        out.append(f"| {name} | {ca:.3f} | {oc:.3f} |")
    lr, k, p = lr_test(m1, m2)
    out.append(f"\nLR test M2 vs M1 (host markers only): chi2={lr:.1f}, df={k}, p={p:.2g}\n")
    out.append("Host markers in M2 (HR per 1 SD, adjusted for clinical + tumour volume + contrast):\n")
    out.append("| Marker | HR | 95% CI | p |\n|---|---|---|---|")
    s = m2.summary
    for k_, lab in HOST.items():
        r = s.loc[k_]
        out.append(f"| {lab} | {r['exp(coef)']:.2f} | {r['exp(coef) lower 95%']:.2f}-{r['exp(coef) upper 95%']:.2f} | {r['p']:.2g} |")
    m2.summary.to_csv(os.path.join(RES, "lung1_M2_summary.csv"))

    # Secondary: coronary calcium, unenhanced Lung1 scans
    U = L[(~L.contrast.astype(bool)) & L[CAC].notna()].reset_index(drop=True)
    if len(U) > 40:
        Xu = clinical_design(U, "lung1").assign(log_gtv=U["log_gtv"])
        zc = (U[CAC] - U[CAC].mean()) / U[CAC].std()
        mu_ = fit(Xu.assign(cac=zc), U); r = mu_.summary.loc["cac"]
        out.append(f"\nSecondary — coronary calcium (unenhanced only, n={len(U)}, events={int(U.os_event.sum())}): "
                   f"HR per SD {r['exp(coef)']:.2f} ({r['exp(coef) lower 95%']:.2f}-{r['exp(coef) upper 95%']:.2f}), p={r['p']:.2g}")
        cats = pd.cut(U["cac_coronary_agatston"], [-1, 0, 100, 400, 1e9], labels=["0", "1-100", "101-400", ">400"])
        out.append(f"  CAC categories: {cats.value_counts().sort_index().to_dict()}")

    # Frozen host score -> Radiogenomics
    hw = m2.params_[list(HOST)]
    R = df[(df.dataset == "radiogenomics") & df.os_days.notna()].dropna(subset=list(HOST))
    if not INCLUDE_ARMS:
        R = R[~R.arms_down_t4]
    R = R.reset_index(drop=True)
    if len(R) > 30:
        R["host_score"] = (((R[list(HOST)] - mu) / sd) * hw).sum(axis=1)
        Xr = clinical_design(R, "rg")
        Xr["contrast"] = R["contrast_f"]
        r0 = fit(Xr, R); r1 = fit(Xr.assign(host_score=R["host_score"]), R)
        lr, k, p = lr_test(r0, r1); rr = r1.summary.loc["host_score"]
        out.append(f"\n# Radiogenomics external validation  n={len(R)}  events={int(R.os_event.sum())}")
        out.append(f"Host score (frozen Lung1 weights) HR per unit {rr['exp(coef)']:.2f} "
                   f"({rr['exp(coef) lower 95%']:.2f}-{rr['exp(coef) upper 95%']:.2f}), p={rr['p']:.2g}")
        out.append(f"C clinical {cidx(r0, Xr, R):.3f} -> +host score {cidx(r1, Xr.assign(host_score=R['host_score']), R):.3f}; "
                   f"LR p={p:.2g}")
        out.append(f"Host score alone C = {concordance_index(R.os_days, -R.host_score, R.os_event):.3f}")
    txt = "\n".join(out)
    open(os.path.join(RES, "results.md"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
