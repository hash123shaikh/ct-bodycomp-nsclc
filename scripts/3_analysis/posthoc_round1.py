#!/usr/bin/env python3
"""POST HOC analyses requested in manuscript review round 1 (PROTOCOL.md, 2026-12-25 entry).

These analyses were NOT pre-specified. They were requested by simulated peer reviewers (docs/reviews/round1/) after
all locked results were known. The frozen model, the locked validation script and all locked results are unchanged;
nothing here is a validation result.

Reads only:  segs/*/*/features.json (read directly; analyze.collect() is NOT called because it rewrites
             results/features_all.csv), results/arm_position.csv, NSCLC_ready/clinical_harmonized.csv,
             NSCLC_ready/image_index.csv, model/lung1_frozen_2026-12-23.json, manuscript/forest_data.csv.
Reuses (imported, all side-effect free; checked 2026-12-25):
  analyze.py            prep, clinical_design, fit (penalizer 0.01), lr_test, cidx, HOST
  model/validate_external_locked_2026-12-23.py   clinical_acrin, cohort_frame, add_score, design, primary
                        (module global MODEL is set from the frozen JSON after its hash is checked)
  pooled.py             build, cox, lr, joint (stratified pooled model)
Writes only: results/posthoc_round1.md, results/posthoc_round1.json, results/acquisition_by_cohort.csv

Sections: A acquisition descriptives; B missing data and coding; C arms-down excluded vs included;
D validation extras (adjusted slope, C of frozen score, within-cohort z, power); E Lung1 PH/linearity/slope;
F per-marker heterogeneity; G post hoc sensitivity of the frozen-score validation; H Lung1 LR-test history.
Usage: python -I posthoc_round1.py [--boot 200]      Seed fixed (2026).
"""
import argparse, glob, hashlib, importlib.util, json, os, re, sys, warnings
import numpy as np, pandas as pd
from scipy import stats, optimize
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import logrank_test, proportional_hazard_test
from lifelines.utils import concordance_index

warnings.filterwarnings("ignore")
CODE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CODE)
import analyze as AN  # noqa: E402
from analyze import HOST, prep, clinical_design, fit, lr_test, cidx  # noqa: E402
import pooled as PO  # noqa: E402

PRJ = "/mnt/data2/projects/host_biomarkers"
RES = f"{PRJ}/results"
READY = "/mnt/data2/NSCLC_ready"
MODEL_PATH = f"{PRJ}/model/lung1_frozen_2026-12-23.json"
LOCKED_PATH = f"{PRJ}/model/validate_external_locked_2026-12-23.py"
MODEL_SHA = "c2c03b41ec3b16b83572b773a47753d65075edc4f171f62b93a29112f4c34858"
LOCKED_SHA = "78c52b6f6066c635cbc438d1ebca23df8cb7d2a43cd9a77e0e9856258b09608c"
SEED = 2026
MK = list(HOST)
COH = ["lung1", "radiogenomics", "acrin"]
NAME = {"lung1": "Lung1", "radiogenomics": "Radiogenomics", "acrin": "ACRIN", "lung3": "Lung3"}
SHORT = {"emphysema_laa950_log": "Emphysema", "t4_smm_cm2": "T4 muscle area", "t4_smm_hu": "T4 muscle attenuation",
         "t4_sat_cm2": "T4 subcutaneous fat", "bone_hu_thoracic_mean": "Thoracic bone attenuation"}
Z975 = stats.norm.ppf(0.975)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


# ------------------------------------------------------------------ loading (read only)
def features_readonly():
    """Same rows as analyze.collect() but without writing results/features_all.csv (cf. tex_numbers.py)."""
    rows = []
    for p in sorted(glob.glob(f"{PRJ}/segs/*/*/features.json")):
        d = json.load(open(p))
        d.pop("vertebrae_present", None); d.pop("spacing", None)
        rows.append(d)
    return pd.DataFrame(rows)


def load_locked():
    assert sha(MODEL_PATH) == MODEL_SHA, "frozen model hash mismatch"
    assert sha(LOCKED_PATH) == LOCKED_SHA, "locked script hash mismatch"
    spec = importlib.util.spec_from_file_location("locked_validate", LOCKED_PATH)
    V = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(V)           # module level only defines functions (no I/O)
    V.MODEL = json.load(open(MODEL_PATH))
    return V


# kernel class: rule written for this post hoc table (applied identically to all cohorts, kernel string only)
SHARP_RE = re.compile(r"LUNG|BONE|SHARP|DETAIL|EDGE|HIGH|^[BI][5-9]\d|^FC[58]\d|^Y[B-D]$|^[DL]$|BL57|BR[56]", re.I)
MEDIUM_RE = re.compile(r"^[BI]4\d", re.I)


def kernel_class(k):
    if not isinstance(k, str) or not k.strip():
        return "unknown"
    k = k.strip().split("|")[0]
    if SHARP_RE.search(k):
        return "sharp"
    if MEDIUM_RE.search(k):
        return "medium"
    return "soft"


def load_all():
    f = features_readonly()
    df = prep(f)                                 # analyze.prep: reads clinical, image_index, arm_position only
    idx = pd.read_csv(f"{READY}/image_index.csv", low_memory=False)
    acq = idx[["dataset", "patient_id", "slice_thickness", "spacing_z", "kernel", "manufacturer", "model", "kvp",
               "ct_kind", "kernel_class", "qc_note", "contrast_agent"]].rename(
        columns={"kernel_class": "kernel_class_acrin_rule", "contrast_agent": "contrast_tag_text"})
    acq["kclass"] = acq.kernel.map(kernel_class)
    df = df.merge(acq, on=["dataset", "patient_id"], how="left")
    seg = f.merge(acq, on=["dataset", "patient_id"], how="left")      # all segmented patients (incl. Lung3)
    arm = pd.read_csv(f"{RES}/arm_position.csv")[["dataset", "patient_id", "arms_down_t4"]]
    seg = seg.merge(arm, on=["dataset", "patient_id"], how="left")
    seg["arms_down_t4"] = seg["arms_down_t4"].fillna(False).astype(bool)
    return df, seg


# ------------------------------------------------------------------ analysis sets (same rules as the locked code)
def lung1_dev(df, include_arms=False):
    """analyze.py main() lines 'L = df[(df.dataset == "lung1") & os_days.notna() & log_gtv.notna()]' + markers."""
    L = df[(df.dataset == "lung1") & df.os_days.notna() & df.log_gtv.notna()].dropna(subset=MK)
    if not include_arms:
        L = L[~L.arms_down_t4]
    return L.reset_index(drop=True)


def ext_set(V, df, cohort, include_arms=False):
    """Locked cohort_frame + add_score + the outcome filter at the top of locked primary()."""
    c, _, _ = V.cohort_frame(df, cohort, include_arms)
    c = V.add_score(c)
    return c[c.os_days.notna() & c.os_event.notna() & (c.os_days > 0)].reset_index(drop=True)


def lung1_design(L, contrast_in_m1=True):
    Xc = clinical_design(L, "lung1")
    X1 = Xc.assign(log_gtv=L["log_gtv"])
    if contrast_in_m1:
        X1 = X1.assign(contrast=L["contrast_f"])
    Z = (L[MK] - L[MK].mean()) / L[MK].std()
    return Xc, X1, pd.concat([X1, Z], axis=1)


# ------------------------------------------------------------------ small helpers
def med_iqr(s, d=1):
    s = pd.to_numeric(s, errors="coerce").dropna()
    if not len(s):
        return "NA"
    q = s.quantile([0.25, 0.5, 0.75])
    return f"{q[0.5]:.{d}f} ({q[0.25]:.{d}f} to {q[0.75]:.{d}f})"


def km_median(t, e):
    return float(KaplanMeierFitter().fit(t, e).median_survival_time_)


def mos(x):
    return "not reached" if not np.isfinite(x) else f"{x:.0f}"


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


def coef_row(m, k):
    s = m.summary.loc[k]
    return dict(coef=float(s["coef"]), lo=float(s["coef lower 95%"]), hi=float(s["coef upper 95%"]),
                se=float(s["se(coef)"]), hr=float(s["exp(coef)"]), hr_lo=float(s["exp(coef) lower 95%"]),
                hr_hi=float(s["exp(coef) upper 95%"]), p=float(s["p"]))


def md_table(header, rows):
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + \
           ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]


def g(x, d=2):
    return "NA" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{d}f}"


def pg(p):
    return "NA" if p is None or not np.isfinite(p) else (f"{p:.2g}" if p >= 0.001 else f"{p:.1e}")


# ------------------------------------------------------------------ Breslow Cox with an offset (lifelines has none)
def cox_offset(X, T, E, offset):
    """Unpenalised Breslow partial likelihood with fixed offset; returns beta, loglik."""
    X = np.asarray(X, float); T = np.asarray(T, float); E = np.asarray(E, float); off = np.asarray(offset, float)
    o = np.argsort(-T, kind="mergesort"); X, T, E, off = X[o], T[o], E[o], off[o]
    mu, sd = X.mean(0), X.std(0); sd[sd == 0] = 1; Xs = (X - mu) / sd
    # risk set for subject i = all j with T_j >= T_i; with ties use the last index of the tie block
    last = np.searchsorted(-T, -T, side="right") - 1

    def nll(b):
        eta = Xs @ b + off
        m = eta.max(); w = np.exp(eta - m)
        cw = np.cumsum(w); cwx = np.cumsum(w[:, None] * Xs, 0)
        S0, S1 = cw[last], cwx[last]
        ll = np.sum(E * (eta - m - np.log(S0)))
        gr = np.sum(E[:, None] * (Xs - S1 / S0[:, None]), 0)
        return -ll, -gr
    r = optimize.minimize(nll, np.zeros(X.shape[1]), jac=True, method="BFGS", options={"gtol": 1e-8, "maxiter": 2000})
    return r.x / sd, -r.fun - 0.0, (mu, sd)


