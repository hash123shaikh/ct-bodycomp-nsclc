<p align="center">
  <img src=".github/banner.png" alt="ct-bodycomp-nsclc: automated muscle, fat and bone measurement on the staging chest CT" width="100%">
</p>

<p align="center">
  <a href="https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml"><img src="https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="python 3.10+">
  <img src="https://img.shields.io/badge/segmentation-TotalSegmentator-009090" alt="TotalSegmentator">
  <img src="https://img.shields.io/badge/data-TCIA%20(public)-5B5FC7" alt="TCIA public data">
  <img src="https://img.shields.io/badge/reporting-TRIPOD%2BAI-C4661A" alt="TRIPOD+AI">
  <img src="https://img.shields.io/badge/code-MIT-2EA44F" alt="MIT license">
  <img src="https://img.shields.io/badge/data-CC%20BY--NC%204.0-lightgrey" alt="CC BY-NC 4.0">
</p>

<h3 align="center">External validation of an automated CT body-composition model in non-small cell lung cancer</h3>

<p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#key-findings">Key findings</a> ·
  <a href="#study-design">Study design</a> ·
  <a href="#results">Results</a> ·
  <a href="#interpretation">Interpretation</a> ·
  <a href="#installation-and-usage">Usage</a> ·
  <a href="#reproducibility">Reproducibility</a> ·
  <a href="#citation">Citation</a>
</p>

---

## Overview

Every patient with lung cancer has a staging CT. Beyond the tumor, that scan records the patient's **skeletal
muscle, fat, bone and lungs**, and automated segmentation can now measure all of them at no extra cost or
radiation. Many single-center studies link these measurements to survival, and they are moving toward clinical
reporting.

This project tests what must be true before that happens:

> **Research question.** Does a survival model built from automated CT body-composition measurements in one
> cohort keep its value, unchanged, in patients and scans from other centers?

A model was developed in one public cohort, **fixed before testing**, and applied without change to two external
public cohorts, one of them a blind test. The repository contains everything needed to check or extend the work:
code, the fixed model, per-patient measurements, every result report and a dated decision log.

> [!IMPORTANT]
> **The model did not transfer.** It met its prespecified success criterion in neither external cohort. The
> automated measurements themselves shifted with reconstruction kernel, contrast, field of view and arm
> position, which are acquisition choices made in the CT department.

---

## Key findings

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/findings-dark.svg">
  <img src=".github/findings-light.svg" alt="Key findings: development C-index 0.584 to 0.597 (p = 0.0046); external test not met (Radiogenomics HR 2.45, 0.83–7.25; ACRIN 6668 HR 0.69, 0.34–1.40); median emphysema 12.2% on sharp vs 0.14% on soft kernels in Radiogenomics" width="100%">
</picture>

1. **Development (Lung1, n = 406).** The five measurements jointly improved a clinical survival model
   (likelihood-ratio p = 0.0046), but only modestly: optimism-corrected C-index 0.584 → 0.597.
2. **External validation.** The fixed score added no measurable information in NSCLC Radiogenomics (HR 2.45,
   95% CI 0.83–7.25; p = 0.10) or in the blind ACRIN 6668 test (HR 0.69, 0.34–1.40; p = 0.31).
3. **Acquisition effects.** The same software returned systematically different values by scan protocol, for
   example median emphysema 12.2% on sharp versus 0.14% on soft kernels in Radiogenomics, and higher muscle
   attenuation on contrast-enhanced scans in all three cohorts.
4. **Implication.** Automated body-composition models need protocol documentation, local recalibration and local
   validation before clinical use.

---

## Study design

```mermaid
flowchart LR
    A["TCIA download<br/>3 public NSCLC cohorts"]:::data --> B["One pretreatment CT<br/>per patient (written rules)"]:::data
    B --> C["TotalSegmentator<br/>4 segmentation tasks"]:::proc
    C --> D["5 measurements<br/>+ contrast and arm checks"]:::proc
    D --> E["Cox model<br/>developed in Lung1"]:::dev
    E --> F["Model fixed<br/>2026-12-23"]:::fix
    F --> G["Radiogenomics<br/>external test"]:::rg
    F --> H["ACRIN 6668<br/>blind external test"]:::ac
    classDef data fill:#EEF1F4,stroke:#5E6A71,color:#1f2328
    classDef proc fill:#E6F4F4,stroke:#009090,color:#1f2328
    classDef dev fill:#009090,stroke:#006d6d,color:#ffffff
    classDef fix fill:#1f2328,stroke:#1f2328,color:#ffffff
    classDef rg fill:#C4661A,stroke:#9a4f12,color:#ffffff
    classDef ac fill:#5B5FC7,stroke:#44489f,color:#ffffff
```

| Role | Cohort | Setting | Treatment | Patients | Deaths |
|---|---|---|---|---:|---:|
| Development | NSCLC-Radiomics (Lung1) | Maastricht, Netherlands | radiotherapy | 406 | 359 |
| External test 1 | NSCLC Radiogenomics | Stanford / Palo Alto VA, USA | surgery | 202 | 63 |
| External test 2 (blind) | ACRIN 6668 | US multicenter trial | chemoradiotherapy | 172 | 132 |

