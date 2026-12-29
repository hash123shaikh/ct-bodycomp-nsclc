# Data: what the software measured in each patient

*873 patients, one CT scan each, and the numbers a computer read from it.*

The same software gave very different numbers on different kinds of scan. In Radiogenomics, median emphysema was 12.24% on sharp kernels and 0.14% on soft ones. These tables let you check that yourself, without segmenting anything.

| File | What it tells you | Rows |
|---|---|---|
| [`ct_measurements_all.csv`](ct_measurements_all.csv) | every measurement for every segmented patient | 873 patients |
| [`arm_position.csv`](arm_position.csv) | whether the arms were down, which spoils the muscle and fat values | 873 patients |
| [`primary_analysis_sets.csv`](primary_analysis_sets.csv) | who is in the main analysis | 780 patients |
| [`acquisition_by_cohort.csv`](acquisition_by_cohort.csv) | how the scans were made in each cohort (post hoc summary) | 3 cohorts × 2 sets |
| [`qc_dice_lung1.csv`](qc_dice_lung1.csv) | how well the automatic outlines match manual ones | 1,517 organ outlines, 415 patients |
| [`flow_counts.json`](flow_counts.json) | how many patients were left after each step (Figure 1) | 3 cohorts |

| Cohort | `dataset` | Role | Segmented | Main analysis | Deaths |
|---|---|---|---:|---:|---:|
| Lung1 | `lung1` | development | 422 | 406 | 359 |
| NSCLC Radiogenomics | `radiogenomics` | external test 1 | 211 | 202 | 63 |
| ACRIN 6668 | `acrin` | external test 2, blind | 240 | 172 | 132 |

**Not here:** full scans, clinical variables and survival outcomes. Get them from The Cancer Imaging Archive (TCIA) and join on `dataset` and `patient_id` (the TCIA patient ID). One slice per patient is on the [website](../web/README.md).

## Use it

Join the arm positions before you score. `ct_measurements_all.csv` has no arm column, so scoring it alone keeps the arms-down scans that the study excluded.

```python
import pandas as pd
from ctbodycomp import score

keys = ["dataset", "patient_id"]
m = pd.read_csv("data/ct_measurements_all.csv")
arms = pd.read_csv("data/arm_position.csv")[keys + ["arms_down_t4"]]
scored = score(m.merge(arms, on=keys))
print(scored.groupby("dataset").score_usable.sum())   # acrin 185, lung1 407, radiogenomics 202
```

ACRIN then loses 13 patients without usable survival data, and Lung1 loses one without a tumor volume. That gives the 780 in `primary_analysis_sets.csv`.

## Data dictionary

### ct_measurements_all.csv

Measured by [`extract.py`](../scripts/2_measurement/extract.py) from the TotalSegmentator label maps. The package holds identical functions in [`_features.py`](../src/ctbodycomp/_features.py).

**The five model inputs.** Emphysema enters the model as `emphysema_laa950_log = log(1 + laa950_pct)`.

| Column | Unit | Definition |
|---|---|---|
| `laa950_pct` | % | lung voxels below −950 HU; lungs minus tumor and a 5 mm margin, where a tumor mask exists |
| `t4_smm_cm2` | cm² | skeletal muscle (`tissue_types` label, −29 to 150 HU) on the T4 mid-vertebral slice |
| `t4_smm_hu` | HU | mean attenuation of that muscle |
| `t4_sat_cm2` | cm² | subcutaneous and chest-wall fat (`tissue_types` subcutaneous fat label, −190 to −30 HU) on the T4 slice |
| `bone_hu_thoracic_mean` | HU | for each of T1 to T12 not cut by the scan range, the median HU of the eroded vertebral-body core; then the mean |

**Other columns**

| Column | Unit | Definition |
|---|---|---|
| `dataset`, `patient_id` | text | the two keys |
| `lung_vol_ml`, `lung_truncated` | mL, yes/no | lung volume; lungs touch the first or last slice |
| `lung_p15_hu`, `lung_mean_hu` | HU | 15th percentile and mean lung attenuation |
| `heart_vol_ml`, `heart_truncated` | mL, yes/no | heart volume; heart touches the first or last slice |
| `aorta_blood_hu`, `heart_blood_hu` | HU | median blood attenuation in the eroded aorta and heart |
| `contrast_tag` | yes/no | the DICOM header records contrast |
| `contrast_image` | yes/no | blood above 100 HU on the image (aorta, or heart if the aorta is missing) |
| `contrast` | yes/no | final flag: either of the two above |
| `bone_level`, `bone_hu` | level, HU | first usable level of T12, T11, T10, L1, and its trabecular HU |
| `muscle_area_cm2`, `muscle_hu` | cm², HU | erector spinae at `bone_level` (secondary) |
| `lvl_sat_cm2`, `lvl_torsofat_cm2`, `lvl_smm_cm2`, `lvl_smm_hu` | cm², HU | body composition at `bone_level` (secondary) |
| `t4_torsofat_cm2` | cm² | torso fat (intermuscular and visceral compartment) at T4 (not used) |
| `t4_body_touches_fov`, `lvl_body_touches_fov` | yes/no | the body reaches the image edge on that slice, so part of it is cut off |
| `n_thoracic_bodies` | count | thoracic vertebrae used for `bone_hu_thoracic_mean` |
| `cac_coronary_agatston`, `cac_coronary_lesions` | score, count | Agatston-type coronary calcium in the coronary mask dilated by 2 mm; unenhanced scans only, not ECG-gated (secondary) |
| `cac_agatston_proxy`, `cac_lesions`, `aortic_calc_ml`, `coronary_vol_ml` | score, count, mL, mL | earlier calcium proxies (not used) |
| `seg_seconds` | s | segmentation run time |
| `qc_override` | text | why a value was set to missing after quality control (ACRIN-024 and ACRIN-248, lungs cut off) |

