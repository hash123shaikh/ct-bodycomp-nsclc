<p align="center">
  <img src="assets/banner.png" alt="ct-bodycomp-nsclc: automated muscle, fat and bone segmentation on a staging chest CT" width="100%">
</p>

<p align="center">
  <a href="https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml"><img src="https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="python">
  <img src="https://img.shields.io/badge/segmentation-TotalSegmentator-0B7A75" alt="TotalSegmentator">
  <img src="https://img.shields.io/badge/data-TCIA%20public-5B5FC7" alt="TCIA">
  <img src="https://img.shields.io/badge/code-MIT-2EA44F" alt="MIT">
  <img src="https://img.shields.io/badge/data-CC%20BY--NC%204.0-lightgrey" alt="CC BY-NC 4.0">
</p>

<p align="center">
  <b><a href="#-the-story">The story</a></b> ·
  <b><a href="#-results-at-a-glance">Results</a></b> ·
  <b><a href="#-what-it-means">What it means</a></b> ·
  <b><a href="#-use-it">Use it</a></b> ·
  <b><a href="#-reproduce-it">Reproduce it</a></b> ·
  <b><a href="docs/METHODS.md">Full methods</a></b> ·
  <b><a href="docs/RESULTS.md">Full results</a></b> ·
  <b><a href="#-citation">Cite</a></b>
</p>

---

Every patient with lung cancer gets a staging CT. Doctors read it for the **tumor**, but the same scan also
shows the **patient**: how much muscle they have, how fatty that muscle is, their fat reserves, their bone
density and their emphysema. Software can now measure all of this automatically, at no extra cost and no extra
radiation.

So it is tempting to turn these measurements into a survival model. This project asks the question that comes
**before** anyone should use such a model in a clinic:

> ### *If a model is built from automated CT body composition in one hospital's patients, does it still work on another hospital's patients and scans?*

> [!IMPORTANT]
> **The answer here was no.** A model built in one cohort and **fixed before testing** did not meet its
> prespecified success criterion in either of two external cohorts. The same software also produced
> systematically different values on different scan protocols. This repository documents that result
> completely, including the code, the model file, the data and a dated log of every analysis decision.

---

## 📖 The story

### 1 · The question

Low muscle mass (sarcopenia), fatty muscle (myosteatosis), emphysema and low bone density have all been linked
with worse outcomes in lung cancer, mostly in **single-center** studies. Few have tested a **fixed** model on
**outside** data, and almost none ask whether the *scan itself* changes the numbers.

### 2 · What I built

An end-to-end, fully automated pipeline for **873 pretreatment chest CTs** from three public cohorts of
The Cancer Imaging Archive (TCIA):

```mermaid
flowchart LR
    A["📥 TCIA download<br/>3 public NSCLC cohorts"] --> B["🗂️ One CT per patient<br/>DICOM → NIfTI, rules logged"]
    B --> C["🧠 TotalSegmentator<br/>organs · vertebrae · tissue types"]
    C --> D["📏 5 measurements<br/>emphysema · T4 muscle area & HU<br/>T4 fat · vertebral bone HU"]
    D --> E["🙋 Arm position check<br/>arms-down scans excluded"]
    E --> F["📈 Cox model<br/>developed in Lung1"]
    F --> G["🔒 Model fixed<br/>2026-12-23"]
    G --> H["🧪 External test<br/>Radiogenomics · ACRIN 6668"]
```

**Reading the diagram, step by step:**

1. **📥 Download.** Three public lung cancer collections from TCIA, from three different settings
   (Dutch radiotherapy, US surgery, a US multicenter chemoradiotherapy trial).
2. **🗂️ One CT per patient.** Many patients have several scans. A written rule per cohort, applied by a script
   *before* any survival data were looked at, picks one pretreatment chest CT, so the choice cannot be tuned
   to the result.
3. **🧠 Segmentation.** TotalSegmentator, a public deep-learning model, outlines the lungs, every vertebra, the
   heart and aorta, muscle and fat. Nothing is drawn or corrected by hand, so the same scan always gives the same
   numbers.
4. **📏 Measurement.** Five numbers per patient (table below), plus a check of whether IV contrast was given
   (aortic blood above 100 HU), because contrast brightens muscle and bone.