# ======================================================================== A. acquisition
def section_A(df, seg, V, sets):
    rows, out = [], []
    defs = []
    for coh in ["lung1", "radiogenomics", "acrin", "lung3"]:
        defs.append((coh, "all segmented", seg[seg.dataset == coh]))
        if coh in sets:
            defs.append((coh, "primary analysis set", sets[coh]))
    for coh, setname, d in defs:
        n = len(d)
        st = pd.to_numeric(d.slice_thickness, errors="coerce")
        kc = d.kclass.value_counts()
        kv = pd.to_numeric(d.kvp, errors="coerce")
        fov = d.t4_body_touches_fov.dropna().astype(bool) if "t4_body_touches_fov" in d else pd.Series(dtype=bool)
        r = dict(cohort=NAME[coh], analysis_set=setname, n=n,
                 slice_thickness_median=float(st.median()), slice_thickness_q1=float(st.quantile(.25)),
                 slice_thickness_q3=float(st.quantile(.75)), slice_thickness_min=float(st.min()),
                 slice_thickness_max=float(st.max()),
                 kernel_soft=int(kc.get("soft", 0)), kernel_medium=int(kc.get("medium", 0)),
                 kernel_sharp=int(kc.get("sharp", 0)), kernel_unknown=int(kc.get("unknown", 0)),
                 pct_sharp_of_known=pct(kc.get("sharp", 0), n - kc.get("unknown", 0)),
                 pct_medium_or_sharp_of_known=pct(kc.get("sharp", 0) + kc.get("medium", 0), n - kc.get("unknown", 0)),
                 kvp_median=float(kv.median()) if kv.notna().any() else np.nan, kvp_missing=int(kv.isna().sum()),
                 kvp_100=int((kv == 100).sum()), kvp_120=int((kv == 120).sum()), kvp_130=int((kv == 130).sum()),
                 kvp_135=int((kv == 135).sum()), kvp_140=int((kv == 140).sum()),
                 contrast_n=int(d.contrast.astype(bool).sum()), contrast_pct=pct(d.contrast.astype(bool).sum(), n),
                 contrast_tag_n=int(d.contrast_tag.astype(bool).sum()),
                 manufacturer=" ; ".join(f"{k}: {v}" for k, v in d.manufacturer.fillna("missing").value_counts().items()),
                 petct_n=int((d.ct_kind == "PET/CT CT").sum()) if coh == "acrin" else np.nan,
                 diagnostic_n=int((d.ct_kind == "diagnostic CT").sum()) if coh == "acrin" else np.nan,
                 petct_pct=pct((d.ct_kind == "PET/CT CT").sum(), n) if coh == "acrin" else np.nan,
                 t4_assessed=int(len(fov)), fov_truncated_t4=int(fov.sum()), fov_truncated_t4_pct=pct(fov.sum(), len(fov)),
                 arms_down_n=int(d.arms_down_t4.sum()), arms_down_pct=pct(d.arms_down_t4.sum(), n),
                 lung_mean_hu_median=float(d.lung_mean_hu.median()), lung_mean_hu_q1=float(d.lung_mean_hu.quantile(.25)),
                 lung_mean_hu_q3=float(d.lung_mean_hu.quantile(.75)),
                 lung_vol_l_median=float(d.lung_vol_ml.median() / 1000), lung_vol_l_q1=float(d.lung_vol_ml.quantile(.25) / 1000),
                 lung_vol_l_q3=float(d.lung_vol_ml.quantile(.75) / 1000), lung_vol_missing=int(d.lung_vol_ml.isna().sum()),
                 laa950_median=float(d.laa950_pct.median()))
        rows.append(r)
    acq = pd.DataFrame(rows)
    acq.to_csv(f"{RES}/acquisition_by_cohort.csv", index=False, float_format="%.4g")

    a_ = seg[seg.dataset == "acrin"]
    xt = pd.crosstab(a_.kclass, a_.kernel_class_acrin_rule.fillna("NA"))
    XT_ACRIN = "; ".join(f"{i}: " + ", ".join(f"{c} {int(xt.loc[i, c])}" for c in xt.columns if xt.loc[i, c])
                         for i in xt.index)
    out += ["## A. Acquisition and image characteristics by cohort (descriptive, from DICOM headers and features.json)", "",
            "Sources: slice thickness, kernel, kVp, manufacturer, PET/CT vs diagnostic from NSCLC_ready/image_index.csv "
            "(DICOM headers of the selected series); contrast = the analysis flag (image-based aortic/heart blood "
            "> 100 HU OR DICOM contrast tag, extract.py); FOV truncation, lung attenuation and lung volume from "
            "segs/*/*/features.json; arms-down from results/arm_position.csv. Full table: results/acquisition_by_cohort.csv.", "",
            "**Kernel class rule (post hoc, kernel string only, same rule for every cohort):** sharp = LUNG, BONE, BONEPLUS, "
            "DETAIL/EDGE/HIGH/SHARP, Siemens B50–B99 and I50–I99, Toshiba FC5x/FC8x, Philips D, L, YB–YD; medium = Siemens "
            "B40–B49 / I40–I49; soft = everything else that is recorded (GE STANDARD/SOFT, Siemens B10–B39, Philips A/B/C, "
            "Toshiba FC0x/FC1x, 'PET AC'); unknown = kernel tag empty. The ACRIN selection script's own class "
            "(acrin_ct_candidates.py; kernel AND series description; B4x counted as soft) is kept in image_index.csv; "
            "cross-tabulation for ACRIN (this rule × selection-script class): " + XT_ACRIN + ".", "",
            "**FOV truncation at T4 (definition):** on the T4 mid-slice — the middle element (index ⌊k/2⌋) of the sorted "
            "list of the k axial slices that contain any TotalSegmentator T4-vertebra voxel, computed only when T4 does not "
            "touch the first or last slice of the scan, exactly as in extract.py — the scan is 'truncated' when any voxel "
            "labelled by the tissue_types model (subcutaneous fat, torso fat or skeletal muscle, any HU) lies in the first or "
            "last row or column of the image matrix (feature `t4_body_touches_fov`). Denominator = scans with T4 features.", "",
            "**Lung attenuation/volume:** mean HU and volume of the TotalSegmentator lung mask minus tumour + 5 mm where a "
            "tumour mask exists (Lung1, Radiogenomics); ACRIN has no tumour mask. Lung features are missing for scans "
            "with partial lungs (partial-lung rule; ACRIN-024, -248).", ""]
    hdr = ["Cohort", "Set", "n", "Slice thickness mm, median (IQR) [range]", "Kernel soft / medium / sharp / unknown",
           "% sharp (of known)", "kVp median; 100/120/130/140 (missing)", "Contrast n (%)", "PET/CT CT n (%)",
           "FOV truncated at T4 n/N (%)", "Arms down n (%)", "Mean lung HU, median (IQR)", "Lung volume L, median (IQR)",
           "%LAA−950 median"]
    tr = []
    for r in rows:
        tr.append([r["cohort"], r["analysis_set"], r["n"],
                   f"{r['slice_thickness_median']:.2f} ({r['slice_thickness_q1']:.2f}–{r['slice_thickness_q3']:.2f}) "
                   f"[{r['slice_thickness_min']:.2f}–{r['slice_thickness_max']:.2f}]",
                   f"{r['kernel_soft']} / {r['kernel_medium']} / {r['kernel_sharp']} / {r['kernel_unknown']}",
                   f"{r['pct_sharp_of_known']:.0f}%", f"{g(r['kvp_median'], 0)}; {r['kvp_100']}/{r['kvp_120']}/{r['kvp_130']}/"
                   f"{r['kvp_140']} ({r['kvp_missing']})", f"{r['contrast_n']} ({r['contrast_pct']:.0f}%)",
                   "—" if not np.isfinite(r["petct_pct"]) else f"{r['petct_n']} ({r['petct_pct']:.0f}%)",
                   f"{r['fov_truncated_t4']}/{r['t4_assessed']} ({r['fov_truncated_t4_pct']:.1f}%)",
                   f"{r['arms_down_n']} ({r['arms_down_pct']:.1f}%)",
                   f"{r['lung_mean_hu_median']:.0f} ({r['lung_mean_hu_q1']:.0f} to {r['lung_mean_hu_q3']:.0f})",
                   f"{r['lung_vol_l_median']:.2f} ({r['lung_vol_l_q1']:.2f}–{r['lung_vol_l_q3']:.2f})",
                   f"{r['laa950_median']:.2f}"])
    out += md_table(hdr, tr)
    out += ["", "kVp 135 (one ACRIN scan) is counted in the median only. Manufacturer (DICOM tag, as recorded):", ""]
    for r in rows:
        if r["analysis_set"] == "all segmented":
            out.append(f"- {r['cohort']}: {r['manufacturer']}")
    out += ["", "Unreliable header entries: Lung1 'CMS; Inc.' (97) and 'Plastimatch' (1) are radiotherapy-planning / "
            "conversion software, not scanners; for these 98 Lung1 series kernel and kVp are empty. '/ MIMvista' (ACRIN) "
            "marks a re-export. The Lung1 contrast tag is empty for most enhanced scans, hence the image-based contrast flag "
            "(contrast tag set: " + ", ".join(f"{r['cohort']} {r['contrast_tag_n']}" for r in rows
                                                if r['analysis_set'] == 'all segmented') + " scans).", ""]

    # kernel-wise observed list
    out += ["Observed kernel strings and assigned class (all segmented):", ""]
    for coh in ["lung1", "radiogenomics", "acrin", "lung3"]:
        d = seg[seg.dataset == coh]
        vc = d.groupby(d.kernel.fillna("(empty)")).kclass.agg(["first", "size"]).sort_values("size", ascending=False)
        out.append(f"- {NAME[coh]}: " + ", ".join(f"{k} {r['size']} ({r['first']})" for k, r in vc.iterrows()))
    out.append("")

    # markers by kernel class, truncation, contrast x kVp (descriptive; primary analysis sets)
    out += ["### A2. Marker values by acquisition factor (primary analysis sets; medians; descriptive)", ""]
    hdr = ["Cohort", "Group", "n", "%LAA−950", "Mean lung HU", "T4 muscle HU", "T4 muscle cm²", "T4 SAT cm²", "Bone HU"]
    tr = []
    for coh in COH:
        d = sets[coh]
        for lab, grp in [("kernel " + k, d[d.kclass == k]) for k in ["soft", "medium", "sharp", "unknown"]] + \
                        [("FOV truncated", d[d.t4_body_touches_fov.astype(bool)]),
                         ("FOV not truncated", d[~d.t4_body_touches_fov.astype(bool)])]:
            if len(grp):
                tr.append([NAME[coh], lab, len(grp), f"{grp.laa950_pct.median():.2f}", f"{grp.lung_mean_hu.median():.0f}",
                           f"{grp.t4_smm_hu.median():.1f}", f"{grp.t4_smm_cm2.median():.0f}", f"{grp.t4_sat_cm2.median():.0f}",
                           f"{grp.bone_hu_thoracic_mean.median():.0f}"])
    out += md_table(hdr, tr) + [""]
    hdr = ["Cohort", "Contrast", "kVp", "n", "T4 muscle HU", "Bone HU"]
    tr = []
    for coh in COH:
        d = sets[coh].copy()
        d["kv"] = pd.to_numeric(d.kvp, errors="coerce").fillna(-1).astype(int).astype(str).replace("-1", "missing")
        for (cn, kv), grp in d.groupby([d.contrast.astype(bool).map({True: "yes", False: "no"}), "kv"]):
            tr.append([NAME[coh], cn, kv, len(grp), f"{grp.t4_smm_hu.median():.1f}", f"{grp.bone_hu_thoracic_mean.median():.0f}"])
    out += md_table(hdr, tr) + [""]
    return out, acq


