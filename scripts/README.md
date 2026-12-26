# scripts/

The **exact code used in the study**, byte for byte, grouped by stage and listed in run order. File paths of the
author's machine are set at the top of each script; edit them for your layout. Run Python scripts with
`python -I`.

| Stage | Script | What it does | Output |
|---|---|---|---|
| **1 · Data** | `1_data_prep/tcia_download_clean.py`, `download_nsclc_radiomics.py`, `reorganize_nsclc_radiomics.py`, `select_acrin_pretreatment.py` | download the three TCIA collections | DICOM |
| | `1_data_prep/acrin_ct_candidates.py` | written rule that picks one ACRIN CT per patient | `ct_selected.csv` |
| | `1_data_prep/build_ready.py` | one CT per patient → NIfTI; tumor masks; harmonized clinical table | analysis-ready layer |
| **2 · Measurement** | `2_measurement/run.sh`, `run_all.sh` | run TotalSegmentator (4 tasks) and `extract.py` on every CT | per-patient `features.json` |
| | `2_measurement/extract.py` | the five measurements, contrast check, coronary calcium | (called by `run.sh`) |
| | `2_measurement/arm_position.py` | arms-down detection (humerus on the T4 slice) | `arm_position.csv` |
| | `2_measurement/qc_dice.py`, `qc_outliers.py` | Dice against manual Lung1 contours; outlier review list | QC tables |
| **3 · Analysis** | `3_analysis/analyze.py` | Lung1 development models | `results.md` |
| | `3_analysis/sensitivity.py` | Lung1 sensitivity analyses | `sensitivity.md` |
| | `3_analysis/freeze_model.py` | writes the fixed model file | `model/lung1_frozen_2026-12-23.json` |
| | `3_analysis/validate_external.py` | the prespecified external test (`--cohort radiogenomics` / `acrin`) | `validation_*.md` |
| | `3_analysis/pooled.py`, `posthoc_round1.py` | exploratory and post hoc analyses | `pooled_exploratory.md`, `posthoc_round1.*` |
| **4 · Figures** | `4_figures/make_figures_tex.py`, `figstyle.py` | all figures | `figures/` |

**Integrity.** The model file and the five scripts that produced and tested it are covered by
[`model/SHA256SUMS`](../model/SHA256SUMS). The stage folders were created after the model was fixed; the file
contents are unchanged, and `sha256sum -c model/SHA256SUMS` verifies them at their new paths.

**Software:** Python 3.11.18 · TotalSegmentator 2.18.0 (nnU-Net v2 2.9.0, PyTorch 2.6.0) · lifelines 0.30.3 ·
pandas 2.3.3 · numpy 2.4.6 · scipy 1.17.1 · nibabel 5.5.0 · matplotlib 3.11.2 (see
[`environment.yml`](../environment.yml)).