**Measurements.** All are automatic, with no manual editing.

<table>
<tr>
<td width="52%"><img src="figures/fig2_measurements.png" alt="The measurements on real CT images"></td>
<td>

| Measurement | Definition |
|---|---|
| Emphysema | % of lung below −950 HU |
| Muscle area | skeletal muscle (−29 to 150 HU) on the T4 slice |
| Muscle attenuation | mean HU of that muscle |
| Fat area | subcutaneous and chest-wall fat (−190 to −30 HU) at T4 |
| Bone attenuation | vertebral-body core, mean over T1–T12 |

The T4 level is used because L3, the usual level, was fully imaged in only 3% of Lung1 chest CTs. Scans with
the **arms down** (humerus in the T4 slice) are detected automatically and excluded, because arm muscle and fat
would inflate the values (panel c).

</td>
</tr>
</table>

**Prespecified test.** The model weights and Lung1 scaling were saved and fixed on 2026-12-23, together with the
test script, before the ACRIN 6668 outcomes were analyzed. In each external cohort the score is added to that
cohort's clinical model; success requires **likelihood-ratio p < 0.05 and HR > 1**.

> [!NOTE]
> **Transparency.** Radiogenomics outcomes had been analyzed with the development code before the model was
> fixed, so ACRIN 6668 is the only blind test. All protocol changes are dated in the
> [protocol log](docs/protocol_log.md); pooled and post hoc analyses are labeled as such.

Full methods with exact definitions: **[docs/METHODS.md](docs/METHODS.md)**.

---

## Results

### External validation

![External validation](figures/fig4_validation.png)

**(a)** C-index of each cohort's clinical model (bar) and with the score added (dot). **(b)** Hazard ratio per
unit of the fixed score, the prespecified test. **(c)** Gain in C-index, and the slope of the score (1 = as strong
as in Lung1, 0 = no effect).