5. **🙋 Arm position.** If the arms lie beside the body, arm muscle and fat fall into the chest slice and inflate
   the values. Those scans are detected automatically (humerus in the T4 slice) and excluded.
6. **📈 Model.** In Lung1 only, a Cox survival model learns how much each measurement adds to the usual clinical
   factors (age, sex, stage, histology, tumor volume). The five learned weights combine into one **CT score**.
7. **🔒 Fix.** The weights, plus the Lung1 means and SDs used to scale each measurement, are saved to one file
   that is never changed again. The test and its success rule are written down at the same time.
8. **🧪 Test.** The file is applied unchanged to the two other cohorts: does the score add anything to each
   cohort's own clinical model?

Every step, with exact definitions and thresholds: **[docs/METHODS.md](docs/METHODS.md)**.

<table>
<tr>
<td width="55%"><img src="figures/fig2_measurements.png" alt="Measurements on real CT"></td>
<td>

**The five measurements**, all automatic:

| | Measurement |
|---|---|
| 🫁 | **Emphysema**: % of lung below −950 HU |
| 💪 | **Muscle area** at the T4 vertebra |
| 🥩 | **Muscle attenuation** at T4 (lower = fattier) |
| 🧈 | **Subcutaneous and chest-wall fat** at T4 |
| 🦴 | **Vertebral bone attenuation**, T1–T12 |

T4 was chosen over the usual L3 because L3 is
often outside a chest CT (covered in only 3% of
Lung1 scans). Scans with the **arms down** were
excluded: arm tissue inflates T4 muscle and fat
(panel c).

</td>
</tr>
</table>

### 3 · The test, fixed in advance

![Patient flow](figures/fig1_flow.png)

*Who was analyzed. Each column follows one cohort from all patients down to the analysis set (gray). Side boxes
give every exclusion and its count; the same rules applied everywhere. The band at the bottom shows the order of
the study. ACRIN 6668 lost the most patients to the arm rule because 70% of its CTs came from PET/CT, where the
arms are often down.*

| Role | Cohort | Treatment | Patients | Deaths |
|---|---|---|---:|---:|
| 🟢 Development | NSCLC-Radiomics (Lung1), Netherlands | Radiotherapy | 406 | 359 |
| 🟠 External test 1 | NSCLC Radiogenomics, USA | Surgery | 202 | 63 |
| 🟣 External test 2 | ACRIN 6668, US multicenter trial | Chemoradiotherapy | 172 | 132 |

The model weights and the Lung1 scaling were saved to a file and **fixed on 2026-12-23**, together with the test
script, before the ACRIN 6668 outcomes were analyzed. The rule for success was set in advance:
**likelihood-ratio p < 0.05 and hazard ratio > 1**.

<details>
<summary><b>🔍 Transparency notes</b> (click to expand)</summary>

- The Radiogenomics outcomes had already been analyzed with the development code **before** the model was
  fixed, so Radiogenomics is not a blind test. ACRIN 6668 is the blind test: its outcomes were analyzed only with
  the fixed model, after a dry run without outcome data.
- [`model/SHA256SUMS`](model/SHA256SUMS) shows the model file and scripts are unchanged since they were fixed.
  Checksums cannot prove *when* a file was made; the dated [protocol log](docs/protocol_log.md) records the
  timeline, including every deviation from the original plan.
- Pooled and post hoc analyses are labeled as such everywhere.

</details>

### 4 · What happened

![External validation](figures/fig4_validation.png)

**How to read it.** **a** The C-index measures how well a model ranks patients by risk (0.5 = coin toss,
1 = perfect). The bar is each cohort's clinical model; the dot is the same model with the CT score added. In Lung1
the dot moves a little to the right (**0.584 → 0.597**, corrected for overfitting; markers jointly p = 0.0046). In
the external cohorts it barely moves (+0.002 and +0.005). **b** The prespecified test: a hazard ratio above 1 with
p < 0.05 was needed. Radiogenomics points the right way but is uncertain (p = 0.10); ACRIN 6668, the blind test,
points the **wrong** way (HR 0.69, p = 0.31). **c** Left: the gain in C-index, with confidence intervals that
include zero. Right: the slope of the score, where 1 would mean "as strong as in Lung1" and 0 "no effect"; both
external slopes are near 0.