# ======================================================================== B. missing data and coding
def section_B(df, sets):
    out = ["## B. Missing clinical data and how the locked code handles it (primary analysis sets)", ""]
    res = {}
    L, R, A = sets["lung1"], sets["radiogenomics"], sets["acrin"]
    Lpre = df[(df.dataset == "lung1") & df.os_days.notna()].dropna(subset=MK)
    Lpre = Lpre[~Lpre.arms_down_t4]
    rows = [
        ["Lung1", "age", int(L.age.isna().sum()), len(L), "median imputation + age_missing indicator (analyze.clinical_design)"],
        ["Lung1", "sex", int(L.sex.isna().sum()), len(L), "none missing"],
        ["Lung1", "overall stage", int(L.overall_stage.isna().sum()), len(L), "imputed as IIIb (fillna('IIIb'))"],
        ["Lung1", "histology", int(L.histology.isna().sum()), len(L), "'missing' category indicator (hist_missing)"],
        ["Lung1", "tumour volume (GTV)", int(Lpre.log_gtv.isna().sum()), len(Lpre),
         "patient excluded from the development set (log_gtv.notna() rule; counted before exclusion)"],
        ["Lung1", "non-standard codes", int(L.n_stage.eq("N4").sum()), len(L),
         "N4 in raw data (N stage not in the model; stage used)"],
        ["Radiogenomics", "age", int(R.age.isna().sum()), len(R), "median imputation + indicator (none missing)"],
        ["Radiogenomics", "pathological T", int(R.t_stage.isna().sum()), len(R),
         "stage_missing indicator; pT2 and pT3_4 dummies = 0 (i.e. pT1 reference)"],
        ["Radiogenomics", "pathological N", int(R.n_stage.isna().sum()), len(R),
         "coded as N0 (pN_pos = isin(['N1','N2']) is 0 when missing); no separate indicator"],
        ["Radiogenomics", "pT and pN both missing", int((R.t_stage.isna() & R.n_stage.isna()).sum()), len(R),
         "these patients carry stage_missing = 1"],
        ["Radiogenomics", "pTis", int(R.t_stage.eq("Tis").sum()), len(R), "str[:2] = 'Ti' -> pT1 reference group"],
        ["ACRIN", "age", int(A.age.isna().sum()), len(A), "median imputation (none missing)"],
        ["ACRIN", "overall stage missing", int(A.overall_stage.isna().sum()), len(A), "reference group (with IIB and 'other')"],
        ["ACRIN", "overall stage 'other'", int(A.overall_stage.eq("other").sum()), len(A), "reference group"],
        ["ACRIN", "ECOG PS", int(A.performance_status.isna().sum()), len(A), "ps_missing indicator; ps_ge1 = 0"],
    ]
    for coh, s in sets.items():
        rows.append([NAME[coh], "contrast flag", int(s.contrast.isna().sum()), len(s),
                     "never missing (image-based flag OR tag); entered as covariate"])
        rows.append([NAME[coh], "host markers", 0, len(s), "complete case by rule (patients without all 5 markers excluded)"])
    out += md_table(["Cohort", "Covariate", "missing n", "of n", "coding in the locked code"], rows)
    res["missing"] = {f"{r[0]}|{r[1]}": [r[2], r[3]] for r in rows}
    org = df.drop_duplicates(["dataset"]).set_index("dataset").os_origin.to_dict()
    clin = pd.read_csv(f"{READY}/clinical_harmonized.csv")
    org = clin.groupby("dataset").os_origin.first().to_dict()
    out += ["", "Time origin of overall survival (NSCLC_ready/clinical_harmonized.csv, column os_origin): " +
            "; ".join(f"{NAME[k]}: {org.get(k)}" for k in COH) + ".", "",
            "Note: missing clinical covariates are handled by single (median) imputation and missing-indicator coding, "
            "not by multiple imputation as in the first protocol draft. Only the host markers are complete-case.", ""]
    res["time_origin"] = {k: org.get(k) for k in COH}
    return out, res


# ======================================================================== C. arms-down excluded vs included
def section_C(df, seg, V):
    out = ["## C. Arms-down scans (excluded) vs arms-up scans (included)", "",
           "Population = the analysis set before the arms-down rule (all 5 markers, usable OS; Lung1 also tumour volume). "
           "Log-rank test arms-down vs arms-up (unadjusted). Arms-down counts among all segmented scans and among scans "
           "with all 5 markers are given to reconcile denominators (e.g. ACRIN 53/240 vs 52/237).", ""]
    res = {}
    rows = []
    for coh in COH:
        if coh == "lung1":
            P = lung1_dev(df, include_arms=True)
        else:
            P = ext_set(V, df, coh, include_arms=True)
        s_all = seg[seg.dataset == coh]
        s_mk = df[df.dataset == coh].dropna(subset=MK)
        a, b = P[P.arms_down_t4], P[~P.arms_down_t4]
        lr = logrank_test(a.os_days, b.os_days, a.os_event, b.os_event)
        r = dict(seg_n=len(s_all), seg_arms=int(s_all.arms_down_t4.sum()), mk_n=len(s_mk), mk_arms=int(s_mk.arms_down_t4.sum()),
                 n_down=len(a), n_up=len(b), d_down=int(a.os_event.sum()), d_up=int(b.os_event.sum()),
                 mos_down=km_median(a.os_days, a.os_event), mos_up=km_median(b.os_days, b.os_event), logrank_p=float(lr.p_value),
                 age_down=float(a.age.median()), age_up=float(b.age.median()),
                 male_down=pct(a.male.sum(), len(a)), male_up=pct(b.male.sum(), len(b)),
                 contrast_down=pct(a.contrast.astype(bool).sum(), len(a)), contrast_up=pct(b.contrast.astype(bool).sum(), len(b)))
        if coh == "acrin":
            r["petct_down"] = pct((a.ct_kind == "PET/CT CT").sum(), len(a))
            r["petct_up"] = pct((b.ct_kind == "PET/CT CT").sum(), len(b))
        res[coh] = r
        for grp, sfx in [("arms down (excluded)", "down"), ("arms up (included)", "up")]:
            rows.append([NAME[coh], grp, r[f"n_{sfx}"], r[f"d_{sfx}"], mos(r[f"mos_{sfx}"]),
                         pg(r["logrank_p"]) if sfx == "down" else "", f"{r[f'age_{sfx}']:.0f}", f"{r[f'male_{sfx}']:.0f}",
                         f"{r[f'contrast_{sfx}']:.0f}", f"{r[f'petct_{sfx}']:.0f}" if coh == "acrin" else "—"])
    out += md_table(["Cohort", "Group", "n", "deaths", "median OS (days, KM)", "log-rank p", "median age", "male %",
                     "contrast %", "PET/CT CT %"], rows)
    out += ["", "Arms-down denominators: " + "; ".join(
        f"{NAME[k]} {v['seg_arms']}/{v['seg_n']} of all segmented, {v['mk_arms']}/{v['mk_n']} with all 5 markers, "
        f"{v['n_down']}/{v['n_down'] + v['n_up']} in the outcome set" for k, v in res.items()) + ".", ""]
    return out, res


