# ct-bodycomp-nsclc

**Automated chest CT body composition, bone and emphysema measurements in non-small cell lung cancer: a fixed prognostic model and its external validation in three public cohorts.**

[![tests](https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml/badge.svg)](https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![code license](https://img.shields.io/badge/code-MIT-green)
![data license](https://img.shields.io/badge/data-CC%20BY--NC%204.0-lightgrey)

Almost every patient with lung cancer has a staging chest CT. Besides the tumor, that scan shows the patient's
muscle, fat, bone and lungs, and open software ([TotalSegmentator](https://github.com/wasserth/TotalSegmentator))
can now measure them automatically. This repository asks a practical question: **if a survival model is built
from these automated measurements in one cohort, does it still add information in other hospitals' patients
and scans?**

It contains everything needed to check, reuse or extend the study: the code, the fixed model file, per-patient
CT measurements, every result report (including the negative and exploratory ones), the dated protocol log and
the figures.

> **Short answer.** The model helped a little in the cohort it was built in, but its prespecified success
> criterion was **not met** in either external cohort. The measured values themselves differed with scan
> protocol (reconstruction kernel, contrast, arm position) between cohorts. Automated CT body composition
> should be tested locally, on local scan protocols, before it is used for prognosis.

---

## Contents

- [The study in one page](#the-study-in-one-page)
- [Results](#results)
- [How to interpret the results](#how-to-interpret-the-results)
- [Use the package](#use-the-package)
- [Reproduce the study](#reproduce-the-study)
- [Repository layout](#repository-layout)
- [Data sources and licenses](#data-sources-and-licenses)
- [Limitations](#limitations)
- [Citation](#citation)

---

## The study in one page

**Cohorts** (all public, from [The Cancer Imaging Archive](https://www.cancerimagingarchive.net/), TCIA):

| Role | Cohort | Treatment | Analysis set | Deaths |
|---|---|---|---|---|
| Development | NSCLC-Radiomics (Lung1) | Radiotherapy | 406 | 359 |
| External validation 1 | NSCLC Radiogenomics | Surgery | 202 | 63 |
| External validation 2 | ACRIN 6668 (ACRIN-NSCLC-FDG-PET) | Chemoradiotherapy | 172 | 132 |

**Five CT measurements**, all fully automated from one pretreatment chest CT per patient:

| Measurement | How it is measured |
|---|---|
| Emphysema | % of lung voxels below −950 HU (%LAA−950), tumor plus a 5-mm margin removed; modelled as log(1 + %) |
| T4 muscle area | Skeletal muscle (−29 to 150 HU) on the mid-vertebral slice of T4, cm² |
| T4 muscle attenuation | Mean HU of that muscle (lower = fattier muscle, myosteatosis) |
| T4 subcutaneous and chest-wall fat | Fat (−190 to −30 HU) in the subcutaneous compartment on the same slice, cm² |
| Thoracic vertebral bone attenuation | Median HU of the eroded vertebral-body core, averaged over T1–T12 (uncalibrated) |

T4 was used instead of the usual L3 because L3 is often outside a chest CT (L3 was covered in only 3% of Lung1
and 9% of Radiogenomics scans). Scans with the **arms down at T4** were excluded in every cohort, because arm
tissue inflates T4 muscle and fat.

![Study flow](figures/fig1_flow.png)

**Design.** A Cox model (clinical factors + tumor volume + contrast + the five measurements) was fitted in
Lung1. The five measurement weights and the Lung1 means and SDs were then **fixed** on 2026-12-23 in
[`model/lung1_frozen_2026-12-23.json`](model/lung1_frozen_2026-12-23.json), together with the external-test
script ([`scripts/validate_external.py`](scripts/validate_external.py)). In each external cohort the fixed
score was added to that cohort's own clinical model.

**Prespecified success criterion:** likelihood-ratio (LR) test p < 0.05 **and** hazard ratio (HR) > 1 for the score.

**Transparency notes** (also in the paper):
- The Radiogenomics outcomes had already been analyzed with the development code **before** the model was
  fixed (see the dated [protocol log](docs/protocol_log.md)), so Radiogenomics is not a blind test.
  ACRIN 6668 outcomes were analyzed only with the fixed model, after a dry run without outcome data.
- File checksums ([`model/SHA256SUMS`](model/SHA256SUMS)) show the model and script have not changed since; they cannot prove *when*
  the files were made.
- Deviations from the original protocol are recorded in the protocol log. The pooled analysis and all post hoc
  analyses are labelled as such.

---

## Results

### 1. Development (Lung1)

Adding the five measurements to the clinical model improved fit (LR p = 0.0046), but only modestly: the
optimism-corrected C-index rose from 0.584 to 0.597. Each of the five measurements had a hazard ratio below 1
per Lung1 SD (0.86–0.95), so higher values went with lower hazard. For muscle, fat and bone this is the
expected direction; for emphysema it is not. No single measurement was significant on its own. Per-marker weights: [`model/lung1_frozen_2026-12-23.json`](model/lung1_frozen_2026-12-23.json).

### 2. External validation — prespecified test

![External validation](figures/fig4_validation.png)

| Cohort | n (deaths) | HR per unit of score (95% CI) | LR p | C clinical → + score | ΔC (95% CI) | Success |
|---|---|---|---|---|---|---|
| Radiogenomics | 202 (63) | 2.45 (0.83–7.25) | 0.10 | 0.717 → 0.718 | +0.002 (−0.010 to +0.026) | **not met** |
| ACRIN 6668 | 172 (132) | 0.69 (0.34–1.40) | 0.31 | 0.606 → 0.611 | +0.005 (−0.005 to +0.026) | **not met** |

Full tables, including sensitivity analyses (arms-down scans included, PET/CT-only, diagnostic-CT-only,
lossy-compressed scans removed): [`results/validation_radiogenomics.md`](results/validation_radiogenomics.md),
[`results/validation_acrin.md`](results/validation_acrin.md). None met the criterion.

### 3. The measured values differ between cohorts and scan protocols

![Marker values by cohort](figures/fig3_markers.png)

The same software produced systematically different values in each cohort. For example, in Radiogenomics,
where most scans were thin, sharp-kernel reconstructions, median emphysema was **9.4%** on sharp/medium kernels
versus **0.14%** on soft kernels. (In Lung1 and ACRIN the few non-soft scans did not show this pattern; kernel,
slice thickness and inspiration were intertwined in Radiogenomics.) Muscle attenuation was higher on contrast-enhanced
scans in all three cohorts. Acquisition details per cohort: [`data/acquisition_by_cohort.csv`](data/acquisition_by_cohort.csv).

### 4. Exploratory pooled analysis (not a validation)

![Forest plot](figures/fig5_forest.png)

With each measurement standardized within its own cohort and the Cox model stratified by cohort, the five
measurements were jointly associated with survival when Lung1 was included (joint p = 0.0027), but not in the
two external cohorts alone (p = 0.087). See [`results/pooled_exploratory.md`](results/pooled_exploratory.md).

### 5. Post hoc checks

Post hoc power to detect an effect 80% as large as in Lung1 (the Lung1 optimism-corrected slope) was low:
31% in Radiogenomics and 63% in ACRIN 6668.
Other post hoc analyses (covariate-adjusted slopes, heterogeneity, kernel subsets, field-of-view truncation,
L3 coverage): [`results/posthoc_round1.md`](results/posthoc_round1.md). These were not prespecified and are
reported for interpretation only.

---

## How to interpret the results

- **The negative result is the main finding.** A model built from automated CT body composition in one cohort
  did not add useful prognostic information in two external cohorts. ACRIN 6668 is the informative, blind test;
  Radiogenomics was small (63 deaths) and too underpowered to decide either way.
- **Why might it not transfer?** The measured values changed with things radiology departments control: the
  reconstruction kernel, slice thickness, contrast phase, field of view and arm position. A standardized cut
  point or weight learned on one protocol can mean something different on another. Differences in case mix and
  treatment (radiotherapy, surgery, chemoradiotherapy) are an equally possible explanation, and segmentation
  error was not reader-verified in every scan.
- **This does not mean body composition is unimportant.** Many single-center studies link low muscle mass and
  quality with worse outcomes. The point here is narrower: a *fixed, automated* score did not carry over between
  centers and protocols.
- **Practical implications** (not tested in this study): report the source series and reconstruction kernel with
  any automated value; prefer soft-kernel, arms-up, full-field-of-view reconstructions for quantification; build
  protocol-specific reference values or recalibrate locally; and test any such model on local data before use.

---

## Use the package

The `ctbodycomp` package lets you (1) measure the five markers on your own CT, exactly as in the study, and
(2) apply the fixed Lung1 model, for example to validate it on your own cohort.

```bash
git clone https://github.com/hash123shaikh/ct-bodycomp-nsclc.git
cd ct-bodycomp-nsclc
pip install -e .                 # scoring only (numpy, pandas, scipy, nibabel)
pip install -e ".[segment]"      # + TotalSegmentator, to segment new scans
pip install -e ".[analysis,test]" # + survival analysis, figures and tests
pytest                           # checks the package reproduces the study's numbers
```

**Measure one CT** (NIfTI in HU). The `tissue_types` task needs a free academic licence from the
TotalSegmentator authors (`totalseg_set_license -l <key>`).

```bash
ctbodycomp measure ct.nii.gz segs/patient001 --segment --out patient001.json
```

```python
from ctbodycomp.measure import segment, measure
segment("ct.nii.gz", "segs/patient001")                  # four TotalSegmentator tasks
f = measure("ct.nii.gz", "segs/patient001", gtv_path=None)
print(f["laa950_pct"], f["t4_smm_cm2"], f["t4_smm_hu"], f["t4_sat_cm2"],
      f["bone_hu_thoracic_mean"], f["contrast"], f["arms_down_t4"])
```

**Score a table of measurements** with the fixed model:

```bash
ctbodycomp score my_measurements.csv --out my_scores.csv
```

```python
import pandas as pd
from ctbodycomp import score
s = score(pd.read_csv("my_measurements.csv"))   # adds z-scores, 'score', 'score_usable'
```

The score is `sum_k w_k (x_k − mean_k) / sd_k` with the Lung1 weights, means and SDs; higher means higher
predicted hazard **in Lung1**. Arms-down scans and rows with a missing marker are flagged as unusable. A worked
example on the published measurements is in [`examples/quickstart.py`](examples/quickstart.py).

> ⚠️ **Research use only.** The model did not meet its prespecified criterion in external data. Do not use it
> for patient care.

---

## Reproduce the study

The scripts in [`scripts/`](scripts/) are the **exact files used**, byte for byte, with the file paths of the
author's machine at the top of each file (edit them, or recreate the same layout). The checksums of the key
files are in [`model/SHA256SUMS`](model/SHA256SUMS) and in the model file's `provenance` block.

| Step | Script(s) | Output |
|---|---|---|
| 1. Download from TCIA | `tcia_download_clean.py`, `select_acrin_pretreatment.py` (Lung1: `download_nsclc_radiomics.py`, `reorganize_nsclc_radiomics.py`) | DICOM |
| 2. Convert and select one CT per patient | `build_ready.py`, `acrin_ct_candidates.py` | NIfTI CT, tumor masks, harmonized clinical table |
| 3. Segment and measure | `run.sh` / `run_all.sh` → `extract.py` | per-patient `features.json` |
| 4. Arm position at T4 | `arm_position.py` | `arm_position.csv` |
| 5. Development, sensitivity, QC | `analyze.py`, `sensitivity.py`, `qc_dice.py`, `qc_outliers.py` | `results/results.md`, `sensitivity.md`, QC |
| 6. Fix the model | `freeze_model.py` | `model/lung1_frozen_2026-12-23.json` |
| 7. External test | `validate_external.py --cohort radiogenomics|acrin` | `results/validation_*.md` |
| 8. Exploratory and post hoc | `pooled.py`, `fair_lr.py`, `posthoc_round1.py` | `results/pooled_exploratory.md`, `posthoc_round1.*` |
| 9. Figures | `make_figures_tex.py`, `figstyle.py` | `figures/` |

Software used: Python 3.11.18, TotalSegmentator 2.18.0 (nnU-Net v2 2.9.0, PyTorch 2.6.0), lifelines 0.30.3,
pandas 2.3.3, numpy 2.4.6, scipy 1.17.1, nibabel 5.5.0, matplotlib 3.11.2. See [`environment.yml`](environment.yml).

You do not need to re-segment to check the statistics: the per-patient measurements are in
[`data/`](data/). Survival outcomes and clinical variables are not redistributed; download them from TCIA
(links below) and join on `patient_id`.

---

## Repository layout

```
ct-bodycomp-nsclc/
├── src/ctbodycomp/      installable package: measure.py, model.py, cli.py, data/ (fixed model)
├── model/               fixed model file + SHA256SUMS
├── scripts/             exact study code, in the run order above
├── data/                per-patient CT measurements, arm position, analysis sets, acquisition summary
├── results/             every result report (validation, sensitivity, pooled, post hoc, QC)
├── figures/             main and supplementary figures (PNG + vector PDF)
├── docs/                dated protocol log, data dictionary
├── examples/            quickstart.py
└── tests/               reproduction tests
```

The columns of every data file are described in [`docs/data_dictionary.md`](docs/data_dictionary.md).

---

## Data sources and licenses

Images and clinical data come from TCIA. Please cite the collections and TCIA when you use the data:

| Collection | DOI | License |
|---|---|---|
| NSCLC-Radiomics (Lung1) | [10.7937/K9/TCIA.2015.PF0M9REI](https://doi.org/10.7937/K9/TCIA.2015.PF0M9REI) | CC BY-NC 3.0 |
| NSCLC Radiogenomics | [10.7937/K9/TCIA.2017.7hs46erv](https://doi.org/10.7937/K9/TCIA.2017.7hs46erv) | CC BY 3.0 |
| ACRIN-NSCLC-FDG-PET (ACRIN 6668) | [10.7937/tcia.2019.30ilqfcl](https://doi.org/10.7937/tcia.2019.30ilqfcl) | CC BY 3.0 |

- **Code** (`src/`, `scripts/`, `tests/`, `examples/`): [MIT License](LICENSE).
- **Derived data, results and figures** (`data/`, `results/`, `figures/`, `model/`): [CC BY-NC 4.0](LICENSE-DATA),
  because they are derived in part from Lung1, which is licensed for non-commercial use.
- TotalSegmentator is licensed by its authors; the `tissue_types` task requires their (free, academic) licence.

---

## Limitations

- One CT per patient; segmentations were checked against manual lung, heart, spinal cord and esophagus contours
  in Lung1 and by visual review of outlying Lung1 values, but not reader-verified in every scan.
- Bone attenuation is uncalibrated (no phantom) and is affected by contrast and kernel.
- The external cohorts are modest (63 and 132 deaths); post hoc power was low.
- The cohorts differ in treatment, era and scanner as well as in protocol, so protocol effects cannot be fully
  separated from case mix.
- Coronary calcium was measured on non-gated scans and only as a secondary marker.

---

## Citation

The manuscript is in preparation. Until it is published, please cite this repository (GitHub's
"Cite this repository" button uses [`CITATION.cff`](CITATION.cff)):

> Shaikh H. ct-bodycomp-nsclc: automated chest CT body composition and lung markers in non-small cell lung
> cancer — external validation in three public cohorts. GitHub repository, 2026.
> https://github.com/hash123shaikh/ct-bodycomp-nsclc

Please also cite TotalSegmentator (Wasserthal et al., *Radiology: Artificial Intelligence* 2023) and the TCIA
collections above.

**Author:** Hasan Shaikh, Department of Computer Science and Engineering, Aligarh Muslim University, India.
Questions and bug reports: please open a [GitHub issue](https://github.com/hash123shaikh/ct-bodycomp-nsclc/issues).

**Use of AI tools:** a large language model (Claude, Anthropic) assisted with code, figures, literature searching
and writing. The author designed the study and verified all code, numbers and text.
