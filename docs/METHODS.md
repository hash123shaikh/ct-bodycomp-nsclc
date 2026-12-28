# Methods, step by step

[← back to the README](../README.md) · [Results explained →](RESULTS.md)

This page explains **how the study was done**, in the order it was done, with enough detail that someone can
check or repeat it. Every number on this page comes from a file in this repository; the file is named next to it.

**Contents**

1. [The workflow at a glance](#1-the-workflow-at-a-glance)
2. [Data: three public cohorts](#2-data-three-public-cohorts)
3. [Choosing one CT per patient](#3-choosing-one-ct-per-patient)
4. [Automatic segmentation](#4-automatic-segmentation)
5. [The five measurements](#5-the-five-measurements)
6. [Quality control](#6-quality-control)
7. [Who was analyzed: the patient flow](#7-who-was-analyzed-the-patient-flow)
8. [Building the model in Lung1](#8-building-the-model-in-lung1)
9. [Fixing the model before testing](#9-fixing-the-model-before-testing)
10. [The external test](#10-the-external-test)
11. [Exploratory and post hoc analyses](#11-exploratory-and-post-hoc-analyses)
12. [Changes to the plan, and why](#12-changes-to-the-plan-and-why)
13. [Glossary](#13-glossary)

---

## 1. The workflow at a glance

```mermaid
flowchart TD
    subgraph DATA["① Data"]
        A1["Lung1 · Netherlands<br/>radiotherapy · 422 patients"]
        A2["NSCLC Radiogenomics · USA<br/>surgery · 211 patients"]
        A3["ACRIN 6668 · US trial<br/>chemoradiotherapy · 251 patients"]
    end
    subgraph IMG["② Image preparation"]
        B["One pretreatment CT per patient<br/>written rules · DICOM → NIfTI"]
    end
    subgraph SEG["③ Segmentation (TotalSegmentator)"]
        C1["total: organs, vertebrae, humerus"]
        C2["vertebrae_body: vertebral bodies"]
        C3["tissue_types: muscle, fat"]
        C4["coronary_arteries (secondary)"]
    end
    subgraph MEAS["④ Measurement"]
        D["5 markers per patient<br/>+ contrast check + arm position"]
    end
    subgraph DEV["⑤ Development (Lung1 only)"]
        E1["Cox model: clinical + tumor volume + contrast"]
        E2["+ 5 markers → likelihood-ratio test"]
        E3["Score = Σ weight × (marker − Lung1 mean) / Lung1 SD"]
    end
    F["⑥ Model + test script fixed<br/>2026-12-23"]
    subgraph VAL["⑦ External test"]
        G1["Radiogenomics<br/>(outcomes seen earlier)"]
        G2["ACRIN 6668<br/>(blind)"]
    end
    H["⑧ Exploratory pooled and post hoc analyses<br/>(labeled; cannot change the verdict)"]
    A1 & A2 & A3 --> B --> C1 & C2 & C3 & C4 --> D
    D --> E1 --> E2 --> E3 --> F --> G1 & G2 --> H
```

**How to read it.** Boxes ① to ④ are the same for every patient in every cohort: the measurement code does not
know which cohort a scan came from. Box ⑤ uses **only Lung1**. At box ⑥ everything learned from Lung1 (the
weights, means and standard deviations) was written to one file,
[`model/lung1_frozen_2026-12-23.json`](../model/lung1_frozen_2026-12-23.json), and from then on was only
read, never changed. Box ⑦ applies that file unchanged to the other two cohorts. Box ⑧ came later and is
clearly marked as exploratory.

---

## 2. Data: three public cohorts

All data are public, from The Cancer Imaging Archive (TCIA). No new patients were scanned and no private data
were used.

| | Lung1 (NSCLC-Radiomics) | NSCLC Radiogenomics | ACRIN 6668 (ACRIN-NSCLC-FDG-PET) |
|---|---|---|---|
| Role | development | external test 1 | external test 2 (blind) |
| Where | Maastricht, Netherlands | Stanford and Palo Alto VA, USA | multicenter US trial |
| Treatment | radiotherapy (± chemotherapy) | surgery | chemoradiotherapy, stage III |
| CT used | radiotherapy planning CT | diagnostic chest CT | PET/CT CT or diagnostic CT |
| Clinical model available | age, sex, stage, histology | age, sex, pathological T and N | age, sex, stage IIIA/IIIB, performance status |
| Time zero for survival | start of treatment | CT date | first treatment |

The cohorts differ in country, treatment, disease stage and scanners. That makes them a **hard** test: a model
that works across all three is likely to work elsewhere. It also means a failure cannot be blamed on one cause
alone (see [Results §6](RESULTS.md#6-how-the-scans-themselves-differed)).

A fourth TCIA collection (Lung3) was downloaded and segmented early on but has no usable survival data, so it is
not part of any analysis.

---

## 3. Choosing one CT per patient

Many patients have several CT series (different reconstructions, PET/CT, follow-up). Picking the series by hand
would let the analyst influence the result, so each cohort had a **written rule**, applied by a script, before any
outcome was looked at.

| Cohort | Rule | Script |
|---|---|---|
| Lung1 | the one radiotherapy planning CT that the tumor contours refer to | `build_ready.py` |
| Radiogenomics | the series the published tumor segmentation refers to; otherwise the diagnostic axial CT closest to the clinical CT date (thinnest, most slices) | `build_ready.py` |
| ACRIN 6668 | ranked list (below) | `acrin_ct_candidates.py` |

**The ACRIN rule** (from the script's docstring). A series is *eligible* if it is axial, original, not prone, has at
least 40 slices, slice spacing ≤ 5 mm and covers ≥ 250 mm (the whole chest). Eligible series are ranked by:
lossless before lossy-compressed → no contrast before contrast → PET/CT CT before diagnostic CT → soft kernel
before sharp → regular spacing → thinner slices → earliest → most slices.

The rule was revised twice, **both times before any ACRIN outcome was analyzed** (dated in the
[protocol log](protocol_log.md)):

- **v2 (2026-12-23):** PET/CT CT moved ahead of diagnostic CT. The header said the first two diagnostic CTs
  were unenhanced, but the images showed aortic blood at 166 and 253 HU, so they were enhanced. Trial PET/CT CTs
  are acquired without IV contrast and usually with the arms up.
- **v3 (2026-12-24):** for 7 patients the "most slices" tie-break had picked the **abdominal** part of a
  chest/abdomen/pelvis exam (no T4 vertebra, only the lung bases). The chosen CT must now contain the T4
  vertebra and the lungs. Two patients (ACRIN-024 and -184) needed a "last resort" 200–249 mm series; ACRIN-024
  has its lung bases cut off, so its emphysema value is set to missing.

All DICOM series were converted to NIfTI in Hounsfield units (HU) with exact duplicate slices removed and any
conflicting duplicates treated as an error.

---

## 4. Automatic segmentation

[TotalSegmentator](https://github.com/wasserth/TotalSegmentator) 2.18.0 (an nnU-Net model trained on over 1,000
CTs) was run with four tasks on every CT:

| Task | What it outlines | Used for |
|---|---|---|
| `total` | 117 structures: lungs, heart, aorta, esophagus, each vertebra, humerus, … | lungs, vertebral level, contrast check, arm position |
| `vertebrae_body` | the vertebral bodies only (no posterior elements) | bone attenuation |
| `tissue_types` | subcutaneous fat, torso fat, skeletal muscle | T4 muscle and fat |
| `coronary_arteries` | coronary arteries | coronary calcium (secondary marker) |

No mask was edited by hand. Running the same code on the same CT gives the same numbers; the test
[`tests/test_features_verbatim.py`](../tests/test_features_verbatim.py) checks that the package code is identical to
the study code.

---

## 5. The five measurements

![Measurements on a real CT](../figures/fig2_measurements.png)

*Figure 2. Every measurement on real patients. **a** Coronal view: blue is the lung outline; the dashed line is the
T4 mid-slice; the inset shows the T4 vertebral body in green on a sagittal view. **b** The T4 mid-slice with arms up:
red = skeletal muscle, yellow = subcutaneous and chest-wall fat, green = vertebral-body core. **c** A patient with
arms down: the humerus (pink) lies in the slice, so arm muscle and fat would be counted; such scans were excluded.
**d** Key with the exact HU windows.*

| # | Marker | Exact definition (from [`extract.py`](../scripts/2_measurement/extract.py)) | Why it might matter |
|---|---|---|---|
| 1 | **Emphysema** | % of lung voxels below −950 HU (%LAA−950). Lung = TotalSegmentator lung lobes, minus the tumor and a 5 mm margin where a tumor mask exists. Entered as log(1 + %). | marker of COPD and smoking damage |
| 2 | **T4 muscle area** (cm²) | area of TotalSegmentator "skeletal muscle" voxels between −29 and +150 HU on the T4 mid-slice | low muscle mass (sarcopenia) |
| 3 | **T4 muscle attenuation** (HU) | mean HU of those same muscle voxels | fat inside the muscle (myosteatosis): lower HU = fattier muscle |
| 4 | **T4 subcutaneous and chest-wall fat** (cm²) | area of TotalSegmentator "subcutaneous fat" voxels between −190 and −30 HU on the T4 mid-slice | energy reserve |
| 5 | **Thoracic bone attenuation** (HU) | for each fully imaged vertebral body T1–T12: the median HU of its core (eroded 2 mm in-plane, ≥ 1 mL); then the mean over all such vertebrae | bone density (osteoporosis) |

**The T4 mid-slice** is the middle one of all axial slices that contain any T4 voxel. A measurement is skipped if
the vertebra touches the first or last slice of the scan (it may be cut off).

**Why T4 and not L3?** Most body-composition research uses the third lumbar vertebra (L3), but a chest CT often
stops above it. L3 was fully inside the scan in only **3%** of Lung1 scans and 9% of Radiogenomics scans
([`posthoc_round1.md`](../results/posthoc_round1.md), R2.6). T4 is inside almost every chest CT.

**Two extra measurements that are not markers but are needed:**

- **Contrast.** IV contrast makes blood and muscle brighter. Each scan was flagged as contrast-enhanced if the
  median HU of the aortic blood (eroded aorta mask; heart if the aorta is missing) was above 100 HU, **or** if the
  DICOM header recorded a contrast agent. Headers alone were unreliable: no Lung1 header recorded contrast,
  yet the images showed 94 enhanced scans. The contrast flag enters every model as a covariate.
- **Arm position.** If the humerus covers more than 0.5 cm² on either side of the T4 mid-slice, the arms are down
  ([`arm_position.py`](../scripts/2_measurement/arm_position.py)). Then arm muscle and fat lie in the slice and inflate markers 2–4.
  These scans were excluded from all primary analyses.

**Secondary marker: coronary calcium.** An Agatston-type score inside the coronary-artery mask dilated by 2 mm
(bones and aorta excluded), only on **unenhanced** scans, because contrast and calcium overlap in HU. It is not
part of the model.

---

## 6. Quality control

**Segmentation accuracy.** Lung1 comes with manual radiotherapy contours of the lungs, heart, spinal cord and
esophagus. TotalSegmentator was compared with them using the Dice coefficient (1 = perfect overlap)
([`qc_dice.py`](../scripts/2_measurement/qc_dice.py), [`qc_dice_lung1.csv`](../data/qc_dice_lung1.csv)):

![Dice](../figures/figS2_dice.png)

*Supplementary figure S2. Each dot is one patient. Median Dice: lungs 0.97, spinal cord 0.85, heart 0.82,
esophagus 0.79. Note that this checks the organs that have manual contours, not muscle and fat directly.*

One patient (LUNG1-246) failed completely (lung Dice 0.04); the sensitivity analysis that excludes segmentation
failures (S1 in [`sensitivity.md`](../results/sensitivity.md)) is identical to the primary analysis.
The lower esophagus values are expected: it is a thin tube and manual contours of it vary between observers.

**Outliers.** Every Lung1 value more than 3 SD from the mean (12 patients) was reviewed on the images **before the
model was fixed**, and a sensitivity analysis excluded them ([`qc_outliers.py`](../scripts/2_measurement/qc_outliers.py),
[`sensitivity.md`](../results/sensitivity.md)).

---

## 7. Who was analyzed: the patient flow

![Patient flow](../figures/fig1_flow.png)

*Figure 1. Patient flow. Each column is one cohort, from all patients with a clinical file down to the analysis
set (gray boxes). Side boxes give each reason for exclusion and how many patients it removed. Bottom: the order of
the study (develop in Lung1 → fix the model → test in Radiogenomics and ACRIN 6668).*

The same rules apply in every cohort, in this order:

1. an eligible CT exists;
2. **all five markers** could be measured (complete case: a marker can fail, for example, when T4 is cut off);
3. **arms up** at T4;
4. usable survival data (Lung1 also needed the tumor volume, a covariate there).

| | Lung1 | Radiogenomics | ACRIN 6668 |
|---|---:|---:|---:|
| clinical file | 422 | 211 | 251 |
| eligible CT, segmented | 422 | 211 | 240 |
| all five markers | 421 | 207 | 237 |
| arms down, excluded | 14 | 5 | 52 |
| no usable survival / tumor volume | 1 | 0 | 13 |
| **analysis set** | **406** | **202** | **172** |
| deaths | 359 | 63 | 132 |

873 CTs were segmented in total (422 + 211 + 240); 780 patients are in the analysis sets
([`flow_counts.json`](../data/flow_counts.json)). ACRIN 6668 lost many scans to the arm rule because 70% of its CTs
came from PET/CT, where the arms are often down.

---

## 8. Building the model in Lung1

Survival was analyzed with **Cox proportional hazards models** (Python `lifelines`, small ridge penalty 0.01 for
numerical stability) ([`analyze.py`](../scripts/3_analysis/analyze.py)).

Three nested models were fitted in Lung1:

| Model | Contains |
|---|---|
| M0 | clinical: age, sex, overall stage, histology |
| M1 | M0 + log tumor volume + contrast flag |
| **M2** | M1 + the five markers (each standardized to Lung1 mean 0, SD 1) |

**The question for development:** do the five markers add information beyond M1? This was tested with a
**likelihood-ratio (LR) test** of M2 against M1 (5 degrees of freedom).

**Discrimination** was measured with Harrell's **C-index** (0.5 = coin toss, 1 = perfect ranking of who dies
first). Because a model always looks better on the data it was fitted on, the C-index was **optimism-corrected**
by bootstrap (refit in resamples of the data, measure how much better the fit looks in the resample than in the
original, subtract that).

**Missing clinical data** (for example, 20 Lung1 ages, 39 histologies) were handled by median imputation plus a
"missing" indicator; the markers themselves were complete case ([`posthoc_round1.md`](../results/posthoc_round1.md),
section B).

**From model to score.** The five M2 coefficients became the weights of a single number, the **CT score**:

```text
score = Σ  weight_k × (marker_k − Lung1 mean_k) / Lung1 SD_k
```

| Marker | Lung1 mean | Lung1 SD | Weight (log HR per SD) | HR per SD |
|---|---:|---:|---:|---:|
| Emphysema, log(1 + %) | 0.97 | 0.94 | −0.058 | 0.94 |
| T4 muscle area (cm²) | 164.2 | 33.9 | −0.153 | 0.86 |
| T4 muscle attenuation (HU) | 34.3 | 6.9 | −0.143 | 0.87 |
| T4 fat area (cm²) | 149.3 | 86.1 | −0.055 | 0.95 |
| Thoracic bone attenuation (HU) | 159.2 | 41.2 | −0.117 | 0.89 |

All weights are negative: **less** muscle, fattier muscle, less fat and lower bone density give a **higher** score,
which predicts a **higher** risk of death. (For emphysema the sign is unexpected: more emphysema went with slightly
lower hazard in Lung1. The weight is small and its confidence interval includes no effect.)

Note that the score uses the **Lung1** means and SDs in every cohort. That is the point of a fixed model: a
hospital using it would not re-standardize to its own patients.

---

## 9. Fixing the model before testing

On **2026-12-23**, before the ACRIN 6668 outcomes were analyzed:

- the means, SDs and weights above were written to
  [`model/lung1_frozen_2026-12-23.json`](../model/lung1_frozen_2026-12-23.json) and the file was made read-only;
- the test script [`validate_external.py`](../scripts/3_analysis/validate_external.py) was finished, with the primary analysis
  and the success rule written in its docstring. It refuses to run if the model file's checksum is not recorded in
  the protocol log;
- the checksums of the model and scripts were recorded ([`model/SHA256SUMS`](../model/SHA256SUMS)), and the
  date is in the [protocol log](protocol_log.md).

The ACRIN 6668 test was then run **once** with outcomes, after two dry runs without any outcome data: one on
the first 9 patients (in the log) and one on all segmented patients ([`validation_acrin_dryrun.md`](../results/validation_acrin_dryrun.md)).

> **What this does and does not prove.** The checksums prove the files are unchanged since they were recorded.
> They cannot prove *when* they were recorded; for that the study relies on the dated log. Radiogenomics outcomes
> had already been analyzed with the development code before the model was fixed, so **Radiogenomics is not a
> blind test**. ACRIN 6668 is.

---

## 10. The external test

For each external cohort ([`validate_external.py`](../scripts/3_analysis/validate_external.py)):

1. measure the five markers exactly as in Lung1, apply the same exclusions;
2. compute the score with the fixed Lung1 weights, means and SDs;
3. fit that cohort's **own clinical model** (plus the contrast flag) and add the score as **one** extra variable;
4. test the score with a **1-degree-of-freedom LR test**.

**Prespecified success rule: LR p < 0.05 and hazard ratio > 1** (higher score = higher risk, the direction learned
in Lung1). Both conditions are needed: a significant effect in the wrong direction would be a failure.

Why the cohort's own clinical model? The cohorts record different clinical variables (stage for Lung1 and ACRIN,
pathological T and N for the surgical cohort, performance status only for ACRIN). Refitting the clinical part
locally asks the fair question: *does the score add anything to what this hospital already knows?*

**Secondary measures** (reported, but not part of the verdict):

| Measure | Question it answers |
|---|---|
| ΔC-index, with bootstrap 95% CI | does adding the score improve the ranking of patients? |
| calibration slope (score's coefficient fitted alone) | is the score's strength similar to Lung1's? 1 = same, 0 = no effect |
| each marker's HR and direction | do the individual markers behave as in Lung1? |
| coronary calcium (unenhanced scans) | does the secondary marker replicate? |

**Prespecified sensitivity analyses:** arms-down scans included; for ACRIN 6668, PET/CT CTs only, diagnostic CTs
only, and lossy-compressed scans excluded.

---

## 11. Exploratory and post hoc analyses

These were added **after** the external results were known. None of them can change the verdict, and each is
labeled in every file.

| Analysis | What it asks | File |
|---|---|---|
| **Pooled, stratified** (plan logged 2026-12-25) | if each cohort is allowed its own baseline and its own scale (markers standardized within each cohort), are the markers associated with survival at all? | [`pooled.py`](../scripts/3_analysis/pooled.py), [`pooled_exploratory.md`](../results/pooled_exploratory.md) |
| **Acquisition by cohort** | how do slice thickness, kernel, contrast, kVp, field of view differ, and do the marker values follow them? | [`posthoc_round1.md`](../results/posthoc_round1.md) A, A2, R2 |
| **Arms-down vs arms-up** | who was excluded, and did they differ in survival? | section C |
| **Calibration and power** | adjusted slopes; how likely was each test to detect a real effect? | sections D, R2.5 |
| **Model checks in Lung1** | proportional hazards, linearity of each marker, calibration slope | section E |
| **Heterogeneity** | does each marker's effect differ between cohorts? | section F |
| **Subset analyses** | complete clinical data, soft kernel only, unenhanced only, no field-of-view truncation | section G |

**Kernel classes** (post hoc, from the DICOM kernel name only, one rule for all cohorts): *sharp* = LUNG, BONE,
BONEPLUS, Siemens B50–B99, …; *medium* = Siemens B40–B49 and similar; *soft* = everything smoother (STANDARD,
SOFT, B10–B39, …). The full rule is in section A of [`posthoc_round1.md`](../results/posthoc_round1.md).

**Field-of-view truncation:** the body touches the edge of the image on the T4 slice, so part of the muscle and
fat is cut off.

---

## 12. Changes to the plan, and why

All are dated in the [protocol log](protocol_log.md). The important ones:

| Date | Change | Before or after which outcome? |
|---|---|---|
| 2026-12-23 | contrast flag moved into the comparison model M1 (it had been in M2 only, which mixed contrast with the markers in the LR test) | after Lung1 and Radiogenomics, before ACRIN |
| 2026-12-23 | arms-down exclusion added | after Lung1 and Radiogenomics, before ACRIN |
| 2026-12-23 | ACRIN CT rule v2 | before ACRIN outcomes |
| 2026-12-24 | ACRIN CT rule v3 | before ACRIN outcomes |
| — | missing clinical covariates: single imputation + indicator instead of the multiple imputation in the first draft | — |

The Lung1 LR p-value under each successive choice was 0.0071 → 0.015 → 0.0046 (section H of
[`posthoc_round1.md`](../results/posthoc_round1.md)), so the main development result was below 0.05 at every step.
Some of the sensitivity analyses did depend on the arms-down rule. Before it, they gave p = 0.045 (no outliers), 0.078
(complete cases) and 0.13 (unenhanced scans); after it, 0.019, 0.028 and 0.039 (see the [protocol log](protocol_log.md)).
The rule was added after the Lung1 results had been seen.

---

## 13. Glossary

| Term | Meaning |
|---|---|
| **HU** (Hounsfield unit) | CT brightness scale: air −1000, fat about −100, water 0, muscle +30 to +60, bone +200 and up |
| **Kernel** | the filter used to build the image. *Soft* kernels give smooth images for soft tissue; *sharp* (lung, bone) kernels give crisp edges but more noise, which pushes more lung voxels below −950 HU |
| **Hazard ratio (HR)** | how much the risk of death changes per unit of a variable. HR 1 = no effect, > 1 = higher risk, < 1 = lower risk |
| **Per SD** | per one standard deviation of the variable, so variables in different units can be compared |
| **LR test** | likelihood-ratio test: does adding variables improve the model fit more than chance would? |
| **C-index** | probability that, of two patients, the model gives the higher risk to the one who dies first. 0.5 = chance |
| **Optimism correction** | adjusting a performance measure for the fact that the model was fitted on the same data |
| **Calibration slope** | the coefficient of a fixed score in new data. 1 = as strong as expected, 0 = no effect, < 0 = reversed |
| **Complete case** | only patients with all values measured are analyzed |
| **Stratified Cox model** | each group (here, cohort) has its own baseline risk, but the variable effects are shared |
| **Post hoc** | decided after seeing the results; useful for explanation, not for proof |