# ======================================================================== D. validation extras
def r2_on(X, y):
    Xm = np.column_stack([np.ones(len(X)), np.asarray(X, float)])
    b, *_ = np.linalg.lstsq(Xm, y, rcond=None)
    res = y - Xm @ b
    return float(1 - res.var() / y.var())


def power(beta, sd, events, r2):
    z = abs(beta) * sd * np.sqrt(events * (1 - r2))
    return float(stats.norm.cdf(z - Z975) + stats.norm.cdf(-z - Z975))


def section_D(df, V, sets, shrink):
    out = ["## D. Validation extras on the primary external sets (post hoc)", ""]
    res = {}
    LOCKED = {"radiogenomics": dict(n=202, events=63, hr="2.45", lo="0.83", hi="7.25", p="0.1", c0="0.717", c1="0.718",
                                    slope="-0.27"),
              "acrin": dict(n=172, events=132, hr="0.69", lo="0.34", hi="1.40", p="0.31", c0="0.606", c1="0.611",
                            slope="0.23")}
    chk_rows, rows = [], []
    for coh in ["radiogenomics", "acrin"]:
        c0, _, _ = V.cohort_frame(df, coh)
        c0 = V.add_score(c0)
        r, m1, c = V.primary(c0, coh, 0, "primary")          # locked function, no bootstrap
        lk = LOCKED[coh]
        ok = (r["n"] == lk["n"] and r["events"] == lk["events"] and f"{r['hr']:.2f}" == lk["hr"]
              and f"{r['lo']:.2f}" == lk["lo"] and f"{r['hi']:.2f}" == lk["hi"] and f"{r['p']:.2g}" == lk["p"]
              and f"{r['c0']:.3f}" == lk["c0"] and f"{r['c1']:.3f}" == lk["c1"] and f"{r['slope']:.2f}" == lk["slope"])
        chk_rows.append([NAME[coh], f"{r['n']}/{lk['n']}", f"{r['events']}/{lk['events']}",
                         f"{r['hr']:.2f} ({r['lo']:.2f}–{r['hi']:.2f}) / {lk['hr']} ({lk['lo']}–{lk['hi']})",
                         f"{r['p']:.2g} / {lk['p']}", f"{r['c0']:.3f}→{r['c1']:.3f} / {lk['c0']}→{lk['c1']}",
                         f"{r['slope']:.2f} / {lk['slope']}", "MATCH" if ok else "MISMATCH"])
        X0 = V.design(c, coh)
        adj = coef_row(m1, "host_score")
        # unpenalised check of the adjusted slope
        X1 = X0.assign(host_score=c.host_score.values)
        adj0 = coef_row(fit(X1, c, pen=0.0), "host_score")
        # (2) C of frozen score alone, oriented as the model specifies (higher score = higher hazard)
        c_score = concordance_index(c.os_days, -c.host_score, c.os_event)
        # offset model: clinical model refitted with the frozen score as offset (coefficient fixed at 1)
        b_off, ll_off, _ = cox_offset(X0.values, c.os_days.values, c.os_event.values, c.host_score.values)
        lp_off = X0.values @ b_off + c.host_score.values
        c_off = concordance_index(c.os_days, -lp_off, c.os_event)
        b_cl, ll_cl, _ = cox_offset(X0.values, c.os_days.values, c.os_event.values, np.zeros(len(c)))
        c_cl = concordance_index(c.os_days, -(X0.values @ b_cl), c.os_event)
        m0_unpen = fit(X0, c, pen=0.0)
        impl_diff = float(np.max(np.abs(b_cl - m0_unpen.params_[X0.columns].values)))
        # (3) frozen weights with within-cohort standardisation
        hm = V.MODEL["host_markers"]
        cw = c.copy()
        cw["score_wz"] = sum(((cw[k] - cw[k].mean()) / cw[k].std()) * v["weight_log_hr_per_sd"] for k, v in hm.items())
        mA, mB = fit(X0, cw), fit(X0.assign(score_wz=cw.score_wz.values), cw)
        lrw, _, pw = lr_test(mA, mB)
        wz = coef_row(mB, "score_wz")
        wz_sd = float(cw.score_wz.std())
        # (4) power
        sd = float(c.host_score.std()); ev = int(c.os_event.sum())
        r2 = r2_on(X0.values, c.host_score.values)
        pw_sh, pw_1 = power(shrink, sd, ev, r2), power(1.0, sd, ev, r2)
        se = adj["se"]
        pse_sh = float(stats.norm.cdf(shrink / se - Z975) + stats.norm.cdf(-shrink / se - Z975))
        pse_1 = float(stats.norm.cdf(1 / se - Z975) + stats.norm.cdf(-1 / se - Z975))
        res[coh] = dict(check_ok=bool(ok), n=r["n"], events=r["events"], hr=r["hr"], p=r["p"], c0=r["c0"], c1=r["c1"],
                        unadj_slope=r["slope"], unadj_slope_lo=r["slope_lo"], unadj_slope_hi=r["slope_hi"],
                        adj_slope=adj["coef"], adj_slope_lo=adj["lo"], adj_slope_hi=adj["hi"], adj_slope_se=adj["se"],
                        adj_slope_unpen=adj0["coef"], adj_slope_unpen_lo=adj0["lo"], adj_slope_unpen_hi=adj0["hi"],
                        c_score_alone=float(c_score), c_clin_unpen=float(c_cl), c_offset=float(c_off),
                        offset_impl_maxdiff=impl_diff,
                        wz_hr=wz["hr"], wz_lo=wz["hr_lo"], wz_hi=wz["hr_hi"], wz_p=float(pw), wz_lr=float(lrw),
                        wz_hr_per_sd=float(np.exp(wz["coef"] * wz_sd)), wz_sd=wz_sd,
                        score_sd=sd, r2_score_on_clin=r2, power_shrunk=pw_sh, power_one=pw_1,
                        power_se_shrunk=pse_sh, power_se_one=pse_1)
    out += ["### D0. Reproduction of the locked primary results (locked primary() called with 0 bootstraps)", ""]
    out += md_table(["Cohort", "n now/locked", "deaths", "HR (95% CI) now / locked", "LR p", "C clinical → + score",
                     "score-only coefficient", "check"], chk_rows) + [""]

    out += ["### D1–D3. Adjusted calibration slope, C of the frozen score, within-cohort standardisation", "",
            "(1) Adjusted calibration slope = coefficient of the frozen linear predictor (host score) in a Cox model that "
            "also contains the cohort's clinical covariates and the contrast flag; this is the log HR per unit of the "
            "score, i.e. the slope of the incremental model that was validated (1 = Lung1 weights transport exactly, "
            "0 = no information). Same fitted model as the locked primary test (ridge penalty 0.01); unpenalised value "
            "in brackets. The locked 'calibration slope' is the coefficient of the score fitted ALONE (no covariates), "
            "here called the unadjusted score coefficient.",
            "(2) Harrell C of the frozen score alone (higher score = higher predicted hazard; no refitting).",
            "(2b) C of the clinical model with the frozen score as an offset (coefficient fixed at 1; clinical "
            "coefficients refitted; unpenalised Breslow fit written for this script) vs the clinical model alone "
            "(same unpenalised fitter).",
            "(3) Frozen weights applied to markers standardised with the cohort's OWN means/SDs; added to the clinical "
            "model (+ contrast); 1-df LR test.", ""]
    rows = []
    for coh in ["radiogenomics", "acrin"]:
        r = res[coh]
        rows.append([NAME[coh], r["n"], r["events"],
                     f"{r['adj_slope']:.2f} ({r['adj_slope_lo']:.2f} to {r['adj_slope_hi']:.2f}) [{r['adj_slope_unpen']:.2f}]",
                     f"{r['unadj_slope']:.2f} ({r['unadj_slope_lo']:.2f} to {r['unadj_slope_hi']:.2f})",
                     f"{r['c_score_alone']:.3f}", f"{r['c_clin_unpen']:.3f} → {r['c_offset']:.3f}",
                     f"{r['wz_hr']:.2f} ({r['wz_lo']:.2f}–{r['wz_hi']:.2f}); per SD {r['wz_hr_per_sd']:.2f}; p={pg(r['wz_p'])}"])
    out += md_table(["Cohort", "n", "deaths", "(1) adjusted slope (95% CI) [unpenalised]", "locked unadjusted score coefficient",
                     "(2) C score alone", "(2b) C clinical → clinical + offset", "(3) within-cohort z score: HR per unit (95% CI)"],
                    rows)
    out += ["", f"Offset fitter check: max |coefficient difference| vs lifelines (unpenalised, Efron ties) for the clinical "
            f"model: Radiogenomics {res['radiogenomics']['offset_impl_maxdiff']:.1e}, ACRIN {res['acrin']['offset_impl_maxdiff']:.1e} "
            "(Breslow vs Efron tie handling).", ""]

    # fixed-effect meta of the adjusted slope (alfa m2; descriptive)
    w = {k: 1 / res[k]["adj_slope_se"] ** 2 for k in ["radiogenomics", "acrin"]}
    est = sum(w[k] * res[k]["adj_slope"] for k in w) / sum(w.values())
    se = 1 / np.sqrt(sum(w.values()))
    q = sum(w[k] * (res[k]["adj_slope"] - est) ** 2 for k in w)
    res["meta_adj_slope"] = dict(est=float(est), lo=float(est - Z975 * se), hi=float(est + Z975 * se),
                                 p=float(2 * stats.norm.sf(abs(est / se))), q=float(q), q_p=float(stats.chi2.sf(q, 1)))
    m = res["meta_adj_slope"]
    out += [f"Fixed-effect (inverse-variance) combination of the two adjusted slopes (descriptive; no combination rule "
            f"was set in advance): {m['est']:.2f} (95% CI {m['lo']:.2f} to {m['hi']:.2f}), p={pg(m['p'])}; "
            f"Cochran Q={m['q']:.2f} (1 df, p={pg(m['q_p'])}).", ""]

    out += ["### D4. Approximate power of each external test", "",
            f"Assumed effect: the Lung1 effect per unit of the frozen score is a log HR of 1 by construction. Expected "
            f"shrinkage in new data, heuristic (χ² − df)/χ² from the Lung1 M2-vs-M1 test = {shrink:.2f}; so two effects "
            f"are used: β = {shrink:.2f} (shrunk) and β = 1 (no shrinkage). Method 1 (Schoenfeld/Hsieh–Lavori for a "
            "continuous covariate): power = Φ(|β|·SD·√(D·(1−R²)) − 1.96) + Φ(−|β|·SD·√(D·(1−R²)) − 1.96), with D deaths, "
            "SD the observed SD of the frozen score and R² from regressing the score on the cohort's clinical covariates "
            "(+ contrast). Method 2: the same with the observed standard error of the adjusted slope, "
            "power = Φ(β/SE − 1.96) + Φ(−β/SE − 1.96). Two-sided α = 0.05.", ""]
    rows = [[NAME[k], res[k]["events"], f"{res[k]['score_sd']:.3f}", f"{res[k]['r2_score_on_clin']:.3f}",
             f"{res[k]['adj_slope_se']:.2f}", f"{100 * res[k]['power_shrunk']:.0f}%", f"{100 * res[k]['power_one']:.0f}%",
             f"{100 * res[k]['power_se_shrunk']:.0f}%", f"{100 * res[k]['power_se_one']:.0f}%"] for k in ["radiogenomics", "acrin"]]
    out += md_table(["Cohort", "deaths", "score SD", "R² score~clinical", "SE adjusted slope",
                     f"power β={shrink:.2f} (method 1)", "power β=1 (method 1)", f"power β={shrink:.2f} (method 2)",
                     "power β=1 (method 2)"], rows) + [""]
    return out, res


