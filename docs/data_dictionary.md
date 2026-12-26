# Data dictionary

All files are keyed by `dataset` (`lung1`, `radiogenomics`, `acrin`) and `patient_id` (the TCIA patient ID).
No clinical variables or outcomes are included; download them from TCIA and join on these two columns.
Measurements come from one pretreatment chest CT per patient and the TotalSegmentator label maps
(`scripts/2_measurement/extract.py`, identical to `ctbodycomp._features`).

## data/ct_measurements_all.csv — one row per segmented patient (873 rows)

**Model inputs** (the five measurements of the fixed model; `emphysema_laa950_log = log(1 + laa950_pct)`):

| Column | Unit | Definition |
|---|---|---|
| `laa950_pct` | % | Lung voxels below −950 HU, lungs minus tumor + 5-mm margin (where a tumor mask exists) |
| `t4_smm_cm2` | cm² | Skeletal muscle (tissue_types label, −29 to 150 HU) on the T4 mid-vertebral slice |
| `t4_smm_hu` | HU | Mean attenuation of that muscle |
| `t4_sat_cm2` | cm² | Subcutaneous fat (tissue_types label, −190 to −30 HU) on the T4 slice |
| `bone_hu_thoracic_mean` | HU | Mean over T1–T12 (vertebrae not cut by the scan range) of the median HU of the eroded vertebral-body core |

**Other measurements**

| Column | Unit | Definition |
|---|---|---|
| `lung_vol_ml`, `lung_truncated` | mL, bool | Lung volume; lungs touch the first or last slice |
| `lung_p15_hu`, `lung_mean_hu` | HU | 15th percentile and mean lung attenuation |
| `heart_vol_ml`, `heart_truncated` | mL, bool | Heart volume; heart cut by the scan range |
| `aorta_blood_hu`, `heart_blood_hu` | HU | Median blood attenuation in the eroded aorta / heart |
| `contrast_tag`, `contrast_image`, `contrast` | bool | DICOM contrast tag; image-based (blood > 100 HU); final flag = either |
| `bone_level`, `bone_hu` | level, HU | First available of T12, T11, T10, L1 and its trabecular HU |
| `muscle_area_cm2`, `muscle_hu` | cm², HU | Erector spinae at `bone_level` (secondary) |
| `lvl_*` | cm², HU | Body composition at `bone_level` (secondary) |
| `t4_torsofat_cm2` | cm² | Torso (intermuscular/visceral compartment) fat at T4 (not used) |
| `t4_body_touches_fov`, `lvl_body_touches_fov` | bool | Body reaches the edge of the reconstructed field of view on that slice (truncation) |
| `n_thoracic_bodies` | n | Thoracic vertebrae used for `bone_hu_thoracic_mean` |
| `cac_coronary_agatston`, `cac_coronary_lesions` | score, n | Agatston-like coronary calcium in a 2-mm dilated coronary mask, unenhanced scans only (non-gated, secondary) |
| `cac_agatston_proxy`, `cac_lesions`, `aortic_calc_ml`, `coronary_vol_ml` | | Earlier cardiac calcium proxies (not used) |
| `seg_seconds` | s | Segmentation run time |
| `qc_override` | text | Reason a value was set to missing after quality control (2 patients) |

## data/arm_position.csv

| Column | Definition |
|---|---|
| `t4_found` | T4 vertebra present in the segmentation |
| `humerus_t4_left_cm2`, `humerus_t4_right_cm2` | Humerus area on the T4 mid-slice |
| `arms_down_t4` | Either side > 0.5 cm²: arms down; excluded from the primary analysis in every cohort |
| `humerus_slices_in_scan` | Slices containing any humerus |

## data/primary_analysis_sets.csv

Patients in the primary analysis sets (Lung1 406, Radiogenomics 202, ACRIN 172), built with the study code
(arms-down excluded, all five markers present, usable survival data; Lung1 also needs a tumor volume).

## data/acquisition_by_cohort.csv

Acquisition summary per cohort, for all segmented patients and for the primary set: slice thickness, kernel
class (soft / medium / sharp, one rule for all cohorts, see `results/posthoc_round1.md`), kVp, contrast,
manufacturer, PET/CT vs diagnostic CT, field-of-view truncation at T4, arms-down count and lung attenuation.

## data/qc_dice_lung1.csv

Dice overlap between TotalSegmentator and the manual Lung1 contours (lungs, heart, spinal cord, esophagus).

## data/flow_counts.json

Patient counts at each step of the flow diagram (Figure 1).

## model/lung1_frozen_2026-12-23.json

The fixed model: for each measurement the Lung1 mean, SD and weight (log HR per Lung1 SD), the full development
model coefficients, measurement definitions, the secondary coronary-calcium model and a provenance block
(checksums of code and inputs, software versions, Cox penalizer 0.01).