**What it means.** The score that helped a little in Lung1 added nothing measurable in new hospitals.
Radiogenomics was small (31% power), so on its own it cannot decide; ACRIN 6668 had 63% power and its estimate went
the wrong way, which makes it the informative test.

Marker by marker, muscle area, muscle attenuation and fat kept the Lung1 direction in both external cohorts, but
**bone attenuation reversed** in both, pulling the score toward zero.

### 5 · Why: the scans themselves were different

![Marker values by cohort and protocol](figures/fig3_markers.png)

*Raw values in their own units, by cohort and scan type. Hollow boxes = unenhanced (or soft kernel in panel a),
filled = contrast-enhanced (or medium/sharp kernel). The median is printed above each box; n is below.*

The same software gave systematically different values depending on how the scan was made:

- **a · Emphysema depends on the reconstruction kernel.** In Radiogenomics, where half the scans were sharp
  "lung" reconstructions, median emphysema was **9.4%** on medium/sharp kernels versus **0.14%** on soft kernels.
  Sharp kernels add noise, and noise pushes normal lung below the −950 HU threshold.
- **c · Muscle attenuation depends on contrast.** Contrast-enhanced scans read higher in every cohort
  (Lung1 33 → 42 HU, Radiogenomics 44 → 52, ACRIN 37 → 41): a shift larger than one Lung1 SD (6.9 HU).
- **e · Bone attenuation** reads much higher in both external cohorts than in Lung1, on every scan type,
  and contrast pushes it up in two cohorts but down in the third.
- **b, d · Areas** shift less, but Radiogenomics muscle area is lower, partly because the body was cut off at
  the image edge in 57% of its scans.

On the Lung1 scale, average Radiogenomics muscle attenuation sits almost **two SDs** above Lung1. The patients
are not that different; the scans are. A weight learned on one scan protocol means something different on
another. *(Kernel, slice thickness and
inspiration were intertwined in Radiogenomics, and the cohorts also differ in treatment and case mix, so this is
an association, not proof of cause.)*

---

## 📊 Results at a glance

| | Lung1 (development) | Radiogenomics | ACRIN 6668 (blind) |
|---|:---:|:---:|:---:|
| **Patients / deaths** | 406 / 359 | 202 / 63 | 172 / 132 |
| **HR per unit of score (95% CI)** | fitted here | 2.45 (0.83–7.25) | 0.69 (0.34–1.40) |
| **Likelihood-ratio p** | 0.0046 | 0.10 | 0.31 |
| **C-index, clinical → + score** | 0.584 → 0.597 ¹ | 0.717 → 0.718 | 0.606 → 0.611 |
| **Prespecified criterion** | — | ❌ not met | ❌ not met |

¹ optimism-corrected. **Every figure and table explained in detail: [docs/RESULTS.md](docs/RESULTS.md).**
Raw reports and every sensitivity analysis:
[`results/validation_radiogenomics.md`](results/validation_radiogenomics.md),
[`results/validation_acrin.md`](results/validation_acrin.md), [`results/results.md`](results/results.md).

<details>
<summary><b>📈 Exploratory pooled analysis and post hoc checks</b> (not validation)</summary>

![Forest plot](figures/fig5_forest.png)

*Each panel is one measurement. Dots: hazard ratio per SD inside each cohort. Diamonds: all cohorts analyzed
together, each with its own baseline and its own scale. HR below 1 = longer survival with more of the measurement.*

- **Pooled, exploratory:** this asks a different question from the fixed model: *within* each hospital, do
  patients with more muscle live longer? With each measurement standardized within its cohort and the Cox model
  stratified by cohort, the five measurements were jointly associated with survival when Lung1 was included
  (p = 0.0027), but not in the two external cohorts alone (p = 0.087). Muscle area, muscle attenuation and fat
  point below 1 almost everywhere; bone goes in different directions (I² = 72%). This hints that local
  recalibration might work better than a fixed model; it is a hypothesis, not a finding.
  [`results/pooled_exploratory.md`](results/pooled_exploratory.md)
- **Power, post hoc:** to detect an effect 80% as large as in Lung1, power was 31% in Radiogenomics and 63%
  in ACRIN 6668, so Radiogenomics was too small to decide either way.
- **Other post hoc checks** (covariate-adjusted slopes, heterogeneity, kernel subsets, field-of-view truncation,
  L3 coverage): [`results/posthoc_round1.md`](results/posthoc_round1.md).