# ======================================================================== E. Lung1 PH, linearity, slope
def rcs_basis(x, knots):
    """Restricted cubic spline (Harrell), returns k-2 nonlinear terms."""
    k = np.asarray(knots); t = len(k)
    out = []
    pos = lambda u: np.maximum(u, 0) ** 3
    for j in range(t - 2):
        out.append((pos(x - k[j]) - pos(x - k[t - 2]) * (k[t - 1] - k[j]) / (k[t - 1] - k[t - 2])
                    + pos(x - k[t - 1]) * (k[t - 2] - k[j]) / (k[t - 1] - k[t - 2])) / (k[t - 1] - k[0]) ** 2)
    return np.column_stack(out)


def global_ph(m, train):
    """Grambsch-Therneau global test (cox.zph-style approximation): unscaled Schoenfeld residuals, model variance,
    lifelines 'rank' time transform; per-term values reproduce lifelines proportional_hazard_test."""
    R = m.compute_residuals(train, "schoenfeld")          # rows = events, index = original rows
    ev = m.event_observed.values.astype(bool)            # model order = sorted by time, same order as R
    assert list(m.durations.index[ev]) == list(R.index)
    gt = np.cumsum(ev)[ev].astype(float)                 # lifelines 'rank' transform: cumulative event count
    gt = gt - gt.mean()
    Vb = m.variance_matrix_.loc[R.columns, R.columns].values
    d = len(R)
    U = gt @ R.values
    stat = float(U @ Vb @ U * d / np.sum(gt ** 2))
    VU = Vb @ U
    per = {c: float(VU[i] ** 2 * d / (Vb[i, i] * np.sum(gt ** 2))) for i, c in enumerate(R.columns)}
    return stat, R.shape[1], per


def section_E(df, boot):
    out = ["## E. Lung1 development model M2: proportional hazards, linearity, calibration slope (post hoc)", ""]
    res = {}
    L = lung1_dev(df)
    Xc, X1, X2 = lung1_design(L)
    m1, m2 = fit(X1, L), fit(X2, L)
    train = X2.assign(T=L.os_days.values, E=L.os_event.values)
    ph = proportional_hazard_test(m2, train, time_transform="rank")
    phs = ph.summary
    gstat, gdf, per_my = global_ph(m2, train)
    res["ph"] = {k: dict(stat=float(phs.loc[k, "test_statistic"]), p=float(phs.loc[k, "p"])) for k in phs.index}
    res["ph_global"] = dict(stat=gstat, df=gdf, p=float(stats.chi2.sf(gstat, gdf)))
    # host score (Lung1 frozen weights) as single term in M1: PH test for the score
    V = json.load(open(MODEL_PATH))["host_markers"]
    L["host_score"] = sum(((L[k] - v["lung1_mean"]) / v["lung1_sd"]) * v["weight_log_hr_per_sd"] for k, v in V.items())
    Xs = X1.assign(host_score=L.host_score.values)
    ms = fit(Xs, L)
    phs2 = proportional_hazard_test(ms, Xs.assign(T=L.os_days.values, E=L.os_event.values), time_transform="rank").summary
    res["ph_score"] = dict(stat=float(phs2.loc["host_score", "test_statistic"]), p=float(phs2.loc["host_score", "p"]))
    out += [f"Lung1 primary set n={len(L)}, deaths={int(L.os_event.sum())}. M2 = clinical (age, sex, stage, histology) + "
            "log tumour volume + contrast + 5 markers (per SD), penalizer 0.01 as in analyze.py.", "",
            "### E1. Schoenfeld-residual tests (rank-transformed time; lifelines proportional_hazard_test); global test "
            "computed as in R cox.zph (Grambsch–Therneau, unscaled Schoenfeld residuals × model variance)", ""]
    rows = [[k, f"{res['ph'][k]['stat']:.2f}", pg(res['ph'][k]['p'])] for k in phs.index]
    rows.append(["GLOBAL", f"{gstat:.2f} (df {gdf})", pg(res['ph_global']['p'])])
    rows.append(["host score (frozen weights) in M1 + score", f"{res['ph_score']['stat']:.2f}", pg(res['ph_score']['p'])])
    out += md_table(["Term", "χ² (1 df unless stated)", "p"], rows)
    out += ["", "Per-term statistics from the global-test code agree with lifelines within: "
            f"{max(abs(per_my[k] - res['ph'][k]['stat']) for k in per_my):.2f} χ² units.", ""]

    # linearity: RCS 4 knots (5/35/65/95 percentiles), nonlinear terms 2 df
    out += ["### E2. Linearity of each marker: restricted cubic spline (4 knots at the 5th/35th/65th/95th percentiles) "
            "replacing the linear term in M2; LR test of the 2 nonlinear terms (2 df)", ""]
    Zs = (L[MK] - L[MK].mean()) / L[MK].std()
    rows = []
    res["rcs"] = {}
    for k in MK:
        x = Zs[k].values
        kn = np.percentile(x, [5, 35, 65, 95])
        B = rcs_basis(x, kn)
        Xr = X2.copy()
        for j in range(B.shape[1]):
            Xr[f"{k}_nl{j}"] = B[:, j]
        mr = fit(Xr, L)
        lr, kdf, p = lr_test(m2, mr)
        res["rcs"][k] = dict(lr=float(lr), df=int(kdf), p=float(p))
        rows.append([SHORT[k], f"{lr:.2f}", kdf, pg(p)])
    out += md_table(["Marker", "LR χ²", "df", "p"], rows) + [""]

    # calibration slope: apparent & optimism-corrected (bootstrap)
    lp = X2.values @ m2.params_[X2.columns].values
    app = coef_row(fit(pd.DataFrame({"lp": lp}), L), "lp")["coef"]
    app_unpen = coef_row(fit(pd.DataFrame({"lp": lp}), L, pen=0.0), "lp")["coef"]
    # incremental (host-score) slope in Lung1: coefficient of the frozen host score in M1 + score
    inc_app = coef_row(ms, "host_score")
    unadj_l1 = coef_row(fit(L[["host_score"]], L), "host_score")
    rng = np.random.default_rng(SEED)
    opt, opt_inc, nb = [], [], 0
    Zfix = (L[MK] - L[MK].mean()) / L[MK].std()
    for _ in range(boot):
        i = rng.integers(0, len(L), len(L))
        Lb = L.iloc[i].reset_index(drop=True)
        Xb = X2.iloc[i].reset_index(drop=True)
        cols = Xb.columns[Xb.std() > 0]
        try:
            mb = fit(Xb[cols], Lb)
        except Exception:
            continue
        beta = mb.params_[cols].values
        s_boot = coef_row(fit(pd.DataFrame({"lp": Xb[cols].values @ beta}), Lb), "lp")["coef"]
        s_orig = coef_row(fit(pd.DataFrame({"lp": X2[cols].values @ beta}), L), "lp")["coef"]
        opt.append(s_boot - s_orig)
        # incremental slope of the host-marker part: score with bootstrap weights, tested in M1 + score
        wb = mb.params_[MK].values
        sc_b = Xb[MK].values @ wb if all(c in cols for c in MK) else None
        sc_o = Zfix[MK].values @ wb
        X1b = X1.iloc[i].reset_index(drop=True)
        c1 = X1b.columns[X1b.std() > 0]
        ib = coef_row(fit(X1b[c1].assign(s=sc_b), Lb), "s")["coef"]
        io = coef_row(fit(X1.assign(s=sc_o), L), "s")["coef"]
        opt_inc.append(ib - io)
        nb += 1
    res["slope"] = dict(apparent=float(app), apparent_unpen=float(app_unpen), optimism=float(np.mean(opt)),
                        corrected=float(app - np.mean(opt)), inc_apparent=inc_app["coef"],
                        inc_optimism=float(np.mean(opt_inc)), inc_corrected=float(inc_app["coef"] - np.mean(opt_inc)),
                        unadj_lung1=unadj_l1["coef"], unadj_lung1_lo=unadj_l1["lo"], unadj_lung1_hi=unadj_l1["hi"],
                        boot=nb, seed=SEED)
    s = res["slope"]
    out += ["### E3. Calibration slope in Lung1", "",
            f"- Apparent slope of the full M2 linear predictor (coefficient of the M2 LP refitted in Lung1): {s['apparent']:.3f} "
            f"(unpenalised refit {s['apparent_unpen']:.3f}). It is 1 by construction for an unpenalised model; the "
            "small excess over 1 reflects the ridge penalty 0.01 in the M2 fit.",
            f"- Bootstrap optimism-corrected slope of the M2 linear predictor ({nb} resamples, seed {SEED}; Harrell "
            f"method: fit in resample, slope in resample minus slope in original data): optimism {s['optimism']:.3f}, "
            f"corrected slope {s['corrected']:.3f}.",
            f"- Incremental (host-score) slope, the analogue of the external adjusted slope: apparent coefficient of the "
            f"frozen host score added to M1 in Lung1 = {s['inc_apparent']:.3f}; bootstrap optimism {s['inc_optimism']:.3f}; "
            f"optimism-corrected {s['inc_corrected']:.3f} (the expected adjusted slope in new data from the same "
            "population, if nothing else changed).",
            f"- Unadjusted score coefficient (score alone, the locked script's 'calibration slope' definition) in Lung1: "
            f"{s['unadj_lung1']:.2f} (95% CI {s['unadj_lung1_lo']:.2f} to {s['unadj_lung1_hi']:.2f}) — reference value for "
            "the external unadjusted coefficients.", ""]
    return out, res


