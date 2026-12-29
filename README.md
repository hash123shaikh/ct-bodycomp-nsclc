<p align="center">
  <img src=".github/banner.png" alt="ct-bodycomp-nsclc: automated muscle, fat and bone measurement on the staging chest CT" width="100%">
</p>

<p align="center">
  <a href="https://hash123shaikh.github.io/ct-bodycomp-nsclc/"><img src="https://img.shields.io/badge/interactive%20website-open-0B7285" alt="interactive website"></a>
  <a href="https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml"><img src="https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <a href="https://github.com/hash123shaikh/ct-bodycomp-nsclc/releases"><img src="https://img.shields.io/github/v/tag/hash123shaikh/ct-bodycomp-nsclc?label=version&color=8250DF" alt="version"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="python 3.10+">
  <img src="https://img.shields.io/badge/segmentation-TotalSegmentator-2E8B57" alt="TotalSegmentator">
  <img src="https://img.shields.io/badge/data-TCIA%20(public)-3B5B92" alt="TCIA public data">
  <img src="https://img.shields.io/badge/reporting-TRIPOD%2BAI-B7791F" alt="TRIPOD+AI">
  <img src="https://img.shields.io/badge/code-MIT-2EA44F" alt="MIT license">
  <img src="https://img.shields.io/badge/data-CC%20BY--NC%204.0-lightgrey" alt="CC BY-NC 4.0">
</p>

<h1 align="center">External validation of an automated CT body-composition model in non-small cell lung cancer</h1>

<p align="center">
  <b><a href="https://hash123shaikh.github.io/ct-bodycomp-nsclc/">Try it in your browser</a></b>: choose any of the 780 patients, see their CT with the segmentation, change the five measurements, and see why the score did not travel.
</p>

<p align="center">
  <a href="#1-overview">Overview</a> ·
  <a href="#2-key-findings">Key findings</a> ·
  <a href="#3-data">Data</a> ·
  <a href="#4-workflow">Workflow</a> ·
  <a href="#5-measurements">Measurements</a> ·
  <a href="#6-model-and-test">Model and test</a> ·
  <a href="#7-results">Results</a> ·
  <a href="#8-interpretation">Interpretation</a> ·
  <a href="#9-installation-and-usage">Usage</a> ·
  <a href="#10-reproducibility">Reproducibility</a> ·
  <a href="#13-citation">Citation</a>
</p>

---

## 1. Overview

Every patient with lung cancer has a **staging CT**. Radiologists read it for the tumor, but the same scan also
records the **patient**: how much skeletal muscle they have, how much fat is stored inside that muscle, their fat
reserves, the density of their bones and the extent of emphysema. Low muscle mass (sarcopenia), fatty muscle
(myosteatosis), emphysema and low bone density have all been linked with shorter survival in lung cancer.

