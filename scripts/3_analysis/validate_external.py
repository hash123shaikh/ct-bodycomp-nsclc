#!/usr/bin/env python3
"""External validation of the FROZEN Lung1 host-biomarker model. Nothing is refitted on Lung1.

Reads only the frozen model file (projects/host_biomarkers/model/lung1_frozen_*.json) plus the cohort's own
features (segs/<cohort>/*/features.json), arm_position.csv and NSCLC_ready clinical data.

PRE-SPECIFIED ANALYSIS PLAN (written 2026-12-23, before any ACRIN outcome analysis)
  Analysis set  cohort patients with OS + all 5 host markers; arms-down scans excluded (frozen rule).
  Host score    sum_k w_k * (x_k - lung1_mean_k) / lung1_sd_k   with the frozen weights (higher = higher hazard).
  PRIMARY       Cox: cohort clinical model + contrast flag  vs  same + host score (1 df likelihood-ratio test).
                Success = LR p < 0.05 AND HR per unit host score > 1.
  Secondary     (a) Harrell C clinical vs clinical + score, difference with bootstrap 95% CI;
                (b) calibration slope: Cox coefficient of the host score alone (1 = Lung1 weights transport exactly);
                (c) each marker (Lung1-standardised) in the adjusted model: direction vs Lung1 (descriptive);
                (d) coronary calcium, unenhanced scans only (image-based flag): log(1+Agatston) standardised with
                    the frozen Lung1 mean/SD, adjusted for the clinical model; Agatston categories 0/1-100/101-400/>400.
  Sensitivity   arms-down included; ACRIN: PET/CT CT only, diagnostic CT only, lossy-compressed excluded.
  Clinical model per cohort (fixed): ACRIN = age, sex, stage IIIA / IIIB (ref IIB/other/missing), ECOG PS >= 1
                (+ missing indicator). Radiogenomics = analyze.clinical_design(..., "rg").
                ACRIN has no tumour masks, so tumour volume is not in its clinical model.

Usage: python -I validate_external.py --cohort acrin [--boot 1000] [--dry-run]
  --dry-run reports cohort size, completeness and score distribution WITHOUT touching outcomes.
"""
import argparse, glob, hashlib, json, os, sys
import numpy as np, pandas as pd
from lifelines.utils import concordance_index

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import RES, collect, prep, clinical_design, fit, lr_test  # noqa: E402

MODEL_DIR = "/mnt/data2/projects/host_biomarkers/model"
PROTOCOL = "/mnt/data2/projects/host_biomarkers/PROTOCOL.md"


def load_model(path):
    raw = open(path, "rb").read()
    h = hashlib.sha256(raw).hexdigest()
    if h not in open(PROTOCOL).read():
        sys.exit(f"frozen model hash {h} is not recorded in PROTOCOL.md: refusing to validate")
    if os.access(path, os.W_OK):
        print(f"WARNING: {path} is writable (expected read-only)")
    return json.loads(raw), h


def clinical_acrin(df):
    X = pd.DataFrame(index=df.index)
    X["age"] = df["age"].fillna(df["age"].median())
    X["male"] = df["male"]
    st = df["overall_stage"].fillna("")
    X["stage_IIIA"] = (st == "IIIA").astype(float)
    X["stage_IIIB"] = (st == "IIIB").astype(float)
    ps = df["performance_status"]
    X["ps_ge1"] = (ps >= 1).astype(float)
    X["ps_missing"] = ps.isna().astype(float)
    return X.loc[:, X.std() > 0]


def cohort_frame(df, cohort, include_arms=False):
    c = df[df.dataset == cohort].copy()
    c = c.dropna(subset=list(MODEL["host_markers"]))
    n_markers = len(c)
    n_arms = int(c.arms_down_t4.sum())
    if not include_arms:
        c = c[~c.arms_down_t4]
    return c.reset_index(drop=True), n_markers, n_arms


def add_score(c):
    hm = MODEL["host_markers"]
    for k, v in hm.items():
        c[f"z_{k}"] = (c[k] - v["lung1_mean"]) / v["lung1_sd"]
    c["host_score"] = sum(c[f"z_{k}"] * v["weight_log_hr_per_sd"] for k, v in hm.items())
    return c


def design(c, cohort):
    X = clinical_acrin(c) if cohort == "acrin" else clinical_design(c, "rg")
    if c["contrast_f"].std() > 0:
        X["contrast"] = c["contrast_f"].values
    return X


def harrell(m, X, c):
    return concordance_index(c.os_days, -m.predict_partial_hazard(X), c.os_event)