# ======================================================================== F. heterogeneity
def section_F(df):
    out = ["## F. Per-marker heterogeneity across the three cohorts (post hoc; extends pooled analysis C)", ""]
    res = {}
    d, m1, p_joint, n, e, base = PO.joint(df, COH)
    rows = []
    for k in MK:
        dd = d.copy()
        inter = []
        for c in COH[1:]:
            col = f"{k}_x_{c}"; dd[col] = dd[k] * (dd.cohort == c); inter.append(col)
        m2 = PO.cox(dd, base + MK + inter)
        s, p = PO.lr(m1, m2, len(inter))
        res[k] = dict(lr=float(s), df=len(inter), p=float(p), p_bonf=float(min(1.0, 5 * p)))
    # I2 from per-cohort estimates (forest_data.csv; same as pooled_exploratory.md table C)
    fd = pd.read_csv(f"{PRJ}/manuscript/forest_data.csv")
    per_now = {c: PO.joint(df, [c])[1] for c in COH}
    maxdiff = 0.0
    for k in MK:
        y, v = [], []
        for c in COH:
            r = fd[(fd.group == NAME[c]) & (fd.marker == k)].iloc[0]
            b = np.log(r.hr); se = (np.log(r.hi) - np.log(r.lo)) / (2 * Z975)
            maxdiff = max(maxdiff, abs(b - per_now[c].params_[k]))
            y.append(b); v.append(se ** 2)
        y, v = np.array(y), np.array(v); w = 1 / v
        fe = np.sum(w * y) / w.sum()
        Q = float(np.sum(w * (y - fe) ** 2)); dfq = len(y) - 1
        I2 = max(0.0, (Q - dfq) / Q) if Q > 0 else 0.0
        tau2 = max(0.0, (Q - dfq) / (w.sum() - np.sum(w ** 2) / w.sum()))
        wr = 1 / (v + tau2); re_ = np.sum(wr * y) / wr.sum(); se_re = np.sqrt(1 / wr.sum())
        tq = stats.t.ppf(0.975, len(y) - 2)
        pi = (re_ - tq * np.sqrt(tau2 + se_re ** 2), re_ + tq * np.sqrt(tau2 + se_re ** 2))
        res[k].update(Q=Q, Q_p=float(stats.chi2.sf(Q, dfq)), I2=float(100 * I2), tau2=float(tau2),
                      re_hr=float(np.exp(re_)), re_lo=float(np.exp(re_ - Z975 * se_re)), re_hi=float(np.exp(re_ + Z975 * se_re)),
                      pi_lo=float(np.exp(pi[0])), pi_hi=float(np.exp(pi[1])))
        r = res[k]
        rows.append([SHORT[k], f"{r['lr']:.2f}", pg(r["p"]), pg(r["p_bonf"]), f"{r['Q']:.2f}", pg(r["Q_p"]), f"{r['I2']:.0f}%",
                     f"{r['tau2']:.3f}", f"{r['re_hr']:.2f} ({r['re_lo']:.2f}–{r['re_hi']:.2f})",
                     f"{r['pi_lo']:.2f}–{r['pi_hi']:.2f}"])
    out += [f"Model: pooled.py model A (Cox stratified by cohort, markers z-scored within cohort, cohort-specific clinical "
            f"covariates + contrast, penalizer 0.01; n = {sum(n.values())}, deaths = {sum(e.values())}). For each marker, "
            "marker × cohort interaction terms (Radiogenomics, ACRIN vs Lung1) added: 2-df LR test; Bonferroni-adjusted "
            "p = min(1, 5p). I², Cochran Q, DerSimonian–Laird τ² and random-effects HR from the per-cohort per-SD estimates "
            "(manuscript/forest_data.csv = pooled_exploratory.md table C; recomputed now, max |Δ log HR| "
            f"{maxdiff:.1e}). 95% prediction interval uses t with k − 2 = 1 df (k = 3 cohorts), hence very wide.", ""]
    out += md_table(["Marker", "interaction LR χ² (2 df)", "p", "Bonferroni p", "Q (2 df)", "Q p", "I²", "τ²",
                     "random-effects HR (95% CI)", "95% prediction interval"], rows) + [""]
    res["_forest_maxdiff"] = maxdiff
    return out, res


# ======================================================================== G. sensitivity
def run_frozen(V, s, coh):
    s = s.reset_index(drop=True)
    r, m1, c = V.primary(s, coh, 0, "")
    adj = coef_row(m1, "host_score")
    return dict(n=r["n"], events=r["events"], hr=r["hr"], lo=r["lo"], hi=r["hi"], p=float(r["p"]),
                slope=adj["coef"], slope_lo=adj["lo"], slope_hi=adj["hi"])


def section_G(df, V, sets):
    out = ["## G. Post hoc sensitivity analyses of the frozen-score validation", "",
           "Same locked procedure (locked primary(): frozen score added to the cohort clinical model + contrast flag when "
           "it varies, 1-df LR test), restricted to subsets defined after the locked results were known. ACRIN "
           "diagnostic-CT-only and PET/CT-only already exist in the locked output and are not repeated.", ""]
    res = {}
    R, A = sets["radiogenomics"], sets["acrin"]
    cc = R.age.notna() & R.t_stage.notna() & R.n_stage.notna()
    defs = [("rg_complete", "radiogenomics", R[cc], "Radiogenomics, complete clinical data (no imputed/indicator/N0-coded covariate)"),
            ("rg_soft", "radiogenomics", R[R.kclass == "soft"], "Radiogenomics, soft kernel only"),
            ("rg_softmed", "radiogenomics", R[R.kclass.isin(["soft", "medium"])], "Radiogenomics, soft or medium kernel (sharp excluded)"),
            ("rg_unenh", "radiogenomics", R[~R.contrast.astype(bool)], "Radiogenomics, unenhanced only"),
            ("rg_nofov", "radiogenomics", R[~R.t4_body_touches_fov.astype(bool)], "Radiogenomics, FOV-truncated scans excluded"),
            ("ac_nofov", "acrin", A[~A.t4_body_touches_fov.astype(bool)], "ACRIN, FOV-truncated scans excluded"),
            ("ac_soft", "acrin", A[A.kclass == "soft"], "ACRIN, soft kernel only")]
    rows = []
    for key, coh, s, lab in defs:
        try:
            r = run_frozen(V, s, coh)
            res[key] = dict(label=lab, **r)
            rows.append([lab, r["n"], r["events"], f"{r['hr']:.2f} ({r['lo']:.2f}–{r['hi']:.2f})",
                         f"{r['slope']:.2f} ({r['slope_lo']:.2f} to {r['slope_hi']:.2f})", pg(r["p"])])
        except Exception as e:
            res[key] = dict(label=lab, n=len(s), error=str(e)[:100])
            rows.append([lab, len(s), int(s.os_event.sum()), f"not estimable: {str(e)[:50]}", "", ""])
    out += md_table(["Subset", "n", "deaths", "HR per unit score (95% CI)", "adjusted slope (95% CI)", "LR p"], rows) + [""]
    out += ["Seven post hoc subsets, no adjustment for multiplicity. A nominal p < 0.05 in any subset is not a validation "
            "result and does not change the locked NOT MET conclusions. The Radiogenomics complete-case subset removes "
            "the patients whose pT and pN are both missing (they carry the stage_missing indicator and N0 coding in the "
            "locked model).", ""]
    return out, res