| | Lung1 (development) | Radiogenomics | ACRIN 6668 (blind) |
|---|:---:|:---:|:---:|
| Patients / deaths | 406 / 359 | 202 / 63 | 172 / 132 |
| HR per unit of score (95% CI) | (fitted) | 2.45 (0.83–7.25) | 0.69 (0.34–1.40) |
| Likelihood-ratio p | 0.0046 | 0.10 | 0.31 |
| C-index, clinical → + score | 0.584 → 0.597\* | 0.717 → 0.718 | 0.606 → 0.611 |
| Prespecified criterion | | ![not met](https://img.shields.io/badge/-not%20met-C4661A) | ![not met](https://img.shields.io/badge/-not%20met-5B5FC7) |

\* optimism-corrected. Radiogenomics had 31% power for an effect 80% as large as in Lung1, ACRIN 6668 had 63%;
the ACRIN estimate points in the opposite direction.

### Measurement differences between cohorts and protocols

![Measurements by cohort and scan type](figures/fig3_markers.png)

Hollow boxes are unenhanced scans (soft kernel in panel a); filled boxes are contrast-enhanced scans (medium or
sharp kernel in panel a).

- **Emphysema depends on the kernel (a):** 12.2% on sharp vs 0.14% on soft kernels in Radiogenomics.
- **Muscle attenuation depends on contrast (c):** higher on enhanced scans in every cohort (Lung1 33 → 42 HU),
  a shift larger than one Lung1 SD.
- **Bone attenuation (e)** is much higher in both external cohorts than in Lung1, and it was the marker whose
  effect reversed in both external cohorts.

These are associations in cohorts that also differ in treatment and case mix, not proof of cause.

<details>
<summary><b>Exploratory pooled analysis</b> (not a validation)</summary>

![Pooled forest plot](figures/fig5_forest.png)

With each measurement standardized within its own cohort and a Cox model stratified by cohort, the five
measurements were jointly associated with survival when Lung1 was included (p = 0.0027) but not in the external
cohorts alone (p = 0.087). Muscle area, muscle attenuation and fat point toward longer survival almost
everywhere; bone attenuation is heterogeneous (I² = 72%). This suggests local recalibration as a hypothesis for
future work.

</details>

Every figure and table explained: **[docs/RESULTS.md](docs/RESULTS.md)** · raw reports: **[results/](results/)**.

---

## Interpretation

| | |
|---|---|
| **The negative result is the finding** | A fixed automated body-composition score did not transfer to new centers; ACRIN 6668 is the informative test. |
| **Acquisition matters** | Kernel, slice thickness, contrast, field of view and arm position moved the measured values by more than the differences the model relies on. |
| **Body composition still matters** | The study does not show that muscle or fat are unimportant; it shows that one fixed score should not be assumed to transfer. |
| **Before clinical use** | Record kernel, contrast and positioning; prefer soft-kernel, arms-up, full-field reconstructions; recalibrate and validate locally. |

---

## Installation and usage

The `ctbodycomp` package measures the five markers on a new CT **exactly as in the study** (a test checks that the
code is identical) and applies the fixed model.

```bash
git clone https://github.com/hash123shaikh/ct-bodycomp-nsclc.git && cd ct-bodycomp-nsclc
pip install -e ".[segment,test]"   # omit "segment" to score existing measurements only
pytest                             # reproduces the study's score distributions
```

```bash
ctbodycomp measure ct.nii.gz segs/patient001 --segment --out patient001.json   # one CT (NIfTI, HU)
ctbodycomp score data/ct_measurements_all.csv --out scores.csv                 # a table of patients
```

```python
from ctbodycomp import load_model, score
from ctbodycomp.measure import segment, measure

segment("ct.nii.gz", "segs/patient001")       # four TotalSegmentator tasks
f = measure("ct.nii.gz", "segs/patient001")    # five markers, contrast flag, arm position
```

> [!TIP]
> To validate the model on your own cohort: measure your CTs, apply the same exclusions (all five markers
> present, arms up), score them, and add the score to your clinical survival model.

> [!WARNING]
> **Research use only.** The model did not meet its prespecified criterion on external data. The TotalSegmentator
> `tissue_types` task requires a free academic licence from its authors.

---

## Reproducibility

The statistics can be checked without re-segmenting anything: per-patient measurements are in [`data/`](data/).
Clinical data and outcomes are not redistributed; download them from TCIA and join on `patient_id`.
The full pipeline, in run order, is described in [`scripts/`](scripts/).

```
ct-bodycomp-nsclc/
├── src/ctbodycomp/   installable package: measurement, fixed model, command-line tool
├── scripts/          exact study code: 1_data_prep → 2_measurement → 3_analysis → 4_figures
├── model/            the fixed model and checksums
├── data/             per-patient measurements and analysis sets (with data dictionary)
├── results/          all result reports (prespecified, exploratory, post hoc)
├── figures/          figures shown on these pages
├── docs/             detailed methods, results walk-through, dated protocol log
└── tests/            reproduction tests, run on every push
```

---

## Research competencies demonstrated

| Area | Evidence in this repository |
|---|---|
| Quantitative medical image analysis | automated segmentation and measurement on 873 CTs from three collections ([`extract.py`](scripts/2_measurement/extract.py)) |
| Study design | development, fixed model, blind external test, dated decision log ([`docs/protocol_log.md`](docs/protocol_log.md)) |
| Survival statistics | Cox models, likelihood-ratio tests, optimism-corrected C-index, calibration, power ([`3_analysis/`](scripts/3_analysis/)) |
| Critical evaluation | analysis of a negative result: acquisition, positioning, case mix ([`posthoc_round1.md`](results/posthoc_round1.md)) |
| Research software | installable package, reproduction tests, continuous integration ([`src/`](src/ctbodycomp/), [`tests/`](tests/)) |

---

## Data and licenses

| Collection | DOI | License |
|---|---|---|
| NSCLC-Radiomics (Lung1) | [10.7937/K9/TCIA.2015.PF0M9REI](https://doi.org/10.7937/K9/TCIA.2015.PF0M9REI) | CC BY-NC 3.0 |
| NSCLC Radiogenomics | [10.7937/K9/TCIA.2017.7hs46erv](https://doi.org/10.7937/K9/TCIA.2017.7hs46erv) | CC BY 3.0 |
| ACRIN-NSCLC-FDG-PET (ACRIN 6668) | [10.7937/tcia.2019.30ilqfcl](https://doi.org/10.7937/tcia.2019.30ilqfcl) | CC BY 3.0 |

Code: [MIT](LICENSE). Derived data, model, results and figures: [CC BY-NC 4.0](LICENSE-DATA), because they derive
in part from Lung1.

<details>
<summary><b>Limitations</b></summary>

- One CT per patient; segmentations were checked against manual organ contours and by review of outliers in
  Lung1, not reader-verified in every scan.
- Bone attenuation is uncalibrated (no phantom) and affected by contrast and kernel.
- The external cohorts are modest (63 and 132 deaths), with limited power.
- The cohorts differ in treatment, era and scanner as well as protocol, so acquisition effects cannot be fully
  separated from case mix.

</details>

---

## Citation

The manuscript is in preparation. Until it is published, please cite this repository (GitHub's
**Cite this repository** button uses [`CITATION.cff`](CITATION.cff)):

```text
Shaikh H. ct-bodycomp-nsclc: automated chest CT body composition and lung markers in non-small cell lung
cancer, external validation in three public cohorts. GitHub repository, 2026.
https://github.com/hash123shaikh/ct-bodycomp-nsclc
```

Please also cite [TotalSegmentator](https://doi.org/10.1148/ryai.230024) (Wasserthal et al., *Radiology:
Artificial Intelligence*, 2023) and the TCIA collections above.

---

<p align="center">
  <b>Hasan Shaikh</b> · Department of Computer Science and Engineering, Aligarh Muslim University, India<br>
  Questions and collaboration: please open a <a href="https://github.com/hash123shaikh/ct-bodycomp-nsclc/issues">GitHub issue</a>.
</p>

<p align="center"><sub>Developed with assistance from Claude (Anthropic) for programming and drafting. The author designed the study and verified all code, analyses and text.</sub></p>