Eight patients lack at least one model input: one in Lung1, four in Radiogenomics, three in ACRIN.

### arm_position.csv

Written by [`arm_position.py`](../scripts/2_measurement/arm_position.py).

| Column | Definition |
|---|---|
| `t4_found` | the T4 vertebra is in the segmentation (missing in four Radiogenomics scans) |
| `humerus_t4_left_cm2`, `humerus_t4_right_cm2` | humerus area on the T4 mid-slice |
| `arms_down_t4` | either side above 0.5 cm²; excluded from the main analysis in every cohort; empty when T4 was not found |
| `humerus_slices_in_scan` | slices that contain any humerus |

### primary_analysis_sets.csv

One row per patient with `primary_analysis_set` = True. The rule: all five measurements, arms up, usable survival data; Lung1 also needs a tumor volume.

### acquisition_by_cohort.csv

Two rows per cohort (`analysis_set`: all segmented, or primary). Written by [`posthoc_round1.py`](../scripts/3_analysis/posthoc_round1.py).

| Columns | Definition |
|---|---|
| `slice_thickness_*` | mm; median, quartiles (`q1`, `q3`), minimum, maximum |
| `kernel_soft`, `kernel_medium`, `kernel_sharp`, `kernel_unknown` | scans per kernel class; one rule for all cohorts, in section A of [`posthoc_round1.md`](../results/posthoc_round1.md) |
| `pct_sharp_of_known`, `pct_medium_or_sharp_of_known` | % of scans with a recorded kernel |
| `kvp_*` | tube voltage: median, number missing, scans at each value |
| `contrast_n`, `contrast_pct`, `contrast_tag_n` | scans with the final contrast flag; scans with the DICOM tag |
| `manufacturer` | scanner maker as recorded, with counts |
| `petct_n`, `diagnostic_n`, `petct_pct` | CT from PET/CT or diagnostic CT (ACRIN only) |
| `t4_assessed`, `fov_truncated_t4`, `fov_truncated_t4_pct` | scans with a T4 slice; those with the body cut off at the image edge |
| `arms_down_n`, `arms_down_pct` | arms-down scans |
| `lung_mean_hu_*`, `lung_vol_l_*`, `lung_vol_missing` | lung attenuation (HU) and volume (L), median and quartiles; number missing |
| `laa950_median` | median emphysema, % |

### qc_dice_lung1.csv

Written by [`qc_dice.py`](../scripts/2_measurement/qc_dice.py). One row per patient and organ: `dice` (1 = perfect overlap), `voxels_manual`, `voxels_auto`. Organs: left lung, right lung, heart, esophagus, spinal cord. Muscle and fat have no manual outlines, so they are not checked here.

### flow_counts.json

| Key | Patients |
|---|---|
| `clinical`, `with_ct`, `segmented`, `all_markers` | in the clinical file; with an eligible CT; segmented; with all five measurements |
| `arms_down_excluded`, `no_usable_os`, `no_tumour_volume` | removed at each later step |
| `analysis`, `analysis_development`, `deaths` | in the analysis set; in Lung1, `analysis` (407) is before and `analysis_development` (406) after the tumor-volume rule |

## License

[CC BY-NC 4.0](../LICENSE-DATA), non-commercial, because Lung1 is CC BY-NC 3.0. Please cite this repository and the source collections:

| Collection | DOI | License |
|---|---|---|
| NSCLC-Radiomics (Lung1) | [10.7937/K9/TCIA.2015.PF0M9REI](https://doi.org/10.7937/K9/TCIA.2015.PF0M9REI) | CC BY-NC 3.0 |
| NSCLC Radiogenomics | [10.7937/K9/TCIA.2017.7hs46erv](https://doi.org/10.7937/K9/TCIA.2017.7hs46erv) | CC BY 3.0 |
| ACRIN-NSCLC-FDG-PET (ACRIN 6668) | [10.7937/tcia.2019.30ilqfcl](https://doi.org/10.7937/tcia.2019.30ilqfcl) | CC BY 3.0 |

---

Up: [project](../README.md) · Before: [scripts](../scripts/README.md) · Next: [model](../model/README.md)
