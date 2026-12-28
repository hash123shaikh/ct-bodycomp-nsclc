# Results, explained figure by figure

[← back to the README](../README.md) · [← Methods, step by step](METHODS.md)

This page goes through **every result**: what each figure and table shows, how to read it, and what it means.
Numbers come from the report files in [`results/`](../results/); each section names its source. Terms such as
HR, C-index or calibration slope are explained in the [glossary](METHODS.md#13-glossary).

**Contents**

1. [The patients and their scans](#1-the-patients-and-their-scans)
2. [Development: do the markers help in Lung1?](#2-development-do-the-markers-help-in-lung1)
3. [How robust is the Lung1 result?](#3-how-robust-is-the-lung1-result)
4. [The external test: the main result](#4-the-external-test-the-main-result)
5. [Marker by marker in the external cohorts](#5-marker-by-marker-in-the-external-cohorts)
6. [How the scans themselves differed](#6-how-the-scans-themselves-differed)
7. [Exploratory pooled analysis](#7-exploratory-pooled-analysis)
8. [Post hoc checks](#8-post-hoc-checks)
9. [Coronary calcium (secondary)](#9-coronary-calcium-secondary)
10. [Putting it together](#10-putting-it-together)

---

## 1. The patients and their scans

The patient flow is in [Figure 1](../figures/fig1_flow.png) and explained in
[Methods §7](METHODS.md#7-who-was-analyzed-the-patient-flow). The **scans** differed far more than one might expect
for "a chest CT" ([`acquisition_by_cohort.csv`](../data/acquisition_by_cohort.csv), primary analysis sets):

| | Lung1 | Radiogenomics | ACRIN 6668 |
|---|---|---|---|
| CT type | radiotherapy planning | diagnostic | 66% PET/CT CT, 34% diagnostic |
| Slice thickness, median | 3 mm | **1.25 mm** | 5 mm |
| Sharp-kernel reconstructions (of known) | 0% | **52%** | 1% |
| Contrast-enhanced | 22% | **56%** | 29% |
| Body cut off at the image edge at T4 | 0.2% | **57%** | 23% |
| Main manufacturer | Siemens | GE | GE and Siemens |

**What this means.** Radiogenomics is the odd one out: thin slices, sharp "lung" kernels, mostly with contrast and
often with a small field of view. These factors are known to change HU-based measurements. Lung1, where the
model was built, has no recorded sharp kernels, thicker slices and contrast in only 22% of scans.

---

## 2. Development: do the markers help in Lung1?

Source: [`results/results.md`](../results/results.md) · n = 406, 359 deaths.

| Model | Apparent C | Optimism-corrected C |
|---|---:|---:|
| M0 clinical | 0.558 | 0.532 |
| M1 + tumor volume + contrast | 0.606 | 0.584 |
| **M2 + five markers** | 0.624 | **0.597** |

**LR test, M2 vs M1 (the five markers): χ² = 16.9, 5 df, p = 0.0046.**

| Marker in M2 | HR per SD (95% CI) | p |
|---|---|---:|
| Emphysema | 0.94 (0.82–1.08) | 0.40 |
| T4 muscle area | 0.86 (0.72–1.02) | 0.082 |
| T4 muscle attenuation | 0.87 (0.73–1.03) | 0.097 |
| T4 fat area | 0.95 (0.83–1.08) | 0.41 |
| Thoracic bone attenuation | 0.89 (0.78–1.01) | 0.074 |

**How to read it.** Together the markers improve the model (p = 0.0046), but each one alone is weak: no
single marker reaches p < 0.05, and all HRs are between 0.86 and 0.95 per SD. This pattern (a joint signal spread
thinly across correlated markers) is typical of body composition. The gain in C-index is **small**:
from 0.584 to 0.597, about 1.3 points. All HRs are below 1, so more muscle, denser muscle, more fat and denser bone
went with **longer** survival, as expected. For emphysema the direction is unexpected (see
[Methods §8](METHODS.md#8-building-the-model-in-lung1)).

**Post hoc model checks** (section E of [`posthoc_round1.md`](../results/posthoc_round1.md)): none of the five markers violated
the proportional-hazards assumption (the global test, p = 0.006, was driven by tumor volume and stage), and none was clearly nonlinear (spline tests p = 0.32–0.99). The bootstrap
optimism-corrected calibration slope of the score was **0.80**: even in Lung1 one should expect the score to be
about 20% weaker in new patients. This was used for the power calculation (§8).

---

## 3. How robust is the Lung1 result?

![Sensitivity analyses](../figures/figS3_sensitivity.png)

*Supplementary figure S3. **a** The Lung1 LR test for the five markers under each sensitivity analysis (log scale;
dashed line = p 0.05), with n and the C-index of M1 → M2. **b** The fixed score in the external cohorts under each
prespecified sensitivity analysis (filled) and post hoc subset (hollow, dashed).*

**Panel a.** The Lung1 signal holds when arms-down scans are added back (p = 0.015), when the 12 outliers are
removed (0.019), in complete cases (0.028) and in unenhanced scans only (0.039). It disappears in the 91
contrast-enhanced scans (p = 0.64), where the C-index even falls from 0.650 to 0.616. That subgroup is small, but it
is a first hint that the markers behave differently on enhanced scans.

**Panel b** is explained in §4 and §8.

---

## 4. The external test: the main result

![External validation](../figures/fig4_validation.png)

*Figure 4. **a** C-index of each cohort's clinical model (vertical bar) and with the fixed score added (dot).
**b** Hazard ratio per unit of the fixed score, the prespecified test (dashed line = no effect). **c** Left: the
change in C-index with bootstrap 95% CI. Right: the slope of the fixed score; filled = prespecified (score fitted
alone), hollow = post hoc (adjusted for clinical covariates). A slope of 1 means "as strong as in Lung1", 0 means
"no effect".*

Sources: [`validation_radiogenomics.md`](../results/validation_radiogenomics.md),
[`validation_acrin.md`](../results/validation_acrin.md).

| | Radiogenomics | ACRIN 6668 (blind) |
|---|---|---|
| Patients / deaths | 202 / 63 | 172 / 132 |
| HR per unit of score (95% CI) | 2.45 (0.83–7.25) | 0.69 (0.34–1.40) |
| HR per cohort SD of score | 1.31 | 0.88 |
| LR p | 0.10 | 0.31 |
| C-index, clinical → + score | 0.717 → 0.718 | 0.606 → 0.611 |
| ΔC (95% CI) | +0.002 (−0.010 to +0.026) | +0.005 (−0.005 to +0.026) |
| Calibration slope, prespecified (95% CI) | −0.27 (−1.03 to 0.50) | 0.23 (−0.30 to 0.75) |
| **Prespecified success** | **❌ not met** | **❌ not met** |

**How to read panel b.** One "unit" of score is large: the score's SD is only about 0.3 in each cohort, so HR per
unit exaggerates the size of the effect. The per-SD values (1.31 and 0.88) are easier to judge. In Radiogenomics the
point estimate is above 1, as hoped, but the confidence interval is wide and includes 1 (p = 0.10). In
ACRIN 6668, the blind test, the estimate is **below** 1, against the hoped direction, and its interval also includes 1.

**How to read panel a and c.** Adding the score changed the C-index by +0.002 and +0.005: invisible in practice,
and both confidence intervals include zero. The prespecified slopes (filled dots) are near zero, far from the
value of 1 that would mean "works as in Lung1". The post hoc adjusted slopes (hollow) point in opposite
directions in the two cohorts (0.90 and −0.37); combined they give 0.01 (95% CI −0.58 to 0.60).

**The prespecified sensitivity analyses** (Figure S3b, filled) agree: with arms-down scans included, the ACRIN HR
becomes 1.06 (p = 0.81); in PET/CT CTs only 0.91 (p = 0.83); in diagnostic CTs only 0.39 (p = 0.12). No analysis
met the success rule.

**Bottom line.** The fixed Lung1 score did not add measurable prognostic information in either external cohort.

---

## 5. Marker by marker in the external cohorts

Each marker in the adjusted model, standardized with the **Lung1** mean and SD (secondary analysis (c)):

| Marker | Lung1 HR/SD | Radiogenomics HR/SD (95% CI) | same direction? | ACRIN HR/SD (95% CI) | same direction? |
|---|---:|---|:---:|---|:---:|
| Emphysema | 0.94 | 0.92 (0.70–1.22) | ✅ | 1.11 (0.87–1.41) | ❌ |
| T4 muscle area | 0.86 | 0.77 (0.56–1.07) | ✅ | 0.99 (0.77–1.27) | ✅ |
| T4 muscle attenuation | 0.87 | 0.83 (0.61–1.13) | ✅ | 0.97 (0.77–1.23) | ✅ |
| T4 fat area | 0.95 | 0.70 (0.50–0.98) | ✅ | 0.90 (0.74–1.10) | ✅ |
| Thoracic bone attenuation | 0.89 | 1.06 (0.86–1.31) | ❌ | 1.21 (1.01–1.45) | ❌ |

**How to read it.** Muscle area, muscle attenuation and fat point the same way in all three cohorts. Bone
attenuation has an estimate **above 1** in both external cohorts, against Lung1; only the ACRIN interval excludes 1.
Because the score gives bone the third-largest weight, this weakens the score.
Bone attenuation is also the marker most affected by contrast and kernel, and it had no phantom calibration (§6).

**Where each cohort sits on the Lung1 scale.** The mean of each marker in Lung1 SD units (0 = Lung1 average):

| | Emphysema | Muscle area | Muscle HU | Fat | Bone HU |
|---|---:|---:|---:|---:|---:|
| Radiogenomics | **+0.86** | −0.58 | **+1.85** | +0.10 | **+0.93** |
| ACRIN 6668 | −0.48 | +0.08 | +0.66 | +0.34 | **+1.05** |

Radiogenomics muscle attenuation is almost **two Lung1 SDs** higher on average. Differences between
the scans probably contribute, but the patients differ too, so the two cannot be separated here. The fixed model reads that difference as "healthier
patients".

---

## 6. How the scans themselves differed

![Marker values by cohort and scan type](../figures/fig3_markers.png)

*Figure 3. The raw values in native units. Each box is one cohort and scan type: hollow = unenhanced (panels b–e)
or soft kernel (panel a); filled = contrast-enhanced or medium/sharp kernel. Line = median (printed above);
box = interquartile range; whiskers = 5th–95th percentile; dots = patients; n under each box. Panel a uses a log
scale.*

**Panel a, emphysema and kernel.** This is the largest difference in the study. In Radiogenomics the median emphysema
was **9.4%** on medium/sharp kernels but **0.14%** on soft kernels: a more than 60-fold difference. On
sharp kernels alone (n = 106) it was 12.2%. Sharp kernels add image noise, which can push normal lung voxels below the
−950 HU threshold. But the pattern did not repeat in the other cohorts, where soft kernels gave the higher median (Lung1
1.06% vs 0.08%, ACRIN 0.19% vs 0.07%), and in Radiogenomics kernel, slice thickness and depth of inspiration were
intertwined, so the difference cannot be assigned to the kernel alone.

**Panel c, muscle attenuation and contrast.** Contrast-enhanced scans gave higher muscle HU in every cohort:
Lung1 33 → 42 HU, Radiogenomics 44 → 52 HU, ACRIN 37 → 41 HU. Contrast adds iodine to the blood in muscle. The
difference is more than one Lung1 SD (6.9 HU) in Lung1 and Radiogenomics, but not in ACRIN (4 HU).

**Panel e, bone.** Not consistent: bone HU was higher with contrast in Lung1 (147 → 178) and ACRIN (197 → 205)
but lower in Radiogenomics (202 → 183), where contrast scans also tended to be the sharp-kernel, thin-slice ones.
Both external cohorts read higher than Lung1, although on enhanced scans Radiogenomics is close to it (183 vs 178).

**Panels b and d, areas.** Muscle and fat areas differ less by scan type, but Radiogenomics muscle area is lower,
partly because in 57% of its scans the body was cut off at the image edge (field-of-view truncation; median muscle
area 136 vs 151 cm² with and without truncation).

**What this means.** A weight learned on Lung1's soft-kernel, mostly unenhanced planning CTs meets values on other
protocols that it has never seen. The contrast flag in the model cannot fix this, because the size of the shift
also depends on kernel, timing and scanner. *These are associations within public cohorts that also differ in
treatment and case mix; they are not proof of cause.*

---

## 7. Exploratory pooled analysis

![Pooled forest plot](../figures/fig5_forest.png)

*Figure 5. Each panel is one marker. Dots: hazard ratio per SD within each cohort (adjusted for that cohort's
clinical model and contrast). Diamonds: a Cox model stratified by cohort, with each marker standardized within its
own cohort; "Pooled, all" uses all three cohorts, "Pooled, no Lung1" only the two external ones. HR < 1 = longer
survival with more of the marker.*

Source: [`pooled_exploratory.md`](../results/pooled_exploratory.md). This analysis was planned (2026-12-25)
**after** the external results and is **not** a validation.

**The idea.** The fixed model failed. But is that because the markers mean nothing outside Lung1, or because their
**scale** shifts between cohorts? Standardizing each marker within its own cohort removes the scale shift and asks
only: *within a cohort, do patients with more muscle live longer?*

| Joint test of the five markers | n | deaths | p |
|---|---:|---:|---:|
| all three cohorts | 781 | 554 | **0.0027** |
| external cohorts only | 374 | 195 | 0.087 |

**How to read it.** Muscle area, muscle attenuation and fat show HRs below 1 in nearly every cohort (pooled 0.87,
0.87 and 0.90 per SD). Without Lung1 the joint test gives p = 0.087. By the rule written down before this analysis was
run, that is "no evidence of signal outside Lung1". Bone again goes in different directions: 0.90 in Lung1, 1.08 in Radiogenomics,
1.25 in ACRIN 6668. It is the only marker with clear heterogeneity between cohorts (I² = 72%, section F of
[`posthoc_round1.md`](../results/posthoc_round1.md)).

**What this means.** Muscle and fat may carry prognostic information within each cohort, and
a model rescaled to local data might behave better than a fixed one. This is a hypothesis for future work, not
a finding.

---

## 8. Post hoc checks

All from [`posthoc_round1.md`](../results/posthoc_round1.md); decided after the results, so they explain but cannot
overturn them.

**Was the test big enough? (power, section R2.5)** Assuming the true effect in new data is 80% of the Lung1 effect
(the optimism-corrected slope, §2):

| | deaths | power |
|---|---:|---:|
| Radiogenomics | 63 | **31%** |
| ACRIN 6668 | 132 | **63%** |

Radiogenomics was too small to decide either way: even if the score worked, it would have failed the test about
two times in three. ACRIN 6668 had a reasonable chance, and its estimate was below 1, so it is the more
informative test.

**Subsets (section G, Figure S3b hollow).** Seven post hoc subsets, no multiplicity correction. Only one reached
nominal p < 0.05: Radiogenomics patients with complete clinical data (n = 158, HR 3.31, p = 0.043). Radiogenomics
soft-kernel only, unenhanced only, or without truncation: p = 0.39, 0.06, 0.34. ACRIN soft-kernel only or without
truncation: p = 0.18, 0.94. With seven tries, one nominal hit can easily arise by chance (about 30% if the tests were independent); it does not change
the verdict.

**Who was excluded for arms down? (section C)** In Lung1 the 14 arms-down patients lived much shorter (median 312
vs 573 days, log-rank p < 0.001), probably because they were too ill to raise their arms. In the external cohorts
there was no such difference (p = 0.18 and 0.83). Arm position is therefore itself a clinical sign, and the rule
removes some of the sickest Lung1 patients.

**ACRIN data issues (section R2.4).** Removing the two ACRIN patients whose clinical and image sex disagreed
gave HR 0.74 (0.36–1.53), the same conclusion.

**Contrast flag agreement (section R2.3).** Image-based flag vs DICOM header: Cohen's κ 0.79 in Radiogenomics and
0.64 in ACRIN; in Lung1 the header never recorded contrast. Using the image is essential.

---

## 9. Coronary calcium (secondary)

Source: [`pooled_exploratory.md`](../results/pooled_exploratory.md) (section E) and the two validation reports.

Coronary calcium predicted death in Lung1 (HR 1.17 per SD, p = 0.024; adjusted HR 1.19 in the development model)
but not in Radiogenomics (1.24, 0.72–2.14) or ACRIN 6668 (0.93, 0.74–1.17). Without Lung1, the pooled HR was 1.00.
Like the main score, it did not carry over. It was measured on non-gated scans, which is less accurate than a
dedicated calcium scan.

---

## 10. Putting it together

| Question | Answer | Evidence |
|---|---|---|
| Do automated CT markers add information in the development cohort? | yes, a little | Lung1 LR p = 0.0046; C 0.584 → 0.597 |
| Does a fixed score transfer to new centers? | **no** | not met in both cohorts; ΔC ≤ 0.005 |
| Is the failure explained by small samples alone? | partly for Radiogenomics, not for ACRIN | power 31% vs 63%; ACRIN estimate below 1, interval includes 1 |
| Do the measurements differ with the type of scan? | yes | emphysema 9.4% vs 0.14% by kernel (Radiogenomics only); muscle +4 to +9 HU with contrast |
| Is there any signal left within cohorts? | possibly for muscle and fat | pooled exploratory p = 0.0027 with Lung1, 0.087 without |
| Which marker breaks most? | bone attenuation | estimate above 1 in both external cohorts; I² = 72% in the pooled analysis |

**The take-home message.** An automated body-composition model is only as portable as the scans it reads. Before
such a model is used in a clinic, it should be checked on that clinic's own scanners and protocols, with local
recalibration if needed. This study shows what happens when that step is skipped, and it provides the code, model and
data for anyone who wants to try to do better.
