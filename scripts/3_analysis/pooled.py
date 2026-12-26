#!/usr/bin/env python3
"""EXPLORATORY pooled analysis (plan in PROTOCOL.md, 2026-12-25). Not a validation.

Cox stratified by cohort; markers z-scored within cohort; cohort-specific clinical covariates + contrast.
A) all cohorts  B) without Lung1  C) heterogeneity  D) arms-down included  E) CAC (unenhanced)
Writes results/pooled_exploratory.md.   Usage: python -I pooled.py
"""
import os, sys, warnings
import numpy as np, pandas as pd
from lifelines import CoxPHFitter
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import RES, HOST, collect, prep, clinical_design  # noqa: E402
from validate_external import clinical_acrin  # noqa: E402

warnings.filterwarnings("ignore")
COH = ["lung1", "radiogenomics", "acrin"]
NAME = {"lung1": "Lung1", "radiogenomics": "Radiogenomics", "acrin": "ACRIN"}
MK = list(HOST)


def clin(c, cohort):
    if cohort == "lung1":
        X = clinical_design(c, "lung1")
    elif cohort == "acrin":
        X = clinical_acrin(c)
    else:
        X = clinical_design(c, "rg")
    X["contrast"] = c["contrast_f"].values
    return X.loc[:, X.std() > 0]


def cohort_set(df, cohort, include_arms, cols):
    c = df[(df.dataset == cohort) & df.os_days.notna() & df.os_event.notna() & (df.os_days > 0)]
    c = c.dropna(subset=cols)
    if not include_arms:
        c = c[~c.arms_down_t4]
    return c.reset_index(drop=True)


def build(df, cohorts, include_arms=False, cols=MK):
    parts = []
    for k in cohorts:
        c = cohort_set(df, k, include_arms, cols)
        Xc = clin(c, k).add_prefix(f"{k}__")
        Z = (c[cols] - c[cols].mean()) / c[cols].std()
        parts.append(pd.concat([Xc, Z, pd.DataFrame({"T": c.os_days, "E": c.os_event, "cohort": k})], axis=1))
    return pd.concat(parts, ignore_index=True).fillna(0.0)


def cox(d, cov):
    return CoxPHFitter(penalizer=0.01).fit(d[cov + ["T", "E", "cohort"]], "T", "E", strata=["cohort"])


def lr(m0, m1, k):
    s = 2 * (m1.log_likelihood_ - m0.log_likelihood_)
    return s, stats.chi2.sf(s, k)


def joint(df, cohorts, include_arms=False, cols=MK):
    d = build(df, cohorts, include_arms, cols)
    base = [c for c in d.columns if "__" in c]
    m0, m1 = cox(d, base), cox(d, base + cols)
    s, p = lr(m0, m1, len(cols))
    n = d.groupby("cohort").size().to_dict(); e = d.groupby("cohort").E.sum().astype(int).to_dict()
    return d, m1, p, n, e, base


def hr_row(m, k):
    r = m.summary.loc[k]
    return f"{np.exp(r['coef']):.2f} ({np.exp(r['coef lower 95%']):.2f}-{np.exp(r['coef upper 95%']):.2f})", r["p"]


def main():
    df = prep(collect())
    o = ["# EXPLORATORY pooled analysis (not a validation; plan in PROTOCOL.md 2026-12-25)\n",
         "Cox stratified by cohort; markers z-scored within cohort (HR per within-cohort SD); each cohort's own "
         "clinical covariates + contrast. Arms-down excluded unless stated.\n"]

    res = {}
    for tag, coh, arms in [("A all cohorts", COH, False), ("B without Lung1", COH[1:], False),
                           ("D1 all cohorts, arms-down incl.", COH, True), ("D2 without Lung1, arms-down incl.", COH[1:], True)]:
        res[tag] = joint(df, coh, arms)
    o.append("## Joint test of the 5 markers (5-df LR test on top of clinical model)\n")
    o.append("| Analysis | n by cohort | deaths | joint p |\n|---|---|---|---|")
    for tag, (d, m, p, n, e, _) in res.items():
        o.append(f"| {tag} | {', '.join(f'{NAME[k]} {v}' for k, v in n.items())} | {sum(e.values())} | {p:.3g} |")

    o.append("\n## HR per within-cohort SD (joint model)\n")
    o.append("| Marker | Lung1 only | A all cohorts | p | B without Lung1 | p |\n|---|---|---|---|---|---|")
    l1 = joint(df, ["lung1"])[1]
    for k in MK:
        a, pa = hr_row(res["A all cohorts"][1], k); b, pb = hr_row(res["B without Lung1"][1], k); l, _ = hr_row(l1, k)
        o.append(f"| {HOST[k]} | {l} | {a} | {pa:.3f} | {b} | {pb:.3f} |")

    # C) heterogeneity
    d, m1, _, _, _, base = res["A all cohorts"]
    inter = []
    for k in MK:
        for c in COH[1:]:
            col = f"{k}_x_{c}"; d[col] = d[k] * (d.cohort == c); inter.append(col)
    m2 = cox(d, base + MK + inter)
    s, ph = lr(m1, m2, len(inter))
    o.append(f"\n## C) Heterogeneity across cohorts\n\nMarker x cohort interactions ({len(inter)}-df LR test): p = {ph:.3g}\n")
    o.append("| Marker | " + " | ".join(NAME[c] for c in COH) + " |\n|---|" + "---|" * len(COH))
    per = {c: joint(df, [c])[1] for c in COH}
    for k in MK:
        o.append(f"| {HOST[k]} | " + " | ".join(f"{hr_row(per[c], k)[0]}, p={hr_row(per[c], k)[1]:.2f}" for c in COH) + " |")
    o.append("\n(per-cohort joint p: " + ", ".join(f"{NAME[c]} {joint(df, [c])[2]:.3g}" for c in COH) + ")")

    # E) CAC, unenhanced only
    o.append("\n## E) Coronary calcium, unenhanced scans only (HR per within-cohort SD of log(1+Agatston))\n")
    u = df[~df.contrast.astype(bool) & df.cac_log.notna()]
    o.append("| Cohorts | n | deaths | HR (95% CI) | p |\n|---|---|---|---|---|")
    for tag, coh in [("all cohorts", COH), ("without Lung1", COH[1:])] + [(NAME[c], [c]) for c in COH]:
        dd, m, p, n, e, _ = joint(u, coh, False, ["cac_log"])
        h, _ = hr_row(m, "cac_log")
        o.append(f"| {tag} | {sum(n.values())} | {sum(e.values())} | {h} | {p:.3g} |")

    out = os.path.join(RES, "pooled_exploratory.md")
    open(out, "w").write("\n".join(o) + "\n")
    print("\n".join(o))


if __name__ == "__main__":
    main()