def primary(c, cohort, boot, label):
    c = c[c.os_days.notna() & c.os_event.notna() & (c.os_days > 0)].reset_index(drop=True)
    X0 = design(c, cohort); X1 = X0.assign(host_score=c.host_score.values)
    m0, m1 = fit(X0, c), fit(X1, c)
    lr, k, p = lr_test(m0, m1)
    s = m1.summary.loc["host_score"]
    c0, c1 = harrell(m0, X0, c), harrell(m1, X1, c)
    d = []
    rng = np.random.default_rng(0)
    for _ in range(boot):
        i = rng.integers(0, len(c), len(c))
        cb, Xa, Xb = c.iloc[i].reset_index(drop=True), X0.iloc[i].reset_index(drop=True), X1.iloc[i].reset_index(drop=True)
        keep = Xa.columns[Xa.std() > 0]
        try:
            d.append(harrell(fit(Xb[list(keep) + ["host_score"]], cb), Xb[list(keep) + ["host_score"]], cb)
                     - harrell(fit(Xa[keep], cb), Xa[keep], cb))
        except Exception:
            continue
    ci = np.percentile(d, [2.5, 97.5]) if d else [np.nan, np.nan]
    slope = fit(c[["host_score"]], c).summary.loc["host_score"]
    sd_c = c.host_score.std()
    return dict(label=label, n=len(c), events=int(c.os_event.sum()), hr=s["exp(coef)"],
                lo=s["exp(coef) lower 95%"], hi=s["exp(coef) upper 95%"], p=p, lr=lr,
                hr_sd=float(np.exp(s["coef"] * sd_c)), c0=c0, c1=c1, dc_lo=ci[0], dc_hi=ci[1],
                slope=slope["coef"], slope_lo=slope["coef lower 95%"], slope_hi=slope["coef upper 95%"],
                success=bool(p < 0.05 and s["exp(coef)"] > 1)), m1, c


def fmt(r):
    return (f"| {r['label']} | {r['n']} | {r['events']} | {r['hr']:.2f} ({r['lo']:.2f}-{r['hi']:.2f}) | {r['hr_sd']:.2f} | "
            f"{r['p']:.2g} | {r['c0']:.3f} | {r['c1']:.3f} | {r['c1'] - r['c0']:+.3f} ({r['dc_lo']:+.3f} to {r['dc_hi']:+.3f}) | "
            f"{r['slope']:.2f} ({r['slope_lo']:.2f}-{r['slope_hi']:.2f}) |")