</details>

---

## 💡 What it means

| | Take-home message |
|---|---|
| 🧭 | **The negative result is the finding.** A fixed, automated body-composition score did not carry over to new centers. ACRIN 6668 is the informative, blind test. |
| 🖥️ | **Scan protocol matters.** Kernel, slice thickness, contrast, field of view and arm position all differed with the measured values, and radiology departments control all of them. |
| 🫀 | **Body composition still matters.** This study does not say muscle or fat are unimportant; it says a single fixed score built at one center should not be assumed to transfer. |
| ✅ | **Before using such a model** (not tested here): report the source series and kernel, prefer soft-kernel, arms-up, full-field-of-view reconstructions, recalibrate locally, and validate on local data. |

---

## 🚀 Use it

The **`ctbodycomp`** package measures the five markers on your own CT **exactly as in the study** (the code is
verified identical by a test) and applies the fixed model, for example to validate it on your own cohort.

```bash
git clone https://github.com/hash123shaikh/ct-bodycomp-nsclc.git && cd ct-bodycomp-nsclc
pip install -e ".[segment,test]"   # drop "segment" if you only want to score existing measurements
pytest                             # reproduces the study's score distributions
```

**Measure one CT** (NIfTI, HU), then **score** a table of patients:

```bash
ctbodycomp measure ct.nii.gz segs/patient001 --segment --out patient001.json
ctbodycomp score my_measurements.csv --out my_scores.csv
```

```python
from ctbodycomp.measure import segment, measure
from ctbodycomp import score

segment("ct.nii.gz", "segs/patient001")            # four TotalSegmentator tasks
f = measure("ct.nii.gz", "segs/patient001")         # emphysema, T4 muscle/fat, bone, contrast, arm position
```

> [!NOTE]
> The `tissue_types` task needs a free academic licence from the TotalSegmentator authors
> (`totalseg_set_license -l <key>`). A worked example on the published data:
> [`examples/quickstart.py`](examples/quickstart.py).

> [!WARNING]
> **Research use only.** The model did not meet its prespecified criterion on external data. Do not use it for
> patient care.

---

## 🔁 Reproduce it

You can check the statistics without re-segmenting anything: the per-patient CT measurements are in
[`data/`](data/) (described in [`docs/data_dictionary.md`](docs/data_dictionary.md)). Clinical data and
outcomes are not redistributed; download them from TCIA and join on `patient_id`.

<details>
<summary><b>🛠️ Full pipeline, step by step</b></summary>

The scripts in [`scripts/`](scripts/) are the **exact files used, byte for byte**, with the file paths of the
author's machine at the top of each (edit them for your layout).

They are grouped by stage: `1_data_prep/` (steps 1–2), `2_measurement/` (steps 3–4 and QC), `3_analysis/`
(steps 5–8) and `4_figures/` (step 9). The folders were added after the model was fixed; the files' contents are
unchanged, and `sha256sum -c model/SHA256SUMS` verifies them at their new paths.

| Step | Script(s) | Output |
|---|---|---|
| 1. Download from TCIA | `tcia_download_clean.py`, `select_acrin_pretreatment.py`, `download_nsclc_radiomics.py`, `reorganize_nsclc_radiomics.py` | DICOM |
| 2. One CT per patient, NIfTI | `build_ready.py`, `acrin_ct_candidates.py` | CT, tumor masks, harmonized clinical table |
| 3. Segment and measure | `run.sh` / `run_all.sh` → `extract.py` | per-patient `features.json` |
| 4. Arm position at T4 | `arm_position.py` | `arm_position.csv` |
| 5. Development, sensitivity, QC | `analyze.py`, `sensitivity.py`, `qc_dice.py`, `qc_outliers.py` | `results/` |
| 6. Fix the model | `freeze_model.py` | `model/lung1_frozen_2026-12-23.json` |
| 7. External test | `validate_external.py --cohort radiogenomics` / `acrin` | `results/validation_*.md` |
| 8. Exploratory, post hoc | `pooled.py`, `posthoc_round1.py` | `results/` |
| 9. Figures | `make_figures_tex.py`, `figstyle.py` | `figures/` |