# ======================================================================== H. Lung1 LR-test history
def section_H(df):
    out = ["## H. Lung1 development: host-marker LR test (M2 vs M1) under the successive analysis choices", ""]
    res = {}
    rows = []
    for key, arms, contrast_m1, lab in [
            ("orig_noarms_contrastM2", True, False, "contrast in M2 only (original analyze.py), all patients (arms-down incl.)"),
            ("contrastM1_all", True, True, "contrast in M1, all patients (arms-down incl.) — fair_comparison.md"),
            ("contrastM1_armsrule", False, True, "contrast in M1, arms-down excluded — final primary analysis")]:
        L = lung1_dev(df, include_arms=arms)
        Xc, X1, X2 = lung1_design(L, contrast_in_m1=contrast_m1)
        if not contrast_m1:
            X2 = X2.assign(contrast=L["contrast_f"])
        r = {}
        for pen in [0.01, 0.0]:
            m1, m2 = fit(X1, L, pen=pen), fit(X2, L, pen=pen)
            lr, k, p = lr_test(m1, m2)
            r[f"lr_{pen}"], r[f"df_{pen}"], r[f"p_{pen}"] = float(lr), int(k), float(p)
        res[key] = dict(n=len(L), events=int(L.os_event.sum()), **r)
        rows.append([lab, len(L), int(L.os_event.sum()), f"{r['lr_0.01']:.2f} ({r['df_0.01']})", pg(r["p_0.01"]),
                     f"{r['lr_0.0']:.2f}", pg(r["p_0.0"])])
    out += ["The LR statistic in analyze.lr_test is 2 × (difference in CoxPHFitter.log_likelihood_). With penalizer = "
            "0.01, lifelines stores the PENALISED log partial likelihood (coxph_fitter.py, Newton–Raphson: "
            "`ll_ -= elastic_net_penalty(beta, ...)`), so the locked LR tests use the penalised likelihood. "
            "Unpenalised refits (penalizer 0) are given for comparison.", ""]
    out += md_table(["Analysis", "n", "deaths", "penalised LR χ² (df)", "p (locked method)", "unpenalised χ²", "unpenalised p"],
                    rows) + [""]
    out.append("Order of events (PROTOCOL.md): the contrast correction and the arms-down rule were adopted after the Lung1 "
               "outcome analysis (and after the Radiogenomics result) but before any ACRIN outcome analysis.")
    out.append("")
    return out, res


# ======================================================================== R2. round-2 additions (post hoc)
SEXMM_ACRIN = ["ACRIN-NSCLC-FDG-PET-015", "ACRIN-NSCLC-FDG-PET-187", "ACRIN-NSCLC-FDG-PET-206",
               "ACRIN-NSCLC-FDG-PET-237"]   # PROTOCOL.md 2026-12-23: clinical/TCIA sex mismatch, cn 15, 187, 206, 237


def section_R2(df, seg, V, sets, J):
    out = ["## R2. Round-2 additions (post hoc; requested in review round 2, docs/reviews/round2/)", ""]
    res = {}
    # --- R2.1 A2 medians as data (kernel class, contrast, FOV) -------------------------------------------
    flds = {"laa": "laa950_pct", "lunghu": "lung_mean_hu", "musclehu": "t4_smm_hu", "musclearea": "t4_smm_cm2",
            "sat": "t4_sat_cm2", "bone": "bone_hu_thoracic_mean", "emphlog": "emphysema_laa950_log"}
    a2 = {}
    rows = []
    for coh in COH:
        d = sets[coh]
        groups = [(f"kernel_{k}", d[d.kclass == k]) for k in ["soft", "medium", "sharp", "unknown"]] + \
                 [("contrast_yes", d[d.contrast.astype(bool)]), ("contrast_no", d[~d.contrast.astype(bool)]),
                  ("fov_yes", d[d.t4_body_touches_fov.astype(bool)]), ("fov_no", d[~d.t4_body_touches_fov.astype(bool)])]
        for gname, grp in groups:
            if not len(grp):
                continue
            a2[f"{coh}|{gname}"] = dict(n=int(len(grp)), **{k: float(grp[v].median()) for k, v in flds.items()})
            r = a2[f"{coh}|{gname}"]
            if gname.startswith("contrast"):
                rows.append([NAME[coh], gname.replace("_", " "), r["n"], f"{r['laa']:.2f}", f"{r['lunghu']:.0f}",
                             f"{r['musclehu']:.1f}", f"{r['musclearea']:.0f}", f"{r['sat']:.0f}", f"{r['bone']:.0f}"])
    res["A2"] = a2
    out += ["### R2.1 Marker medians by contrast (primary analysis sets; kernel and FOV groups are in table A2 above "
            "and in posthoc_round1.json R2.A2)", ""]
    out += md_table(["Cohort", "Group", "n", "%LAA−950", "Mean lung HU", "T4 muscle HU", "T4 muscle cm²", "T4 SAT cm²",
                     "Bone HU"], rows) + [""]
    # --- R2.2 kVp split ------------------------------------------------------------------------------------
    kv = {}
    rows = []
    for coh in COH + ["lung3"]:
        for setname, d in [("all", seg[seg.dataset == coh])] + ([("prim", sets[coh])] if coh in sets else []):
            k = pd.to_numeric(d.kvp, errors="coerce")
            known = int(k.notna().sum())
            r = dict(n=int(len(d)), known=known, missing=int(k.isna().sum()))
            for v in [100, 120, 130, 135, 140]:
                r[f"n{v}"] = int((k == v).sum()); r[f"pct{v}"] = pct((k == v).sum(), known)
            r["n130_140"] = int(k.isin([130, 135, 140]).sum()); r["pct130_140"] = pct(r["n130_140"], known)
            kv[f"{coh}|{setname}"] = r
            rows.append([NAME[coh], setname, r["n"], r["missing"]] +
                        [f"{r[f'n{v}']} ({r[f'pct{v}']:.0f}%)" for v in [100, 120, 130, 140]] +
                        [f"{r['n130_140']} ({r['pct130_140']:.0f}%)"])
    res["kvp"] = kv
    out += ["### R2.2 Tube voltage split (DICOM kVp; % of scans with kVp recorded)", ""]
    out += md_table(["Cohort", "Set", "n", "kVp missing", "100", "120", "130", "140", "130–140 (incl. 135)"], rows) + [""]
    # --- R2.3 contrast flag vs header tag --------------------------------------------------------------------
    ct = {}
    rows = []
    for coh in COH + ["lung3"]:
        for setname, d in [("all", seg[seg.dataset == coh])] + ([("prim", sets[coh])] if coh in sets else []):
            img = d.contrast_image
            tag = d.contrast_tag.astype(bool)
            r = dict(n=int(len(d)), img_missing=int(img.isna().sum()))
            ii = img.dropna().astype(bool); tt = tag[img.notna()]
            r.update(img1_tag1=int((ii & tt).sum()), img1_tag0=int((ii & ~tt).sum()),
                     img0_tag1=int((~ii & tt).sum()), img0_tag0=int((~ii & ~tt).sum()))
            npair = r["img1_tag1"] + r["img1_tag0"] + r["img0_tag1"] + r["img0_tag0"]
            r["agree_pct"] = pct(r["img1_tag1"] + r["img0_tag0"], npair)
            po = (r["img1_tag1"] + r["img0_tag0"]) / npair if npair else np.nan
            pe = ((r["img1_tag1"] + r["img1_tag0"]) * (r["img1_tag1"] + r["img0_tag1"]) +
                  (r["img0_tag1"] + r["img0_tag0"]) * (r["img1_tag0"] + r["img0_tag0"])) / npair ** 2 if npair else np.nan
            r["kappa"] = float((po - pe) / (1 - pe)) if npair and pe < 1 else float("nan")
            ct[f"{coh}|{setname}"] = r
            rows.append([NAME[coh], setname, r["n"], r["img1_tag1"], r["img1_tag0"], r["img0_tag1"], r["img0_tag0"],
                         r["img_missing"], f"{r['agree_pct']:.0f}%", g(r["kappa"], 2)])
    res["contrast_agreement"] = ct
    out += ["### R2.3 Image-based contrast flag (aortic blood median > 100 HU, else heart blood; extract.py) vs DICOM "
            "contrast tag (ContrastBolusAgent non-empty in image_index.csv; extract.py `contrast_tag`)", ""]
    out += md_table(["Cohort", "Set", "n", "image+ tag+", "image+ tag−", "image− tag+", "image− tag−",
                     "image flag missing", "agreement", "Cohen κ"], rows)
    out += ["", "The analysis flag is image OR tag. Lung1 has no contrast tag set in any header.", ""]
    # --- R2.4 ACRIN sensitivity: sex mismatch; deaths with unknown date ----------------------------------------
    pre, _, _ = V.cohort_frame(df, "acrin")            # analysis set before outcome filter (185)
    clin = pd.read_csv(f"{READY}/clinical_harmonized.csv")
    ca = clin[clin.dataset == "acrin"]
    unk_all = ca[(ca.os_event == 1) & ca.os_days.isna()]
    unk_pre = pre[(pre.os_event == 1) & pre.os_days.isna()]
    excl_pre = pre[~(pre.os_days.notna() & pre.os_event.notna() & (pre.os_days > 0))]
    A = sets["acrin"]
    in_set = [p for p in SEXMM_ACRIN if p in set(A.patient_id)]
    r_sm = run_frozen(V, A[~A.patient_id.isin(SEXMM_ACRIN)], "acrin")
    res["acrin_sens"] = dict(unknown_date_deaths_clinical=int(len(unk_all)), unknown_date_deaths_preoutcome=int(len(unk_pre)),
                             preoutcome_n=int(len(pre)), preoutcome_excluded=int(len(excl_pre)),
                             excluded_event_missing=int(excl_pre.os_event.isna().sum()),
                             excluded_alive_no_time=int(((excl_pre.os_event == 0) & excl_pre.os_days.isna()).sum()),
                             sexmm_total=len(SEXMM_ACRIN), sexmm_in_set=len(in_set), sexmm_ids_in_set=in_set,
                             sexmm_excluded=r_sm)
    q = res["acrin_sens"]
    out += ["### R2.4 ACRIN post hoc sensitivity: sex mismatch and deaths with unknown date", "",
            f"- Deaths with unknown date: {q['unknown_date_deaths_clinical']} ACRIN clinical records have a recorded death "
            f"(os_event = 1) but no usable survival time. In the locked analysis set before the outcome filter "
            f"(n = {q['preoutcome_n']}), {q['preoutcome_excluded']} patients have no usable survival: "
            f"{q['unknown_date_deaths_preoutcome']} deaths with unknown date, {q['excluded_event_missing']} with vital status "
            f"missing and {q['excluded_alive_no_time']} alive without follow-up time. All are already excluded by the locked "
            "outcome filter (os_days present and > 0), so no sensitivity analysis excluding them is possible; no "
            "imputation was done. Because they are deaths, their exclusion removes events from the ACRIN test.",
            f"- Clinical/image sex mismatch (PROTOCOL.md 2026-12-23: cn 15, 187, 206, 237): {q['sexmm_in_set']} of 4 are in "
            f"the primary analysis set ({', '.join(x[-3:] for x in in_set) or 'none'}). Frozen-score validation without them: "
            f"n = {r_sm['n']}, deaths = {r_sm['events']}, HR {r_sm['hr']:.2f} ({r_sm['lo']:.2f}–{r_sm['hi']:.2f}), "
            f"adjusted slope {r_sm['slope']:.2f}, LR p = {pg(r_sm['p'])} (locked primary: HR 0.69, p = 0.31).", ""]
    # --- R2.5 power at the bootstrap-corrected incremental slope ---------------------------------------------
    bs = J["E"]["slope"]["inc_corrected"]
    pw = {}
    rows = []
    for coh in ["radiogenomics", "acrin"]:
        r = J["D"][coh]
        p1 = power(bs, r["score_sd"], r["events"], r["r2_score_on_clin"])
        p2 = float(stats.norm.cdf(bs / r["adj_slope_se"] - Z975) + stats.norm.cdf(-bs / r["adj_slope_se"] - Z975))
        pw[coh] = dict(beta=float(bs), power_boot=p1, power_se_boot=p2)
        rows.append([NAME[coh], f"{bs:.2f}", f"{100 * p1:.0f}%", f"{100 * p2:.0f}%",
                     f"{100 * r['power_shrunk']:.0f}%", f"{100 * r['power_one']:.0f}%"])
    res["power_boot"] = pw
    out += ["### R2.5 Power at the Lung1 bootstrap optimism-corrected incremental slope (section E3)", ""]
    out += md_table(["Cohort", "β", "power (method 1)", "power (method 2)", "method 1 at β = shrinkage (D4)",
                     "method 1 at β = 1 (D4)"], rows) + [""]
    # --- R2.6 L1 / L3 coverage ---------------------------------------------------------------------------------
    cov = {}
    rows = []
    vp = {}
    for p_ in sorted(glob.glob(f"{PRJ}/segs/*/*/features.json")):
        dj = json.load(open(p_))
        vp[(dj["dataset"], dj["patient_id"])] = set(dj.get("vertebrae_present") or [])
    for coh in COH + ["lung3"]:
        for setname, d in [("all", seg[seg.dataset == coh])] + ([("prim", sets[coh])] if coh in sets else []):
            lst = [vp[(coh, pid)] for pid in d.patient_id]
            n = len(lst)
            r = dict(n=n, l1=sum("L1" in x for x in lst), l3=sum("L3" in x for x in lst),
                     l1l3=sum(("L1" in x) and ("L3" in x) for x in lst))
            for k in ["l1", "l3", "l1l3"]:
                r[f"{k}_pct"] = pct(r[k], n)
            cov[f"{coh}|{setname}"] = r
            rows.append([NAME[coh], setname, n, f"{r['l1']} ({r['l1_pct']:.0f}%)", f"{r['l3']} ({r['l3_pct']:.0f}%)",
                         f"{r['l1l3']} ({r['l1l3_pct']:.0f}%)"])
    res["coverage"] = cov
    out += ["### R2.6 Scans whose TotalSegmentator total-task mask contains L1 / L3 completely", "",
            "Definition (extract.py `vertebrae_present`): the vertebra label (L1 = 31, L3 = 29) is present and does not "
            "touch the first or last axial slice of the scan. Read from features.json; spot-checked by recomputing "
            "the rule on 24 random segs/<cohort>/<pid>/total.nii.gz masks (seed 2026): 0 disagreements.", ""]
    out += md_table(["Cohort", "Set", "n", "L1 complete", "L3 complete", "L1 and L3 complete"], rows) + [""]
    return out, res