def main():
    global MODEL
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", required=True, choices=["acrin", "radiogenomics"])
    ap.add_argument("--model", default=sorted(glob.glob(os.path.join(MODEL_DIR, "lung1_frozen_*.json")))[-1])
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    MODEL, h = load_model(a.model)
    df = prep(collect())
    arm = pd.read_csv(os.path.join(RES, "arm_position.csv"))
    seg_ids = set(df.loc[df.dataset == a.cohort, "patient_id"])
    missing_arm = seg_ids - set(arm.loc[arm.dataset == a.cohort, "patient_id"])
    if missing_arm and not a.dry_run:
        sys.exit(f"{len(missing_arm)} {a.cohort} patients lack arm_position: rerun arm_position.py first")

    c, n_markers, n_arms = cohort_frame(df, a.cohort)
    c = add_score(c)
    o = [f"# External validation of the frozen Lung1 model: {a.cohort}",
         f"Model {os.path.basename(a.model)} (sha256 {h[:16]}…, frozen {MODEL['frozen_on']}); bootstrap {a.boot}.",
         f"Segmented with all 5 markers: {n_markers}; arms-down excluded: {n_arms}; analysis set before outcome filter: {len(c)}."]
    if missing_arm:
        o.append(f"WARNING: {len(missing_arm)} patients without arm-position check (dry run only).")
    o.append("\nHost score in this cohort: " + ", ".join(f"{q}: {v:.2f}" for q, v in
             c.host_score.describe()[["mean", "std", "min", "50%", "max"]].items()))
    o.append("Marker means in Lung1 SD units (0 = Lung1 average): " +
             ", ".join(f"{k} {c['z_' + k].mean():+.2f}" for k in MODEL["host_markers"]))
    if a.cohort == "acrin":
        idx = pd.read_csv("/mnt/data2/NSCLC_ready/image_index.csv", low_memory=False)
        c = c.merge(idx[["dataset", "patient_id", "ct_kind", "qc_note"]], on=["dataset", "patient_id"], how="left")
        o.append(f"CT kind: {c.ct_kind.value_counts().to_dict()}; contrast (image/tag): {int(c.contrast.sum())}")
    if a.dry_run:
        out = os.path.join(RES, f"validation_{a.cohort}_dryrun.md")
        open(out, "w").write("\n".join(o) + "\n"); print("\n".join(o)); return

    hdr = ["\n## Primary: host score added to the cohort clinical model (+ contrast)\n",
           "| Analysis | n | deaths | HR per unit (95% CI) | HR per cohort SD | LR p | C clinical | C + score | ΔC (95% CI) | calibration slope (95% CI) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    r, m1, cp = primary(c, a.cohort, a.boot, "PRIMARY (arms-down excluded)")
    o += hdr + [fmt(r)]
    sens = []
    call, _, _ = cohort_frame(df, a.cohort, include_arms=True)
    sens.append((add_score(call), "S1 arms-down included"))
    if a.cohort == "acrin":
        sens += [(c[c.ct_kind == "PET/CT CT"], "S2 PET/CT CT only"), (c[c.ct_kind == "diagnostic CT"], "S3 diagnostic CT only"),
                 (c[~c.qc_note.fillna("").str.contains("LOSSY")], "S4 lossy-compressed excluded")]
    for s, lab in sens:
        try:
            o.append(fmt(primary(s.reset_index(drop=True), a.cohort, min(a.boot, 200), lab)[0]))
        except Exception as e:
            o.append(f"| {lab} | {len(s)} | - | not estimable: {str(e)[:60]} |")
    o.append(f"\nPre-specified success (LR p < 0.05 and HR > 1): **{'MET' if r['success'] else 'NOT MET'}**")

    o += ["\n## Secondary (c): each marker in the adjusted model (Lung1-standardised)\n",
          "| Marker | Lung1 HR/SD | cohort HR/SD (95% CI) | p | same direction |", "|---|---|---|---|---|"]
    Xm = design(cp, a.cohort)
    for k in MODEL["host_markers"]:
        Xm[k] = cp["z_" + k].values
    sm = fit(Xm, cp).summary
    for k, v in MODEL["host_markers"].items():
        e = sm.loc[k]
        o.append(f"| {v['label']} | {v['hr_per_sd']:.2f} | {e['exp(coef)']:.2f} ({e['exp(coef) lower 95%']:.2f}-"
                 f"{e['exp(coef) upper 95%']:.2f}) | {e['p']:.2g} | {'yes' if (e['coef'] > 0) == (np.log(v['hr_per_sd']) > 0) else 'no'} |")

    cac = MODEL["secondary_coronary_calcium"]
    U = cp[(~cp.contrast.astype(bool)) & cp.cac_coronary_agatston.notna()].reset_index(drop=True)
    o.append(f"\n## Secondary (d): coronary calcium, unenhanced scans (n={len(U)}, deaths={int(U.os_event.sum())})\n")
    if len(U) > 30:
        Xu = design(U, a.cohort).drop(columns="contrast", errors="ignore")
        Xu["cac"] = ((U.cac_log - cac["lung1_mean"]) / cac["lung1_sd"]).values
        e = fit(Xu, U).summary.loc["cac"]
        o.append(f"log(1+Agatston) per Lung1 SD: HR {e['exp(coef)']:.2f} ({e['exp(coef) lower 95%']:.2f}-"
                 f"{e['exp(coef) upper 95%']:.2f}), p={e['p']:.2g}  (Lung1: {cac['hr_per_sd']:.2f})")
        cats = pd.cut(U.cac_coronary_agatston, [-1, 0, 100, 400, 1e9], labels=["0", "1-100", "101-400", ">400"])
        Xc = design(U, a.cohort).drop(columns="contrast", errors="ignore")
        for lab in ["1-100", "101-400", ">400"]:
            Xc[f"cac_{lab}"] = (cats == lab).astype(float).values
        Xc = Xc.loc[:, Xc.std() > 0]
        sc = fit(Xc, U).summary
        o.append("| CAC category | n | HR (95% CI) | p |\n|---|---|---|---|\n| 0 | " + str(int((cats == "0").sum())) + " | 1 (ref) | |")
        for lab in ["1-100", "101-400", ">400"]:
            if f"cac_{lab}" in sc.index:
                e = sc.loc[f"cac_{lab}"]
                o.append(f"| {lab} | {int((cats == lab).sum())} | {e['exp(coef)']:.2f} ({e['exp(coef) lower 95%']:.2f}-"
                         f"{e['exp(coef) upper 95%']:.2f}) | {e['p']:.2g} |")
    txt = "\n".join(o)
    out = os.path.join(RES, f"validation_{a.cohort}.md")
    open(out, "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