**Software:** Python 3.11.18 · TotalSegmentator 2.18.0 (nnU-Net v2 2.9.0, PyTorch 2.6.0) · lifelines 0.30.3 ·
pandas 2.3.3 · numpy 2.4.6 · scipy 1.17.1 · nibabel 5.5.0 · matplotlib 3.11.2 ([`environment.yml`](environment.yml)).

</details>

<details>
<summary><b>🗺️ Repository map</b></summary>

```
ct-bodycomp-nsclc/
├── src/ctbodycomp/   installable package: measure · model · CLI · fixed model file
├── model/            fixed model + SHA256SUMS
├── scripts/          exact study code: 1_data_prep → 2_measurement → 3_analysis → 4_figures
├── data/             per-patient CT measurements · arm position · analysis sets · acquisition summary
├── results/          every result report: validation, sensitivity, pooled, post hoc, QC
├── figures/          the figures shown on these pages
├── docs/             METHODS.md · RESULTS.md · dated protocol log · data dictionary
├── examples/         quickstart.py
└── tests/            reproduction tests (run on every push)
```

</details>

---

## 🎓 What this project demonstrates

| Skill | Where to see it |
|---|---|
| **Medical image analysis at scale**: automated segmentation and quantitative CT on 873 scans from three public collections | [`scripts/2_measurement/extract.py`](scripts/2_measurement/extract.py), [`figures/fig2_measurements.png`](figures/fig2_measurements.png) |
| **Study design and prespecification**: development, fixing, blind external testing, dated decision log | [`docs/protocol_log.md`](docs/protocol_log.md), [`model/`](model/) |
| **Survival statistics**: Cox models, likelihood-ratio tests, optimism-corrected C-index, calibration slope, power | [`scripts/3_analysis/analyze.py`](scripts/3_analysis/analyze.py), [`scripts/3_analysis/validate_external.py`](scripts/3_analysis/validate_external.py) |
| **Critical analysis of a negative result**: acquisition protocol, arm position, kernel, case mix | [`results/posthoc_round1.md`](results/posthoc_round1.md), [`data/acquisition_by_cohort.csv`](data/acquisition_by_cohort.csv) |
| **Reproducible research software**: installable package, tests that reproduce the paper's numbers, continuous integration | [`src/ctbodycomp/`](src/ctbodycomp/), [`tests/`](tests/) |

---

## 📚 Data sources and licenses

| Collection | DOI | License |
|---|---|---|
| NSCLC-Radiomics (Lung1) | [10.7937/K9/TCIA.2015.PF0M9REI](https://doi.org/10.7937/K9/TCIA.2015.PF0M9REI) | CC BY-NC 3.0 |
| NSCLC Radiogenomics | [10.7937/K9/TCIA.2017.7hs46erv](https://doi.org/10.7937/K9/TCIA.2017.7hs46erv) | CC BY 3.0 |
| ACRIN-NSCLC-FDG-PET (ACRIN 6668) | [10.7937/tcia.2019.30ilqfcl](https://doi.org/10.7937/tcia.2019.30ilqfcl) | CC BY 3.0 |

- **Code** (`src/`, `scripts/`, `tests/`, `examples/`): [MIT](LICENSE).
- **Derived data, model, results and figures**: [CC BY-NC 4.0](LICENSE-DATA), because they derive in part from
  Lung1, which is licensed for non-commercial use.
- TotalSegmentator is licensed by its authors; `tissue_types` needs their free academic licence.

<details>
<summary><b>⚠️ Limitations</b></summary>

- One CT per patient. Segmentations were checked against manual lung, heart, spinal cord and esophagus contours
  in Lung1 and by visual review of outlying Lung1 values, but not reader-verified in every scan.
- Bone attenuation is uncalibrated (no phantom) and is affected by contrast and kernel.
- The external cohorts are modest (63 and 132 deaths) and post hoc power was low.
- The cohorts differ in treatment, era and scanner as well as protocol, so protocol effects cannot be fully
  separated from case mix.
- Coronary calcium was measured on non-gated scans and only as a secondary marker.

</details>

---

## 📝 Citation

The manuscript is in preparation. Until it is published, please cite this repository (GitHub's
**"Cite this repository"** button uses [`CITATION.cff`](CITATION.cff)):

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
  Questions, ideas or collaboration: please open a <a href="https://github.com/hash123shaikh/ct-bodycomp-nsclc/issues">GitHub issue</a>.
</p>
