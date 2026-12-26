#!/usr/bin/env python3
"""Sensitivity analyses for the host-biomarker study (Lung1), as promised in PROTOCOL.md.

S0  primary model, reproduced
S1  exclude segmentation failures (Lung1 lung Dice < 0.5 vs manual RT contours)
S2  exclude patients with any host marker > 3 SD from the mean (robustness to outliers)
S3  complete cases only (no missing age, histology or stage)
S4  unenhanced scans only (no contrast) ; S4b contrast scans only
S5  coronary calcium: categories (0 / 1-100 / 101-400 / >400) and added to M2, unenhanced scans
Also: who got contrast (to explain the contrast hazard ratio) and the list of >3 SD outliers for visual QC.

Usage: python -I sensitivity.py [--boot 200]
"""
import argparse, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # run with python -I
from analyze import (HOST, CAC, RES, collect, prep, clinical_design, fit, cidx, boot_optimism, lr_test)  # noqa: E402

MAIN = "t4_smm_hu"


def md(d, index=True):
    """Markdown table without the optional tabulate dependency."""
    d = d.reset_index() if index else d
    rows = [[str(c) for c in d.columns]] + [[str(v) for v in r] for r in d.itertuples(index=False)]
    return "\n".join(["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])] +
                     ["| " + " | ".join(r) + " |" for r in rows[1:]])


def run(L, label, boot, contrast=True):
    """M1 (clinical + tumour volume [+ contrast]) vs M2 (= M1 + host markers)."""
    L = L.reset_index(drop=True)
    Z = (L[list(HOST)] - L[list(HOST)].mean()) / L[list(HOST)].std()
    X1 = clinical_design(L, "lung1").assign(log_gtv=L["log_gtv"])
    if contrast and L["contrast_f"].std() > 0:
        X1 = X1.assign(contrast=L["contrast_f"])
    X2 = pd.concat([X1, Z], axis=1)
    m1, m2 = fit(X1, L), fit(X2, L)
    lr, k, p = lr_test(m1, m2)
    c1 = cidx(m1, X1, L) - boot_optimism(X1, L, boot)
    c2 = cidx(m2, X2, L) - boot_optimism(X2, L, boot)
    r = m2.summary.loc[MAIN]
    return (f"| {label} | {len(L)} | {int(L.os_event.sum())} | {c1:.3f} | {c2:.3f} | {c2 - c1:+.3f} | "
            f"{p:.2g} | {r['exp(coef)']:.2f} ({r['exp(coef) lower 95%']:.2f}-{r['exp(coef) upper 95%']:.2f}), p={r['p']:.2g} |")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--boot", type=int, default=200)
    a = ap.parse_args()
    df = prep(collect())
    ALL = df[(df.dataset == "lung1") & df.os_days.notna() & df.log_gtv.notna()].dropna(subset=list(HOST)).reset_index(drop=True)
    L = ALL[~ALL.arms_down_t4].reset_index(drop=True)   # primary set: arms-down scans excluded

    q = pd.read_csv(os.path.join(RES, "qc_dice_lung1.csv"))
    segfail = sorted(q[q.organ.str.startswith("lung") & (q.dice < 0.5)].patient_id.unique())
    z = (L[list(HOST)] - L[list(HOST)].mean()) / L[list(HOST)].std()
    out_mask = (z.abs() > 3).any(axis=1)
    outliers = L.loc[out_mask, ["patient_id"]].assign(
        markers=[", ".join(f"{c} z={z.loc[i, c]:+.1f}" for c in HOST if abs(z.loc[i, c]) > 3) for i in L.index[out_mask]])
    complete = L.age.notna() & L.histology.notna() & L.overall_stage.notna()
    unenh = ~L.contrast.astype(bool)

    o = ["# Sensitivity analyses — Lung1", "",
         f"Primary set excludes arms-down scans (humerus on T4 slice). "
         f"Bootstrap resamples for optimism correction: {a.boot}. M1 = clinical + log tumour volume + contrast; "
         "M2 = M1 + 5 host markers. Last column: muscle density at T4, HR per 1 SD in M2.", "",
         "| Analysis | n | deaths | C M1 | C M2 | gain | LR p (host) | Muscle density HR |",
         "|---|---|---|---|---|---|---|---|"]
    o.append(run(L, "S0 primary (arms-down excluded)", a.boot))
    o.append(run(ALL, f"S0b all patients incl. {int(ALL.arms_down_t4.sum())} arms-down", a.boot))
    o.append(run(L[~L.patient_id.isin(segfail)], f"S1 excl. segmentation failures ({len(segfail)})", a.boot))
    o.append(run(L[~out_mask], f"S2 excl. >3 SD outliers ({int(out_mask.sum())})", a.boot))
    o.append(run(L[complete], "S3 complete cases", a.boot))
    o.append(run(L[unenh], "S4 unenhanced scans only", a.boot, contrast=False))
    o.append(run(L[~unenh], "S4b contrast scans only", a.boot, contrast=False))
    o.append(f"\nSegmentation failures (lung Dice < 0.5): {', '.join(segfail) or 'none'}")

    # S5 coronary calcium, unenhanced only
    U = L[unenh & L[CAC].notna()].reset_index(drop=True)
    Xu = clinical_design(U, "lung1").assign(log_gtv=U["log_gtv"])
    cats = pd.cut(U["cac_coronary_agatston"], [-1, 0, 100, 400, 1e9], labels=["0", "1-100", "101-400", ">400"])
    D = pd.get_dummies(cats, prefix="cac", dtype=float).drop(columns="cac_0")
    mc = fit(pd.concat([Xu, D], axis=1), U)
    o += ["", f"## S5 Coronary calcium (unenhanced scans, n={len(U)}, deaths={int(U.os_event.sum())})", "",
          "Adjusted for clinical + log tumour volume. Reference: CAC = 0.", "",
          "| CAC category | n | HR | 95% CI | p |", "|---|---|---|---|---|", f"| 0 | {int((cats == '0').sum())} | 1 (ref) | | |"]
    for c in D.columns:
        r = mc.summary.loc[c]
        o.append(f"| {c[4:]} | {int((cats == c[4:]).sum())} | {r['exp(coef)']:.2f} | "
                 f"{r['exp(coef) lower 95%']:.2f}-{r['exp(coef) upper 95%']:.2f} | {r['p']:.2g} |")
    Zu = (U[list(HOST)] - U[list(HOST)].mean()) / U[list(HOST)].std()
    zc = (U[CAC] - U[CAC].mean()) / U[CAC].std()
    m2u = fit(pd.concat([Xu, Zu], axis=1), U); m3u = fit(pd.concat([Xu, Zu], axis=1).assign(cac=zc), U)
    lr, k, p = lr_test(m2u, m3u); r = m3u.summary.loc["cac"]
    o.append(f"\nCAC (log, per SD) added on top of M2: HR {r['exp(coef)']:.2f} "
             f"({r['exp(coef) lower 95%']:.2f}-{r['exp(coef) upper 95%']:.2f}), LR p={p:.2g}")

    # Who got contrast?
    g = L.groupby(L.contrast.astype(bool).map({True: "contrast", False: "unenhanced"}))
    t = pd.DataFrame({
        "n": g.size(),
        "age, median": g.age.median().round(1),
        "male %": (g.male.mean() * 100).round(0),
        "stage I-II %": g.overall_stage.apply(lambda s: s.isin(["I", "II"]).mean() * 100).round(0),
        "stage IIIb %": g.overall_stage.apply(lambda s: (s == "IIIb").mean() * 100).round(0),
        "tumour vol ml, median": g.gtv_volume_ml.median().round(0),
        "muscle HU, median": g[MAIN].median().round(1),
        "median OS days": g.os_days.median().round(0),
        "patient ID range": g.patient_id.agg(lambda s: f"{s.min()}..{s.max()}"),
    }).T
    ids = L.patient_id.str[-3:].astype(int)
    o += ["", "## Who got contrast?", "", md(t), "",
          "Contrast share by patient-ID block (IDs roughly follow inclusion order):", "",
          pd.crosstab(pd.cut(ids, [0, 100, 200, 300, 422]), L.contrast.astype(bool))
          .rename(columns={True: "contrast", False: "unenhanced"}).pipe(md)]

    o += ["", f"## Outliers > 3 SD for visual QC (n={len(outliers)})", "", md(outliers, index=False)]
    txt = "\n".join(o)
    open(os.path.join(RES, "sensitivity.md"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