# ======================================================================== main
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--boot", type=int, default=200)
    a = ap.parse_args()
    np.random.seed(SEED)
    V = load_locked()
    df, seg = load_all()
    sets = {"lung1": lung1_dev(df), "radiogenomics": ext_set(V, df, "radiogenomics"), "acrin": ext_set(V, df, "acrin")}
    # Lung1 reproduction: weights refitted now vs frozen weights
    L = sets["lung1"]
    _, X1, X2 = lung1_design(L)
    m1, m2 = fit(X1, L), fit(X2, L)
    fw = V.MODEL["host_markers"]
    wdiff = max(abs(m2.params_[k] - fw[k]["weight_log_hr_per_sd"]) for k in MK)
    mdiff = max(abs(L[k].mean() - fw[k]["lung1_mean"]) for k in MK)
    lr, kdf, p = lr_test(m1, m2)
    shrink = (lr - kdf) / lr

    hdr = ["# POST HOC analyses requested in review round 1 (not pre-specified)", "",
           "**These analyses were requested by the simulated peer reviewers (docs/reviews/round1/) after every locked "
           "result was known. They are post hoc and hypothesis-generating. The frozen model "
           "(model/lung1_frozen_2026-12-23.json, sha256 " + MODEL_SHA + "), the locked validation script "
           "(sha256 " + LOCKED_SHA + ") and all locked results (validation_radiogenomics.md, validation_acrin.md, "
           "results.md, sensitivity.md, pooled_exploratory.md) are unchanged.**", "",
           f"Script: code/host_biomarkers/posthoc_round1.py (seed {SEED}, bootstrap {a.boot}). Inputs read directly from "
           "segs/*/*/features.json (analyze.collect() not called), arm_position.csv, NSCLC_ready clinical and image index.", "",
           f"Reproduction checks: Lung1 primary set n={len(L)}, deaths={int(L.os_event.sum())}; M2 weights refitted now vs "
           f"frozen file: max |Δ| = {wdiff:.1e}; Lung1 marker means vs frozen: max |Δ| = {mdiff:.1e}; M2 vs M1 LR "
           f"χ² = {lr:.2f}, df {kdf}, p = {p:.2g} (locked: 16.9, 5, 0.0046). External checks in D0.", ""]
    J = {"meta": dict(seed=SEED, boot=a.boot, model_sha256=MODEL_SHA, locked_sha256=LOCKED_SHA,
                      lung1_n=len(L), lung1_events=int(L.os_event.sum()), weight_maxdiff=float(wdiff),
                      mean_maxdiff=float(mdiff), lung1_lr=float(lr), lung1_lr_df=int(kdf), lung1_lr_p=float(p),
                      shrinkage=float(shrink))}
    body = []
    oA, acq = section_A(df, seg, V, sets); body += oA
    J["A"] = json.loads(acq.to_json(orient="records"))
    oB, J["B"] = section_B(df, sets); body += oB
    oC, J["C"] = section_C(df, seg, V); body += oC
    oD, J["D"] = section_D(df, V, sets, shrink); body += oD
    oE, J["E"] = section_E(df, a.boot); body += oE
    oF, J["F"] = section_F(df); body += oF
    oG, J["G"] = section_G(df, V, sets); body += oG
    oH, J["H"] = section_H(df); body += oH
    oR, J["R2"] = section_R2(df, seg, V, sets, J); body += oR
    txt = "\n".join(hdr + body) + "\n"
    open(f"{RES}/posthoc_round1.md", "w", encoding="utf-8").write(txt)
    def clean(o):
        if isinstance(o, dict):
            return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, (np.floating, float)):
            return float(o) if np.isfinite(o) else None
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, np.bool_):
            return bool(o)
        return o
    json.dump(clean(J), open(f"{RES}/posthoc_round1.json", "w"), indent=1, sort_keys=True, allow_nan=False)
    print(txt)


if __name__ == "__main__":
    main()