Until recently these findings had to be measured by hand. Open deep-learning tools such as
[TotalSegmentator](https://github.com/wasserth/TotalSegmentator) now measure them automatically on any chest CT, at
no extra cost and with no extra radiation. That makes it tempting to combine them into a survival model and add
the result to the radiology report.

Almost all published models, however, were developed and judged **on the same patients and the same scanners**.
A hospital that adopts such a model will apply it to its own patients, scanned with its own equipment and
protocols. This project tests exactly that situation.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/opening-dark.svg">
  <img src="docs/images/opening-light.svg" width="100%" alt="Six steps. 1, a patient has lung cancer and has a staging chest CT. 2, the scan shows more than the tumor: a real CT slice with muscle, fat, spine and lungs marked. 3, software takes five measurements. 4, one score is built in Lung1, 406 patients: C-index 0.584 with clinical facts only, 0.597 with the measurements; then the score was fixed. 5, the same score meets new patients: Radiogenomics, 202, and ACRIN 6668, 172. 6, hazard ratios 2.45 and 0.69; it passed in neither.">
</picture>

<sub>Drawings: [Servier Medical Art](https://smart.servier.com) (CC BY 3.0), DBCLS (CC BY 4.0) and Marcel Tisch (CC0), via
[Bioicons](https://bioicons.com). [Details and changes](docs/images/drawings/README.md). CT slice: patient LUNG1-001, TCIA.</sub>

> [!IMPORTANT]
> **Research question.** Does a survival model built from automated CT body-composition measurements in one
> cohort keep its value, **unchanged**, in patients and scans from other centers?
>
> **Answer in this study: no.** A model developed in one public cohort and **fixed before testing** met its
> prespecified success criterion in neither of two external public cohorts. The automated measurements also differed
> with the type of scan: reconstruction kernel, contrast, field of view and arm position.

### Two patients, one puzzle

Here are two patients from the development cohort, at the same level of the chest and with the same brightness settings.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/two-patients-dark.svg">
  <img src="docs/images/two-patients-light.svg" width="100%" alt="CT slices of two typical Lung1 patients. LUNG1-208, without contrast dye: muscle area 170 square cm, brightness 33 HU. LUNG1-037, with contrast dye, which makes the aorta white: muscle area 167 square cm, brightness 43 HU.">
</picture>

They have almost the same amount of muscle. But the muscle of the second patient measures 10 HU brighter, and the model
reads brighter muscle as healthier muscle. **Is this patient really healthier, or is it the contrast dye?**

> [!NOTE]
> From two different people, nobody can tell. They were not picked to make a point: a fixed rule chose the most typical
> patient with contrast and the most typical patient without it. The puzzle comes back in
> [section 7.3](#73-the-scans-themselves-differ), with all 780 patients.

---

## 2. Key findings

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/findings-dark.svg">
  <img src=".github/findings-light.svg" alt="Key findings: development C-index 0.584 to 0.597 (p = 0.0046); external test not met (Radiogenomics HR 2.45, 0.83–7.25; ACRIN 6668 HR 0.69, 0.34–1.40); median emphysema 12.2% on sharp vs 0.14% on soft kernels in Radiogenomics" width="100%">
</picture>

| # | Finding | Evidence |
|:-:|---|---|
| 1 | The five measurements **improved** a clinical survival model in the development cohort, but only **modestly**. | Lung1, n = 406: likelihood-ratio p = 0.0046; optimism-corrected C-index 0.584 → 0.597 |
| 2 | The fixed model **did not transfer**: no measurable gain in either external cohort. | Radiogenomics HR 2.45 (0.83–7.25), p = 0.10; ACRIN 6668 HR 0.69 (0.34–1.40), p = 0.31 |
| 3 | The **blind** test gave **no sign** that the score works, and it had a fair chance to show it. | ACRIN 6668: HR below 1, interval includes 1; power 63% vs 31% in Radiogenomics |
| 4 | The same software gives **different numbers on different scan protocols**. | Radiogenomics emphysema 12.2% (sharp) vs 0.14% (soft kernel); muscle attenuation +4 to +9 HU with contrast |
| 5 | **Bone attenuation** behaves worst: its estimate pointed the other way in both external cohorts. | HR per SD 0.89 in Lung1, 1.06 and 1.21 externally; heterogeneity I² = 72% |

---

## 3. Data

All data are public, from **The Cancer Imaging Archive (TCIA)**. No patient was scanned for this study and no
private data were used.

| | Lung1 (NSCLC-Radiomics) | NSCLC Radiogenomics | ACRIN 6668 |
|---|---|---|---|
| **Role** | ![development](https://img.shields.io/badge/-development-009090) | ![external test 1](https://img.shields.io/badge/-external%20test%201-C4661A) | ![external test 2, blind](https://img.shields.io/badge/-external%20test%202%20·%20blind-5B5FC7) |
| **Where** | Maastricht, Netherlands | Stanford and Palo Alto VA, USA | US multicenter trial |
| **Treatment** | radiotherapy (± chemotherapy) | surgery | chemoradiotherapy, stage III |
| **CT used** | radiotherapy planning CT | diagnostic chest CT | PET/CT CT (66%) or diagnostic CT |
| **Slice thickness** (median) | 3 mm | 1.25 mm | 5 mm |
| **Sharp-kernel scans** | 0% | 52% | 1% |
| **Contrast-enhanced** | 22% | 56% | 29% |
| **Clinical model** | age, sex, stage, histology, tumor volume | age, sex, pathological T and N | age, sex, stage IIIA/IIIB, performance status |
| **Analysis set** | **406** patients, 359 deaths | **202** patients, 63 deaths | **172** patients, 132 deaths |

> [!NOTE]
> **How to read it.** The three cohorts differ in country, treatment, disease stage and, above all, in **how the
> scans were made**. Radiogenomics stands out: thin slices, sharp "lung" reconstructions, mostly with contrast.
> That makes the test hard but realistic: a model that works across all three would likely work elsewhere.

---

## 4. Workflow

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/workflow-dark.svg">
  <img src=".github/workflow-light.svg" alt="Study workflow: 1 data from TCIA (Lung1 422, Radiogenomics 211, ACRIN 6668 251 patients); 2 one pretreatment CT per patient by written rules; 3 TotalSegmentator segmentation; 4 five measurements plus contrast and arm checks; 5 Cox model developed in Lung1 (p = 0.0046, C-index 0.584 to 0.597); 6 model fixed on 23 December 2026; 7 external test with the model unchanged: Radiogenomics HR 2.45 (0.83-7.25), p = 0.10, not met; ACRIN 6668 blind HR 0.69 (0.34-1.40), p = 0.31, not met" width="100%">
</picture>

| Step | What happens | Why it is done this way |
|:-:|---|---|
| **1** | The three collections are downloaded from TCIA with their clinical data. | Public data make every step checkable by anyone. |
| **2** | One pretreatment chest CT is chosen per patient by a **written rule** applied by a script, then converted to NIfTI in Hounsfield units. | Choosing scans by hand could, even unintentionally, favor the result. The rules were fixed before outcomes were analyzed. |
| **3** | TotalSegmentator outlines lungs, every vertebra, heart, aorta, humerus, skeletal muscle and fat. No mask is edited by hand. | Nobody's judgment can change the numbers. |
| **4** | Five measurements are computed (section 5), plus a **contrast check** (aortic blood > 100 HU) and an **arm-position check**. | Contrast brightens muscle and bone; arms beside the body add arm tissue to the chest slice. |
| **5** | In **Lung1 only**, a Cox survival model learns how much the measurements add to the clinical factors. | Development uses one cohort, so the other two remain truly external. |
| **6** | The weights and the Lung1 means and SDs are written to one file and **never changed again**. The test and its success rule are written down at the same time. | A model that can be adjusted after seeing the test data is not being tested. |
| **7** | The file is applied unchanged to the two external cohorts. | This is what a hospital adopting the model would do. |

> [!TIP]
> **What it means.** Steps 1–4 are identical for every patient in every cohort; the measurement code does not
> know which cohort a scan came from. Everything learned from Lung1 is frozen at step 6, so step 7 can only test it,
> not improve it. Every step with exact thresholds: **[docs/METHODS.md](docs/METHODS.md)**.

### The same workflow on real data

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/workflow-dark.svg">
  <img src="docs/images/workflow-light.svg" width="100%" alt="The study in four steps. a: one pretreatment chest CT per patient; Lung1, 406 of 422 analyzed, to build the score; Radiogenomics, 202 of 211, to test it; ACRIN 6668, 172 of 251, to test it blind. b: software outlines fat, muscle, lungs and spine on real CT of patient LUNG1-001 and takes five measurements. c: hazard ratios of the five measurements in Lung1; together p = 0.0046, C-index 0.584 to 0.597. The model was fixed on 23 December 2026. d: the same score in new patients: Radiogenomics 2.45, 0.83 to 7.25, and ACRIN 6668 0.69, 0.34 to 1.40; not met in either.">
</picture>

> [!NOTE]
> **How to read it.** **(a)** Each bar is one cohort; the pale end shows the patients who had to be left out. **(b)** The
> dashed line marks the T4 level, where muscle and fat are measured. **(c)** Each dot is one measurement; left of the
> dashed line means that more of it went with longer survival. **(d)** The fixed score in new patients; this time the
> hoped-for side is the right, because a higher score should mean a higher risk.

> [!TIP]
> **What it means.** The thick line is the heart of the study. Above it, the model was allowed to learn. Below it, the
> model could only be tested.

### Patient flow

![Patient flow](figures/fig1_flow.png)

> [!NOTE]
> **How to read it.** Each column follows one cohort from all patients in the clinical file down to the analysis
> set (gray). Side boxes give each exclusion and its count; the same rules apply in every cohort, in this order:
> an eligible CT exists → all five measurements could be made → arms up at T4 → usable survival data (Lung1 also
> needs the tumor volume). The bottom band shows the order of the study.

> [!TIP]
> **What it means.** 873 CTs were segmented and 780 patients analyzed. ACRIN 6668 lost the most patients (52) to
> the arm rule because 70% of its CTs came from PET/CT, where patients often keep their arms down.

---

## 5. Measurements

![The five measurements on real CT images](figures/fig2_measurements.png)

> [!NOTE]
> **How to read it.** **(a)** Coronal view of a Lung1 patient: blue is the lung outline used for emphysema; the
> dashed line is the T4 mid-slice where muscle and fat are measured; the inset shows the T4 vertebral body
> (green) on a sagittal view. **(b)** The T4 mid-slice with the arms raised: red = skeletal muscle, yellow =
> subcutaneous and chest-wall fat, green = vertebral-body core for bone density. **(c)** A patient with the arms
> down: the humerus (pink) lies in the slice, so arm muscle and fat would be counted as chest tissue; such scans
> are excluded. **(d)** Key with the exact Hounsfield-unit (HU) windows. As in radiology, the patient's right is on the left
> side of every scan on this page.

| Measurement | Exact definition | Clinical meaning | Lung1 median |
|---|---|---|---:|
| **Emphysema** | % of lung voxels below −950 HU (tumor + 5 mm excluded); used as log(1 + %) | destroyed lung tissue, COPD | 0.9% |
| **Muscle area** | skeletal muscle voxels between −29 and +150 HU on the T4 mid-slice, in cm² | muscle mass (sarcopenia) | 164 cm² |
| **Muscle attenuation** | mean HU of those muscle voxels | fat infiltration of muscle (myosteatosis): lower = fattier | 34 HU |
| **Fat area** | subcutaneous and chest-wall fat between −190 and −30 HU on the T4 slice, in cm² | energy reserve | 138 cm² |
| **Bone attenuation** | median HU of each vertebral-body core (eroded 2 mm), averaged over all fully imaged T1–T12 | bone density (osteoporosis) | 154 HU |

> [!TIP]
> **Why T4 and not L3?** Body-composition research usually measures at the third lumbar vertebra (L3), but a chest
> CT often stops above it: L3 was fully imaged in only **3%** of Lung1 scans and 9% of Radiogenomics scans. T4 is
> inside almost every chest CT, so a T4 method can be used on the scans patients actually have.

> [!WARNING]
> **Why contrast and arm position are checked.** Intravenous contrast raises the HU of muscle and bone. DICOM
> headers are unreliable for this: no Lung1 header recorded contrast, yet the images showed 94 enhanced scans.
> Contrast is therefore detected from the image (aortic blood > 100 HU) and entered in every model. Arms-down scans
> (humerus > 0.5 cm² on the T4 slice) are excluded, because arm tissue would inflate muscle and fat.

<details>
<summary><b>Quality control of the segmentation</b></summary>

![Dice against manual contours](figures/figS2_dice.png)

Lung1 comes with manual radiotherapy contours. Agreement with TotalSegmentator (Dice, 1 = perfect overlap):
lungs 0.97, spinal cord 0.85, heart 0.82, esophagus 0.79 (median). One complete failure (LUNG1-246) does not enter
the analysis set. All 12 Lung1 values beyond 3 SD were reviewed on the images before the model was fixed, and a
sensitivity analysis excluded them.

</details>

---

## 6. Model and test

**Development.** In Lung1, three nested Cox models were fitted: clinical factors only (M0); plus tumor volume and
contrast (M1); plus the five measurements (M2). A likelihood-ratio test of M2 against M1 asks whether the
measurements add information. The C-index (0.5 = chance, 1 = perfect ranking of who dies first) was corrected
for optimism by bootstrap.

**The score.** The five M2 weights combine the measurements into one number:

```text
score = Σ  weight × (measurement − Lung1 mean) / Lung1 SD
```

| Measurement | Weight (log HR per SD) | HR per SD in Lung1 | Direction |
|---|---:|---:|---|
| Emphysema | −0.058 | 0.94 | more emphysema, slightly *lower* hazard (unexpected; CI includes 1) |
| Muscle area | −0.153 | 0.86 | more muscle, lower hazard |
| Muscle attenuation | −0.143 | 0.87 | leaner muscle, lower hazard |
| Fat area | −0.055 | 0.95 | more fat, lower hazard |
| Bone attenuation | −0.117 | 0.89 | denser bone, lower hazard |

> [!NOTE]
> **How to read it.** A higher score means a higher predicted risk of death. The Lung1 means and SDs are used in
> every cohort; a hospital using a fixed model would not re-standardize to its own patients.

**The prespecified test.** In each external cohort, the score is added as one variable to that cohort's own
clinical model (plus the contrast flag) and tested with a 1-degree-of-freedom likelihood-ratio test.
Success required **p < 0.05 and HR > 1**, both together.

> [!WARNING]
> **Transparency.** The model file and test script were fixed on 2026-12-23, before ACRIN 6668 outcomes were
> analyzed; checksums are in [`model/SHA256SUMS`](model/SHA256SUMS) and the timeline in the dated
> [protocol log](docs/protocol_log.md). Checksums prove the files are unchanged, not when they were made.
> Radiogenomics outcomes had been analyzed with the development code before the model was fixed, so
> **ACRIN 6668 is the only blind test**. Two decisions came after the first Lung1 results had been seen: how contrast is
> handled, and the exclusion of arms-down scans. Both were made before any ACRIN 6668 outcome was analyzed
> ([every change, with dates](docs/METHODS.md#12-changes-to-the-plan-and-why)).

---

## 7. Results

### 7.1 Development in Lung1

| Model | Apparent C-index | Optimism-corrected C-index |
|---|---:|---:|
| M0 clinical | 0.558 | 0.532 |
| M1 + tumor volume + contrast | 0.606 | 0.584 |
| **M2 + five measurements** | 0.624 | **0.597** |

> [!IMPORTANT]
> **Key result.** Together the measurements improved the model (χ² = 16.9, 5 df, **p = 0.0046**), but no single
> measurement reached p < 0.05 on its own and the gain in C-index was small (about 1.3 points).

> [!TIP]
> **What it means.** The signal is spread thinly across correlated measurements, which is typical of body
> composition. Even inside Lung1 the score was expected to be about 20% weaker in new patients (optimism-corrected
> calibration slope 0.80). The signal held when arms-down scans were included (p = 0.015), when outliers were
> removed (0.019) and in complete cases (0.028), but not in the 91 contrast-enhanced scans (p = 0.64): a first hint
> that contrast may change how the measurements behave. Before the arms-down rule was added,
> the outlier check gave p = 0.045 and the complete-case check 0.078, so they depend partly on that rule.

### 7.2 External validation

![External validation](figures/fig4_validation.png)

> [!NOTE]
> **How to read it.** **(a)** The C-index of each cohort's clinical model (vertical bar) and with the score added
> (dot); the further right the dot moves, the more the score helps. **(b)** The prespecified test: hazard ratio per
> unit of the fixed score with 95% CI; success needed the whole interval above 1. **(c)** Left: the gain in
> C-index with its confidence interval. Right: the slope of the score, where 1 means "as strong as in Lung1" and 0
> means "no effect"; filled dots are prespecified, hollow dots post hoc.

| | Radiogenomics | ACRIN 6668 (blind) |
|---|:---:|:---:|
| Patients / deaths | 202 / 63 | 172 / 132 |
| HR per unit of score (95% CI) | 2.45 (0.83–7.25) | 0.69 (0.34–1.40) |
| HR per SD of score | 1.31 | 0.88 |
| Likelihood-ratio p | 0.10 | 0.31 |
| C-index, clinical → + score | 0.717 → 0.718 | 0.606 → 0.611 |
| Gain in C-index (95% CI) | +0.002 (−0.010 to +0.026) | +0.005 (−0.005 to +0.026) |
| Prespecified criterion | ![not met](https://img.shields.io/badge/-not%20met-CF222E) | ![not met](https://img.shields.io/badge/-not%20met-CF222E) |

> [!IMPORTANT]
> **Key result.** The fixed score added no measurable prognostic information in either external cohort. In
> Radiogenomics the estimate is above 1, as hoped, but too uncertain (p = 0.10); in ACRIN 6668, the blind test,
> it is **below** 1 (HR 0.69), against the hoped direction, and its interval includes 1. No prespecified sensitivity analysis (arms-down scans included, PET/CT
> only, diagnostic CT only, lossy-compressed scans excluded) met the criterion.

> [!TIP]
> **What it means.** Radiogenomics was small: with 63 deaths it had only **31% power** to detect an effect 80% as
> large as in Lung1, so on its own it cannot decide. ACRIN 6668 had **63% power** and its estimate
> was still below 1, which makes it the more informative test. One "unit" of score is large (the score's SD is about 0.3), so the
> per-SD hazard ratios (1.31 and 0.88) give a fairer sense of size.

<details>
<summary><b>Each measurement in the external cohorts</b></summary>

Hazard ratio per Lung1 SD in the adjusted model; ✅ = same direction as in Lung1.

| Measurement | Lung1 | Radiogenomics | | ACRIN 6668 | |
|---|---:|---|:-:|---|:-:|
| Emphysema | 0.94 | 0.92 (0.70–1.22) | ✅ | 1.11 (0.87–1.41) | ❌ |
| Muscle area | 0.86 | 0.77 (0.56–1.07) | ✅ | 0.99 (0.77–1.27) | ✅ |
| Muscle attenuation | 0.87 | 0.83 (0.61–1.13) | ✅ | 0.97 (0.77–1.23) | ✅ |
| Fat area | 0.95 | 0.70 (0.50–0.98) | ✅ | 0.90 (0.74–1.10) | ✅ |
| Bone attenuation | 0.89 | 1.06 (0.86–1.31) | ❌ | 1.21 (1.01–1.45) | ❌ |

Muscle and fat keep their direction; **bone attenuation points the other way in both external cohorts**, and because it
carries the third-largest weight it weakens the score. On the Lung1 scale, average Radiogenomics muscle
attenuation sits **1.85 SD** above Lung1. Differences between the scans probably contribute, but the patients differ too.

</details>

### 7.3 The scans themselves differ

Back to the puzzle of [the two patients](#two-patients-one-puzzle): is it the patient or the scan? Here are all 780
patients, split by how their scan was made.

![Measurements by cohort and scan type](figures/fig3_markers.png)

> [!NOTE]
> **How to read it.** Raw values in their own units. Each box is one cohort and scan type: hollow = unenhanced
> (or soft kernel in panel a), filled = contrast-enhanced (or medium/sharp kernel). The line is the median
> (printed above), the box the interquartile range, whiskers the 5th–95th percentile, dots individual patients,
> and n is printed under each box. Panel a uses a log scale.

| Panel | Observation | Explanation |
|:-:|---|---|
| **a** | In Radiogenomics, median emphysema **12.2%** on sharp kernels vs **0.14%** on soft kernels | sharp kernels add image noise, which can push normal lung below the −950 HU threshold; the pattern did not repeat in the other two cohorts |
| **c** | Muscle attenuation higher with contrast in every cohort: Lung1 33 → 42, Radiogenomics 44 → 52, ACRIN 37 → 41 HU | iodine in the blood of the muscle; the difference exceeds one Lung1 SD (6.9 HU) in Lung1 and Radiogenomics |
| **e** | Bone attenuation higher in both external cohorts; contrast raises it in two cohorts, lowers it in one | uncalibrated bone HU depends on scanner, kernel and contrast together |
| **b, d** | Muscle and fat areas shift less; Radiogenomics muscle area is lower | in 57% of Radiogenomics scans the body was cut off at the image edge (median 136 vs 151 cm²) |

> [!TIP]
> **What it means.** A weight learned on Lung1's soft-kernel, mostly unenhanced planning CTs meets values on
> other protocols that it never saw. The contrast flag in the model may not fully correct this, because the size of
> the shift can also depend on kernel, timing and scanner. So for the two patients, the dye may explain part of the
> difference; only scanning the same person both ways could settle it.

> [!CAUTION]
> These are **associations** in cohorts that also differ in treatment, era and case mix. In Radiogenomics, kernel,
> slice thickness and inspiration were intertwined, so the emphysema difference cannot be assigned to the kernel
> alone.

### 7.4 Exploratory pooled analysis

![Pooled forest plot](figures/fig5_forest.png)

> [!NOTE]
> **How to read it.** Each panel is one measurement. Dots: hazard ratio per SD **within** each cohort. Diamonds:
> all cohorts analyzed together, each with its own baseline risk and its own scale ("Pooled, no Lung1" uses only
> the two external cohorts). A hazard ratio below 1 means longer survival with more of the measurement.

> [!TIP]
> **What it means.** This asks a different question from the fixed model: *within* each hospital, do patients
> with more muscle live longer? The five measurements were jointly associated with survival with Lung1 included
> (p = 0.0027) but not in the external cohorts alone (p = 0.087): by the rule written down before this analysis, **no
> evidence of a signal outside Lung1**. Muscle area, muscle attenuation and fat point
> below 1 almost everywhere; bone attenuation goes in different directions (I² = 72%). Local recalibration might
> work better than a fixed model.

> [!WARNING]
> This analysis was planned **after** the external results were known. It is a hypothesis for future work, not a
> validation.

<details>
<summary><b>Sensitivity analyses and post hoc checks</b></summary>

![Sensitivity analyses](figures/figS3_sensitivity.png)

**(a)** The Lung1 test under each sensitivity analysis. **(b)** The fixed score in the external cohorts under each
prespecified sensitivity analysis (filled) and post hoc subset (hollow, dashed).

- **Seven post hoc subsets**, no correction for multiplicity. One reached nominal p < 0.05 (Radiogenomics with
  complete clinical data, n = 158, HR 3.31, p = 0.043); with seven tries, one such result can easily arise by chance.
- **Arms-down patients** in Lung1 lived much shorter (median 312 vs 573 days, p < 0.001), possibly because they were
  too ill to raise their arms; there was no such difference in the external cohorts.
- **Contrast detection:** image-based flag vs DICOM header agreement κ = 0.79 (Radiogenomics) and 0.64 (ACRIN).
- **Coronary calcium** (secondary) predicted death in Lung1 (HR 1.17 per SD) but not externally.

</details>

Every figure and table, in full: **[docs/RESULTS.md](docs/RESULTS.md)** · raw reports: **[results/](results/)**

---

## 8. Interpretation

| | Message | Detail |
|:-:|---|---|
| 🧭 | **The negative result is the finding** | A fixed automated body-composition score did not transfer to new centers. ACRIN 6668, blind and reasonably powered, is the informative test. |
| 🖥️ | **Acquisition is part of the measurement** | Values differed with kernel, contrast, field of view and arm position, sometimes by more than one Lung1 SD. All of these are decided when the scan is made. This does not prove that they caused the failure. |
| 🫀 | **Body composition still matters** | The study does not show that muscle or fat are unimportant; it shows that one fixed score should not be assumed to transfer between hospitals. |
| ✅ | **Before clinical use** | Record kernel, contrast and positioning; prefer soft-kernel, arms-up, full-field-of-view reconstructions; recalibrate locally; validate on local data. |

---

## 9. Installation and usage

The **`ctbodycomp`** package measures the five markers on a new CT **exactly as in the study** (a test checks that
the code is identical) and applies the fixed model.

```bash
git clone https://github.com/hash123shaikh/ct-bodycomp-nsclc.git && cd ct-bodycomp-nsclc
pip install -e ".[segment,test]"   # omit "segment" to score existing measurements only
pytest                             # reproduces the study's score distributions
```

**Try it with nothing to install:** the [interactive website](https://hash123shaikh.github.io/ct-bodycomp-nsclc/) computes the same score in your browser ([how it works](web/README.md)).

**Try it in one minute**, with no scan and no GPU. This scores one patient of the study:

```python
import pandas as pd
from ctbodycomp import score

patients = pd.read_csv("data/ct_measurements_all.csv")
one = patients[patients.patient_id == "LUNG1-001"]
print(score(one)[["patient_id", "score"]])   # 0.049975; the Lung1 average is 0
```

| Task | Command |
|---|---|
| Measure one CT (NIfTI, HU), running segmentation first | `ctbodycomp measure ct.nii.gz segs/patient001 --segment --out patient001.json` |
| Score a table of patients | `ctbodycomp score my_measurements.csv --out my_scores.csv` |
| Score the study's own measurements | `ctbodycomp score data/ct_measurements_all.csv --out scores.csv` |

```python
from ctbodycomp import load_model, score
from ctbodycomp.measure import segment, measure

segment("ct.nii.gz", "segs/patient001")       # four TotalSegmentator tasks
f = measure("ct.nii.gz", "segs/patient001")    # five markers, contrast flag, arm position
model = load_model()                           # checks the model file's checksum
```

<details>
<summary><b>Score the whole study, without the arms-down scans</b></summary>
<br>

Arm positions are in a separate file. Join them first; otherwise, scans with the arms down are scored too, and nothing
warns you.

```python
import pandas as pd
from ctbodycomp import score

keys = ["dataset", "patient_id"]
m = pd.read_csv("data/ct_measurements_all.csv")
arms = pd.read_csv("data/arm_position.csv")[keys + ["arms_down_t4"]]
scored = score(m.merge(arms, on=keys))
print(scored.groupby("dataset").score_usable.sum())   # acrin 185, lung1 407, radiogenomics 202
```

The main analysis has 780 of these 794 patients: 13 had no usable survival data and one had no tumor volume.

</details>

> [!TIP]
> **Validating the model on your own cohort:** measure your CTs, apply the same exclusions (all five measurements
> present, arms up), compute the score, add it to your clinical Cox model and test it with a likelihood-ratio test.

> [!CAUTION]
> **Research use only.** The model did not meet its prespecified criterion on external data; do not use it for
> patient care. The TotalSegmentator tasks `tissue_types` and `coronary_arteries` need a license from its
> authors, free for academic use.

---

## 10. Reproducibility

The statistics can be checked **without re-segmenting anything**: per-patient measurements are in
[`data/`](data/). Clinical data and outcomes are not redistributed; download them from TCIA and join on
`patient_id`. Each folder has its own guide.

| Folder | Contents |
|---|---|
| [`src/ctbodycomp/`](src/ctbodycomp/) | installable package: measurement, fixed model, command-line tool |
| [`scripts/`](scripts/) | the exact study code: `1_data_prep` → `2_measurement` → `3_analysis` → `4_figures` (one later change: the CT pictures of Figure 2 were flipped to the radiology view) |
| [`model/`](model/) | the fixed model file and checksums |
| [`data/`](data/) | per-patient measurements, arm position, analysis sets, acquisition summary, data dictionary |
| [`results/`](results/) | every result report, labeled prespecified, exploratory or post hoc |
| [`figures/`](figures/) | the figures on this page |
| [`docs/`](docs/) | [detailed methods](docs/METHODS.md), [results walk-through](docs/RESULTS.md), [dated protocol log](docs/protocol_log.md) |
| [`web/`](web/) | the [interactive website](https://hash123shaikh.github.io/ct-bodycomp-nsclc/), made from the files of this repository |
| [`tests/`](tests/) | reproduction tests, run automatically on every push |

**Software:** Python 3.11 · TotalSegmentator 2.18.0 · nnU-Net v2 · PyTorch 2.6 · lifelines 0.30 · pandas ·
numpy · scipy · nibabel · matplotlib ([`environment.yml`](environment.yml)).

**Versions:** what changed in each one is in [`CHANGELOG.md`](CHANGELOG.md). Data, model and results are the same in all of them.

---

## 11. Research competencies demonstrated

| Area | Evidence in this repository |
|---|---|
| **Quantitative medical image analysis** | automated segmentation and measurement on 873 CTs from three collections ([`extract.py`](scripts/2_measurement/extract.py)) |
| **Study design** | development, fixed model, blind external test, dated decision log ([`protocol_log.md`](docs/protocol_log.md)) |
| **Survival statistics** | Cox models, likelihood-ratio tests, optimism-corrected C-index, calibration, power ([`3_analysis/`](scripts/3_analysis/)) |
| **Critical evaluation** | explanation of a negative result: acquisition, positioning, case mix ([`posthoc_round1.md`](results/posthoc_round1.md)) |
| **Research software** | installable package, reproduction tests, continuous integration ([`src/`](src/ctbodycomp/), [`tests/`](tests/)) |

---

## 12. Data sources, licenses and limitations

| Collection | DOI | License |
|---|---|---|
| NSCLC-Radiomics (Lung1) | [10.7937/K9/TCIA.2015.PF0M9REI](https://doi.org/10.7937/K9/TCIA.2015.PF0M9REI) | CC BY-NC 3.0 |
| NSCLC Radiogenomics | [10.7937/K9/TCIA.2017.7hs46erv](https://doi.org/10.7937/K9/TCIA.2017.7hs46erv) | CC BY 3.0 |
| ACRIN-NSCLC-FDG-PET (ACRIN 6668) | [10.7937/tcia.2019.30ilqfcl](https://doi.org/10.7937/tcia.2019.30ilqfcl) | CC BY 3.0 |

Code: [MIT](LICENSE). Derived data, model, results and figures: [CC BY-NC 4.0](LICENSE-DATA), because they derive
in part from Lung1.

> [!CAUTION]
> **Limitations.**
> - One CT per patient; segmentations were checked against manual organ contours and by review of outliers in
>   Lung1, not reader-verified in every scan.
> - Bone attenuation is uncalibrated (no phantom) and affected by contrast and kernel.
> - The external cohorts are modest (63 and 132 deaths), with limited power.
> - The cohorts differ in treatment, era and scanner as well as protocol, so acquisition effects cannot be fully
>   separated from case mix.
> - Coronary calcium was measured on non-gated scans and only as a secondary marker.

<details>
<summary><b>Glossary</b></summary>

| Term | Meaning |
|---|---|
| **HU** (Hounsfield unit) | CT brightness scale: air −1000, fat about −100, water 0, muscle +30 to +60, bone +200 and up |
| **Kernel** | the filter used to build the image; *soft* kernels are smooth, *sharp* (lung, bone) kernels are crisp but noisier |
| **Hazard ratio (HR)** | how the risk of death changes per unit of a variable; 1 = no effect, > 1 = higher risk |
| **C-index** | probability that the model gives the higher risk to the patient who dies first; 0.5 = chance |
| **Optimism correction** | adjusting performance for the fact that the model was fitted on the same data |
| **Likelihood-ratio test** | does adding variables improve the fit more than chance would? |
| **Calibration slope** | strength of a fixed score in new data; 1 = as expected, 0 = no effect |
| **Prespecified / post hoc** | decided before / after seeing the results |

</details>

---

## 13. Citation

The manuscript is in preparation. Until it is published, please cite this repository (GitHub's
**Cite this repository** button uses [`CITATION.cff`](CITATION.cff)):

```text
Shaikh H. ct-bodycomp-nsclc: external validation of an automated CT body-composition and emphysema
prognostic model in non-small cell lung cancer across three public cohorts. GitHub repository, 2026.
https://github.com/hash123shaikh/ct-bodycomp-nsclc
```

Please also cite [TotalSegmentator](https://doi.org/10.1148/ryai.230024) (Wasserthal et al., *Radiology:
Artificial Intelligence*, 2023) and the TCIA collections above.

---

<p align="center">
  <b>Hasan Shaikh</b> · Department of Computer Science and Engineering, Aligarh Muslim University, India<br>
  Questions and collaboration: please open a <a href="https://github.com/hash123shaikh/ct-bodycomp-nsclc/issues">GitHub issue</a>.
</p>
