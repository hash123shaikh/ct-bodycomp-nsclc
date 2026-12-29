# Scripts: the exact code of the study

*Four stages, in the order they ran: get the scans, measure them, test the model, draw the figures.*

This is the study's record, not a one-command pipeline. The code is kept as it ran, so its file paths point to the author's computer. To measure or score your own scans, use the [package](../src/README.md) instead.

## 1. Data: from TCIA to one CT per patient

| Script | What it does | In | Out |
|---|---|---|---|
| [`download_nsclc_radiomics.py`](1_data_prep/download_nsclc_radiomics.py) | downloads Lung1 | TCIA | DICOM, clinical file |
| [`reorganize_nsclc_radiomics.py`](1_data_prep/reorganize_nsclc_radiomics.py) | copies Lung1 into a clean layout and checks every file | raw download | DICOM by patient, `series_index.csv` |
| [`tcia_download_clean.py`](1_data_prep/tcia_download_clean.py) | downloads any public TCIA collection into the same layout | collection name | DICOM by patient, `series_index.csv` |
| [`select_acrin_pretreatment.py`](1_data_prep/select_acrin_pretreatment.py) | lists the pretreatment ACRIN CT series to download | series list | `selected_series.csv`, `selected_uids.txt` |
| [`acrin_ct_candidates.py`](1_data_prep/acrin_ct_candidates.py) | picks one ACRIN CT per patient by a written rule | DICOM headers, anatomy check | `ct_candidates.csv`, `ct_selected.csv` |
| [`build_ready.py`](1_data_prep/build_ready.py) | converts one CT per patient, tumor masks and clinical data | DICOM, clinical files | NIfTI, `image_index.csv`, `clinical_harmonized.csv` |

## 2. Measurement: from CT to numbers

| Script | What it does | In | Out |
|---|---|---|---|
| [`run_all.sh`](2_measurement/run_all.sh) | runs every patient, then retries failures; can be resumed | `DATASETS`, `N` workers | logs |
| [`run.sh`](2_measurement/run.sh) | starts `extract.py` in the right environment | arguments of `extract.py` | see next row |
| [`extract.py`](2_measurement/extract.py) | runs four TotalSegmentator tasks, then computes all measurements | CT, tumor mask if there is one | label maps, `features.json` per patient |
| [`arm_position.py`](2_measurement/arm_position.py) | finds arms-down scans | label maps | [`arm_position.csv`](../data/arm_position.csv) |
| [`qc_dice.py`](2_measurement/qc_dice.py) | compares automatic and manual outlines in Lung1 | label maps, manual contours | [`qc_dice_lung1.csv`](../data/qc_dice_lung1.csv) |
| [`qc_outliers.py`](2_measurement/qc_outliers.py) | draws Lung1 values beyond 3 SD for review by eye | CT, label maps, measurements | images, `index.html`, `review.csv` |

## 3. Analysis: from numbers to a verdict

| Script | What it does | Status | Out |
|---|---|---|---|
| [`analyze.py`](3_analysis/analyze.py) | builds the survival models in Lung1 | development | [`results.md`](../results/results.md) |
| [`sensitivity.py`](3_analysis/sensitivity.py) | repeats the Lung1 analysis under other choices | development | [`sensitivity.md`](../results/sensitivity.md) |
| [`freeze_model.py`](3_analysis/freeze_model.py) | writes the model to one fixed file | development | [the model file](../model/lung1_frozen_2026-12-23.json) |
| [`validate_external.py`](3_analysis/validate_external.py) | tests the fixed model; both cohorts missed the success rule | **prespecified** | [Radiogenomics](../results/validation_radiogenomics.md), [ACRIN](../results/validation_acrin.md), [dry run](../results/validation_acrin_dryrun.md) |
| [`pooled.py`](3_analysis/pooled.py) | looks for a signal within each cohort | exploratory | [`pooled_exploratory.md`](../results/pooled_exploratory.md) |
| [`posthoc_round1.py`](3_analysis/posthoc_round1.py) | asks why the model failed | post hoc | [`posthoc_round1.md`](../results/posthoc_round1.md), [`.json`](../results/posthoc_round1.json), [`acquisition_by_cohort.csv`](../data/acquisition_by_cohort.csv) |

## 4. Figures

| Script | What it does | Out |
|---|---|---|
| [`make_figures_tex.py`](4_figures/make_figures_tex.py) | draws the figures from the reports and measurements | [`figures/`](../figures/README.md) |
| [`figstyle.py`](4_figures/figstyle.py) | colors, fonts and saving | used by the script above |

## 5. Website (added after the study)

| Script | What it does | Out |
|---|---|---|
| [`export_web.py`](5_website/export_web.py) | collects model, measurements and reported results from this repository | [`web/data/study.json`](../web/README.md) |
| [`ct_layers.py`](5_website/ct_layers.py) | cuts the T4 slice of every patient and the tissue found on it; stops a patient whose areas differ from the study | [`web/ct/`](../web/README.md) |

## If you want to run them

1. Create the environment from [`environment.yml`](../environment.yml). The `tissue_types` and `coronary_arteries` tasks also need a license from the TotalSegmentator authors, free for academic use.
2. Set the paths at the top of each script. `validate_external.py` also needs the path of the protocol log: it stops if the model's checksum is not written there.
3. Put the scripts of stages 2 to 4 in one folder. They import each other and were one folder during the study. The stage folders came later.
4. Run Python scripts with `python -I`. Most describe their options at the top of the file. For example:

```bash
python -I validate_external.py --cohort acrin --dry-run     # counts and scores, no outcomes
python -I validate_external.py --cohort acrin --boot 1000   # the test itself
```

Three inputs are not in this repository. `forest_data.csv` holds the per-cohort numbers of table C in the pooled report; `shift_data.csv` is read for Figure 4. `posthoc_round1.py` also loads a locked copy of `validate_external.py` under another name; it has the same checksum as the file here.

## Unchanged since the test

[`model/SHA256SUMS`](../model/SHA256SUMS) covers the model file and five scripts: `extract.py`, `arm_position.py`, `analyze.py`, `freeze_model.py` and `validate_external.py`. Check them from the repository root with `sha256sum -c model/SHA256SUMS`.

**Software:** Python 3.11.18, TotalSegmentator 2.18.0, nnU-Net v2 2.9.0, PyTorch 2.6.0, lifelines 0.30.3, pandas 2.3.3, numpy 2.4.6, scipy 1.17.1, nibabel 5.5.0, matplotlib 3.11.2. License: [MIT](../LICENSE).

---

Up: [project](../README.md) · Before: [methods in plain words](../docs/METHODS.md) · Next: [data](../data/README.md)
