# POST HOC analyses requested in review round 1 (not pre-specified)

**These analyses were requested by the simulated peer reviewers (docs/reviews/round1/) after every locked result was known. They are post hoc and hypothesis-generating. The frozen model (model/lung1_frozen_2026-12-23.json, sha256 c2c03b41ec3b16b83572b773a47753d65075edc4f171f62b93a29112f4c34858), the locked validation script (sha256 78c52b6f6066c635cbc438d1ebca23df8cb7d2a43cd9a77e0e9856258b09608c) and all locked results (validation_radiogenomics.md, validation_acrin.md, results.md, sensitivity.md, pooled_exploratory.md) are unchanged.**

Script: code/host_biomarkers/posthoc_round1.py (seed 2026, bootstrap 200). Inputs read directly from segs/*/*/features.json (analyze.collect() not called), arm_position.csv, NSCLC_ready clinical and image index.

Reproduction checks: Lung1 primary set n=406, deaths=359; M2 weights refitted now vs frozen file: max |Δ| = 0.0e+00; Lung1 marker means vs frozen: max |Δ| = 0.0e+00; M2 vs M1 LR χ² = 16.94, df 5, p = 0.0046 (locked: 16.9, 5, 0.0046). External checks in D0.

## A. Acquisition and image characteristics by cohort (descriptive, from DICOM headers and features.json)

Sources: slice thickness, kernel, kVp, manufacturer, PET/CT vs diagnostic from NSCLC_ready/image_index.csv (DICOM headers of the selected series); contrast = the analysis flag (image-based aortic/heart blood > 100 HU OR DICOM contrast tag, extract.py); FOV truncation, lung attenuation and lung volume from segs/*/*/features.json; arms-down from results/arm_position.csv. Full table: results/acquisition_by_cohort.csv.

**Kernel class rule (post hoc, kernel string only, same rule for every cohort):** sharp = LUNG, BONE, BONEPLUS, DETAIL/EDGE/HIGH/SHARP, Siemens B50–B99 and I50–I99, Toshiba FC5x/FC8x, Philips D, L, YB–YD; medium = Siemens B40–B49 / I40–I49; soft = everything else that is recorded (GE STANDARD/SOFT, Siemens B10–B39, Philips A/B/C, Toshiba FC0x/FC1x, 'PET AC'); unknown = kernel tag empty. The ACRIN selection script's own class (acrin_ct_candidates.py; kernel AND series description; B4x counted as soft) is kept in image_index.csv; cross-tabulation for ACRIN (this rule × selection-script class): medium: soft 38; sharp: sharp 2; soft: sharp 2, soft 187, unknown 2; unknown: unknown 9.

**FOV truncation at T4 (definition):** on the T4 mid-slice — the middle element (index ⌊k/2⌋) of the sorted list of the k axial slices that contain any TotalSegmentator T4-vertebra voxel, computed only when T4 does not touch the first or last slice of the scan, exactly as in extract.py — the scan is 'truncated' when any voxel labelled by the tissue_types model (subcutaneous fat, torso fat or skeletal muscle, any HU) lies in the first or last row or column of the image matrix (feature `t4_body_touches_fov`). Denominator = scans with T4 features.

**Lung attenuation/volume:** mean HU and volume of the TotalSegmentator lung mask minus tumour + 5 mm where a tumour mask exists (Lung1, Radiogenomics); ACRIN has no tumour mask. Lung features are missing for scans with partial lungs (partial-lung rule; ACRIN-024, -248).

| Cohort | Set | n | Slice thickness mm, median (IQR) [range] | Kernel soft / medium / sharp / unknown | % sharp (of known) | kVp median; 100/120/130/140 (missing) | Contrast n (%) | PET/CT CT n (%) | FOV truncated at T4 n/N (%) | Arms down n (%) | Mean lung HU, median (IQR) | Lung volume L, median (IQR) | %LAA−950 median |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lung1 | all segmented | 422 | 3.00 (3.00–3.00) [3.00–3.00] | 305 / 19 / 0 / 98 | 0% | 120; 0/245/0/79 (98) | 94 (22%) | — | 1/422 (0.2%) | 14 (3.3%) | -756 (-793 to -709) | 3.91 (3.20–4.81) | 0.88 |
| Lung1 | primary analysis set | 406 | 3.00 (3.00–3.00) [3.00–3.00] | 295 / 18 / 0 / 93 | 0% | 120; 0/238/0/75 (93) | 91 (22%) | — | 1/406 (0.2%) | 0 (0.0%) | -757 (-793 to -712) | 3.92 (3.23–4.83) | 0.92 |
| Radiogenomics | all segmented | 211 | 1.25 (1.00–1.25) [0.62–5.00] | 57 / 45 / 109 / 0 | 52% | 120; 10/192/1/8 (0) | 119 (56%) | — | 121/207 (58.5%) | 5 (2.4%) | -804 (-832 to -766) | 4.64 (3.85–5.59) | 5.81 |
| Radiogenomics | primary analysis set | 202 | 1.25 (1.00–1.25) [0.62–5.00] | 52 / 44 / 106 / 0 | 52% | 120; 9/184/1/8 (0) | 114 (56%) | — | 116/202 (57.4%) | 0 (0.0%) | -805 (-832 to -767) | 4.66 (3.88–5.61) | 6.10 |
| ACRIN | all segmented | 240 | 5.00 (3.75–5.00) [1.00–5.00] | 191 / 38 / 2 / 9 | 1% | 130; 2/115/67/55 (0) | 64 (27%) | 169 (70%) | 50/239 (20.9%) | 53 (22.1%) | -716 (-771 to -675) | 3.66 (3.05–4.49) | 0.14 |
| ACRIN | primary analysis set | 172 | 5.00 (3.75–5.00) [1.00–5.00] | 150 / 21 / 1 / 0 | 1% | 120; 1/89/49/32 (0) | 50 (29%) | 114 (66%) | 39/172 (22.7%) | 0 (0.0%) | -722 (-776 to -679) | 3.72 (3.06–4.65) | 0.16 |
| Lung3 | all segmented | 89 | 5.00 (4.00–5.00) [1.50–5.00] | 45 / 9 / 35 / 0 | 39% | 120; 0/74/6/9 (0) | 65 (73%) | — | 33/88 (37.5%) | 10 (11.2%) | -724 (-766 to -673) | 3.94 (3.53–4.81) | 0.22 |

kVp 135 (one ACRIN scan) is counted in the median only. Manufacturer (DICOM tag, as recorded):

- Lung1: SIEMENS: 324 ; CMS; Inc.: 97 ; Plastimatch: 1
- Radiogenomics: GE MEDICAL SYSTEMS: 142 ; SIEMENS: 54 ; missing: 9 ; Philips: 5 ; TOSHIBA: 1
- ACRIN: GE MEDICAL SYSTEMS: 113 ; SIEMENS: 110 ; GE MEDICAL SYSTEMS / MIMvista: 7 ; Philips: 5 ; TOSHIBA: 4 ; Philips / MIMvista: 1
- Lung3: Philips: 49 ; SIEMENS: 39 ; GE MEDICAL SYSTEMS: 1

Unreliable header entries: Lung1 'CMS; Inc.' (97) and 'Plastimatch' (1) are radiotherapy-planning / conversion software, not scanners; for these 98 Lung1 series kernel and kVp are empty. '/ MIMvista' (ACRIN) marks a re-export. The Lung1 contrast tag is empty for most enhanced scans, hence the image-based contrast flag (contrast tag set: Lung1 0, Radiogenomics 105, ACRIN 43, Lung3 34 scans).

Observed kernel strings and assigned class (all segmented):

- Lung1: B19f 142 (soft), (empty) 98 (unknown), B30f 76 (soft), B31s 31 (soft), B31f 25 (soft), B18f 23 (soft), B41f 19 (medium), B30s 6 (soft), B10f 1 (soft), B19s 1 (soft)
- Radiogenomics: LUNG 65 (sharp), STANDARD 43 (soft), B45f 40 (medium), BONEPLUS 29 (sharp), BONE 6 (sharp), B31f 3 (soft), C 3 (soft), B50f 3 (sharp), B40f 3 (medium), SOFT 2 (soft), YB 2 (sharp), B45s 2 (medium), B20f 2 (soft), B25f 1 (soft), B19f 1 (soft), B 1 (soft), B31s 1 (soft), B70f 1 (sharp), B60f 1 (sharp), I70f|2 1 (sharp), FC52 1 (sharp)
- ACRIN: STANDARD 63 (soft), SOFT 45 (soft), B30s 28 (soft), B40s 24 (medium), B31f 20 (soft), B31s 14 (soft), B41f 10 (medium), (empty) 9 (unknown), B30f 6 (soft), B40f 3 (medium), B 3 (soft), B35f 3 (soft), FC14 2 (soft), PET AC 2 (soft), C 2 (soft), B20f 1 (soft), B41s 1 (medium), LUNG 1 (sharp), FC13 1 (soft), FC04 1 (soft), YC 1 (sharp)
- Lung3: B 28 (soft), B60f 23 (sharp), A 13 (soft), B40f 9 (medium), D 7 (sharp), B70s 4 (sharp), B30s 2 (soft), B30f 1 (soft), C 1 (soft), LUNG 1 (sharp)

### A2. Marker values by acquisition factor (primary analysis sets; medians; descriptive)

| Cohort | Group | n | %LAA−950 | Mean lung HU | T4 muscle HU | T4 muscle cm² | T4 SAT cm² | Bone HU |
|---|---|---|---|---|---|---|---|---|
| Lung1 | kernel soft | 295 | 1.06 | -762 | 33.3 | 163 | 138 | 150 |
| Lung1 | kernel medium | 18 | 0.08 | -744 | 35.3 | 159 | 121 | 167 |
| Lung1 | kernel unknown | 93 | 0.72 | -739 | 38.2 | 169 | 140 | 167 |
| Lung1 | FOV truncated | 1 | 0.02 | -642 | 42.9 | 189 | 169 | 159 |
| Lung1 | FOV not truncated | 405 | 0.93 | -757 | 34.0 | 164 | 138 | 154 |
| Radiogenomics | kernel soft | 52 | 0.14 | -771 | 41.7 | 171 | 142 | 186 |
| Radiogenomics | kernel medium | 44 | 4.20 | -817 | 40.3 | 137 | 174 | 193 |
| Radiogenomics | kernel sharp | 106 | 12.24 | -810 | 52.9 | 135 | 134 | 186 |
| Radiogenomics | FOV truncated | 116 | 5.65 | -804 | 46.8 | 136 | 142 | 188 |
| Radiogenomics | FOV not truncated | 86 | 7.07 | -805 | 48.8 | 151 | 150 | 186 |
| ACRIN | kernel soft | 150 | 0.19 | -722 | 38.4 | 169 | 158 | 198 |
| ACRIN | kernel medium | 21 | 0.07 | -719 | 38.2 | 155 | 178 | 211 |
| ACRIN | kernel sharp | 1 | 0.80 | -798 | 41.4 | 189 | 10 | 299 |
| ACRIN | FOV truncated | 39 | 0.17 | -762 | 41.2 | 155 | 168 | 201 |
| ACRIN | FOV not truncated | 133 | 0.16 | -715 | 37.3 | 173 | 159 | 198 |

| Cohort | Contrast | kVp | n | T4 muscle HU | Bone HU |
|---|---|---|---|---|---|
| Lung1 | no | 120 | 201 | 32.8 | 153 |
| Lung1 | no | 140 | 75 | 33.3 | 134 |
| Lung1 | no | missing | 39 | 32.0 | 155 |
| Lung1 | yes | 120 | 37 | 39.4 | 176 |
| Lung1 | yes | missing | 54 | 43.0 | 179 |
| Radiogenomics | no | 100 | 5 | 44.3 | 210 |
| Radiogenomics | no | 120 | 74 | 44.2 | 202 |
| Radiogenomics | no | 130 | 1 | 34.7 | 302 |
| Radiogenomics | no | 140 | 8 | 45.0 | 175 |
| Radiogenomics | yes | 100 | 4 | 47.0 | 195 |
| Radiogenomics | yes | 120 | 110 | 51.9 | 183 |
| ACRIN | no | 120 | 48 | 38.7 | 200 |
| ACRIN | no | 130 | 46 | 35.0 | 198 |
| ACRIN | no | 140 | 28 | 38.8 | 192 |
| ACRIN | yes | 100 | 1 | 37.9 | 225 |
| ACRIN | yes | 120 | 41 | 43.6 | 207 |
| ACRIN | yes | 130 | 3 | 40.1 | 214 |
| ACRIN | yes | 135 | 1 | 33.0 | 139 |
| ACRIN | yes | 140 | 4 | 36.8 | 180 |

## B. Missing clinical data and how the locked code handles it (primary analysis sets)

| Cohort | Covariate | missing n | of n | coding in the locked code |
|---|---|---|---|---|
| Lung1 | age | 20 | 406 | median imputation + age_missing indicator (analyze.clinical_design) |
| Lung1 | sex | 0 | 406 | none missing |
| Lung1 | overall stage | 1 | 406 | imputed as IIIb (fillna('IIIb')) |
| Lung1 | histology | 39 | 406 | 'missing' category indicator (hist_missing) |
| Lung1 | tumour volume (GTV) | 1 | 407 | patient excluded from the development set (log_gtv.notna() rule; counted before exclusion) |
| Lung1 | non-standard codes | 3 | 406 | N4 in raw data (N stage not in the model; stage used) |
| Radiogenomics | age | 0 | 202 | median imputation + indicator (none missing) |
| Radiogenomics | pathological T | 44 | 202 | stage_missing indicator; pT2 and pT3_4 dummies = 0 (i.e. pT1 reference) |
| Radiogenomics | pathological N | 44 | 202 | coded as N0 (pN_pos = isin(['N1','N2']) is 0 when missing); no separate indicator |
| Radiogenomics | pT and pN both missing | 44 | 202 | these patients carry stage_missing = 1 |
| Radiogenomics | pTis | 5 | 202 | str[:2] = 'Ti' -> pT1 reference group |
| ACRIN | age | 0 | 172 | median imputation (none missing) |
| ACRIN | overall stage missing | 0 | 172 | reference group (with IIB and 'other') |
| ACRIN | overall stage 'other' | 1 | 172 | reference group |
| ACRIN | ECOG PS | 0 | 172 | ps_missing indicator; ps_ge1 = 0 |
| Lung1 | contrast flag | 0 | 406 | never missing (image-based flag OR tag); entered as covariate |
| Lung1 | host markers | 0 | 406 | complete case by rule (patients without all 5 markers excluded) |
| Radiogenomics | contrast flag | 0 | 202 | never missing (image-based flag OR tag); entered as covariate |
| Radiogenomics | host markers | 0 | 202 | complete case by rule (patients without all 5 markers excluded) |
| ACRIN | contrast flag | 0 | 172 | never missing (image-based flag OR tag); entered as covariate |
| ACRIN | host markers | 0 | 172 | complete case by rule (patients without all 5 markers excluded) |

Time origin of overall survival (NSCLC_ready/clinical_harmonized.csv, column os_origin): Lung1: start of treatment (per dataset); Radiogenomics: CT date; ACRIN: date of first treatment (T1 form).

Note: missing clinical covariates are handled by single (median) imputation and missing-indicator coding, not by multiple imputation as in the first protocol draft. Only the host markers are complete-case.

## C. Arms-down scans (excluded) vs arms-up scans (included)

Population = the analysis set before the arms-down rule (all 5 markers, usable OS; Lung1 also tumour volume). Log-rank test arms-down vs arms-up (unadjusted). Arms-down counts among all segmented scans and among scans with all 5 markers are given to reconcile denominators (e.g. ACRIN 53/240 vs 52/237).

| Cohort | Group | n | deaths | median OS (days, KM) | log-rank p | median age | male % | contrast % | PET/CT CT % |
|---|---|---|---|---|---|---|---|---|---|
| Lung1 | arms down (excluded) | 14 | 14 | 312 | 5.8e-04 | 62 | 71 | 21 | — |
| Lung1 | arms up (included) | 406 | 359 | 573 |  | 69 | 69 | 22 | — |
| Radiogenomics | arms down (excluded) | 5 | 0 | not reached | 0.18 | 73 | 40 | 40 | — |
| Radiogenomics | arms up (included) | 202 | 63 | not reached |  | 68 | 65 | 56 | — |
| ACRIN | arms down (excluded) | 49 | 38 | 686 | 0.83 | 64 | 78 | 8 | 96 |
| ACRIN | arms up (included) | 172 | 132 | 595 |  | 65 | 61 | 29 | 66 |

Arms-down denominators: Lung1 14/422 of all segmented, 14/421 with all 5 markers, 14/420 in the outcome set; Radiogenomics 5/211 of all segmented, 5/207 with all 5 markers, 5/207 in the outcome set; ACRIN 53/240 of all segmented, 52/237 with all 5 markers, 49/221 in the outcome set.

## D. Validation extras on the primary external sets (post hoc)

### D0. Reproduction of the locked primary results (locked primary() called with 0 bootstraps)

| Cohort | n now/locked | deaths | HR (95% CI) now / locked | LR p | C clinical → + score | score-only coefficient | check |
|---|---|---|---|---|---|---|---|
| Radiogenomics | 202/202 | 63/63 | 2.45 (0.83–7.25) / 2.45 (0.83–7.25) | 0.1 / 0.1 | 0.717→0.718 / 0.717→0.718 | -0.27 / -0.27 | MATCH |
| ACRIN | 172/172 | 132/132 | 0.69 (0.34–1.40) / 0.69 (0.34–1.40) | 0.31 / 0.31 | 0.606→0.611 / 0.606→0.611 | 0.23 / 0.23 | MATCH |

### D1–D3. Adjusted calibration slope, C of the frozen score, within-cohort standardisation

(1) Adjusted calibration slope = coefficient of the frozen linear predictor (host score) in a Cox model that also contains the cohort's clinical covariates and the contrast flag; this is the log HR per unit of the score, i.e. the slope of the incremental model that was validated (1 = Lung1 weights transport exactly, 0 = no information). Same fitted model as the locked primary test (ridge penalty 0.01); unpenalised value in brackets. The locked 'calibration slope' is the coefficient of the score fitted ALONE (no covariates), here called the unadjusted score coefficient.
(2) Harrell C of the frozen score alone (higher score = higher predicted hazard; no refitting).
(2b) C of the clinical model with the frozen score as an offset (coefficient fixed at 1; clinical coefficients refitted; unpenalised Breslow fit written for this script) vs the clinical model alone (same unpenalised fitter).
(3) Frozen weights applied to markers standardised with the cohort's OWN means/SDs; added to the clinical model (+ contrast); 1-df LR test.

| Cohort | n | deaths | (1) adjusted slope (95% CI) [unpenalised] | locked unadjusted score coefficient | (2) C score alone | (2b) C clinical → clinical + offset | (3) within-cohort z score: HR per unit (95% CI) |
|---|---|---|---|---|---|---|---|
| Radiogenomics | 202 | 63 | 0.90 (-0.19 to 1.98) [1.06] | -0.27 (-1.03 to 0.50) | 0.485 | 0.718 → 0.719 | 3.25 (0.90–11.75); per SD 1.35; p=0.07 |
| ACRIN | 172 | 132 | -0.37 (-1.07 to 0.34) [-0.40] | 0.23 (-0.30 to 0.75) | 0.516 | 0.606 → 0.572 | 0.65 (0.29–1.42); per SD 0.88; p=0.28 |

Offset fitter check: max |coefficient difference| vs lifelines (unpenalised, Efron ties) for the clinical model: Radiogenomics 5.1e-08, ACRIN 2.7e-04 (Breslow vs Efron tie handling).

Fixed-effect (inverse-variance) combination of the two adjusted slopes (descriptive; no combination rule was set in advance): 0.01 (95% CI -0.58 to 0.60), p=0.97; Cochran Q=3.67 (1 df, p=0.055).

### D4. Approximate power of each external test

Assumed effect: the Lung1 effect per unit of the frozen score is a log HR of 1 by construction. Expected shrinkage in new data, heuristic (χ² − df)/χ² from the Lung1 M2-vs-M1 test = 0.70; so two effects are used: β = 0.70 (shrunk) and β = 1 (no shrinkage). Method 1 (Schoenfeld/Hsieh–Lavori for a continuous covariate): power = Φ(|β|·SD·√(D·(1−R²)) − 1.96) + Φ(−|β|·SD·√(D·(1−R²)) − 1.96), with D deaths, SD the observed SD of the frozen score and R² from regressing the score on the cohort's clinical covariates (+ contrast). Method 2: the same with the observed standard error of the adjusted slope, power = Φ(β/SE − 1.96) + Φ(−β/SE − 1.96). Two-sided α = 0.05.

| Cohort | deaths | score SD | R² score~clinical | SE adjusted slope | power β=0.70 (method 1) | power β=1 (method 1) | power β=0.70 (method 2) | power β=1 (method 2) |
|---|---|---|---|---|---|---|---|---|
| Radiogenomics | 63 | 0.303 | 0.420 | 0.55 | 25% | 45% | 25% | 44% |
| ACRIN | 132 | 0.335 | 0.442 | 0.36 | 53% | 82% | 50% | 79% |

## E. Lung1 development model M2: proportional hazards, linearity, calibration slope (post hoc)

Lung1 primary set n=406, deaths=359. M2 = clinical (age, sex, stage, histology) + log tumour volume + contrast + 5 markers (per SD), penalizer 0.01 as in analyze.py.

### E1. Schoenfeld-residual tests (rank-transformed time; lifelines proportional_hazard_test); global test computed as in R cox.zph (Grambsch–Therneau, unscaled Schoenfeld residuals × model variance)

| Term | χ² (1 df unless stated) | p |
|---|---|---|
| age | 0.13 | 0.72 |
| age_missing | 1.82 | 0.18 |
| bone_hu_thoracic_mean | 2.25 | 0.13 |
| contrast | 0.28 | 0.6 |
| emphysema_laa950_log | 0.72 | 0.4 |
| hist_adenocarcinoma | 3.32 | 0.069 |
| hist_large_cell | 1.07 | 0.3 |
| hist_missing | 1.37 | 0.24 |
| hist_nos_other | 0.16 | 0.69 |
| log_gtv | 7.00 | 0.0082 |
| male | 0.01 | 0.93 |
| stage_IIIa | 5.02 | 0.025 |
| stage_IIIb | 5.76 | 0.016 |
| t4_sat_cm2 | 0.64 | 0.42 |
| t4_smm_cm2 | 0.55 | 0.46 |
| t4_smm_hu | 1.39 | 0.24 |
| GLOBAL | 33.66 (df 16) | 0.006 |
| host score (frozen weights) in M1 + score | 0.45 | 0.5 |

Per-term statistics from the global-test code agree with lifelines within: 0.00 χ² units.

### E2. Linearity of each marker: restricted cubic spline (4 knots at the 5th/35th/65th/95th percentiles) replacing the linear term in M2; LR test of the 2 nonlinear terms (2 df)

| Marker | LR χ² | df | p |
|---|---|---|---|
| Emphysema | 1.67 | 2 | 0.43 |
| T4 muscle area | 0.02 | 2 | 0.99 |
| T4 muscle attenuation | 0.11 | 2 | 0.95 |
| T4 subcutaneous fat | 0.28 | 2 | 0.87 |
| Thoracic bone attenuation | 2.28 | 2 | 0.32 |

### E3. Calibration slope in Lung1

- Apparent slope of the full M2 linear predictor (coefficient of the M2 LP refitted in Lung1): 1.004 (unpenalised refit 1.018). It is 1 by construction for an unpenalised model; the small excess over 1 reflects the ridge penalty 0.01 in the M2 fit.
- Bootstrap optimism-corrected slope of the M2 linear predictor (200 resamples, seed 2026; Harrell method: fit in resample, slope in resample minus slope in original data): optimism 0.268, corrected slope 0.736.
- Incremental (host-score) slope, the analogue of the external adjusted slope: apparent coefficient of the frozen host score added to M1 in Lung1 = 0.995; bootstrap optimism 0.199; optimism-corrected 0.796 (the expected adjusted slope in new data from the same population, if nothing else changed).
- Unadjusted score coefficient (score alone, the locked script's 'calibration slope' definition) in Lung1: 0.41 (95% CI 0.05 to 0.78) — reference value for the external unadjusted coefficients.

## F. Per-marker heterogeneity across the three cohorts (post hoc; extends pooled analysis C)

Model: pooled.py model A (Cox stratified by cohort, markers z-scored within cohort, cohort-specific clinical covariates + contrast, penalizer 0.01; n = 781, deaths = 554). For each marker, marker × cohort interaction terms (Radiogenomics, ACRIN vs Lung1) added: 2-df LR test; Bonferroni-adjusted p = min(1, 5p). I², Cochran Q, DerSimonian–Laird τ² and random-effects HR from the per-cohort per-SD estimates (manuscript/forest_data.csv = pooled_exploratory.md table C; recomputed now, max |Δ log HR| 1.6e-16). 95% prediction interval uses t with k − 2 = 1 df (k = 3 cohorts), hence very wide.

| Marker | interaction LR χ² (2 df) | p | Bonferroni p | Q (2 df) | Q p | I² | τ² | random-effects HR (95% CI) | 95% prediction interval |
|---|---|---|---|---|---|---|---|---|---|
| Emphysema | 0.79 | 0.67 | 1 | 2.04 | 0.36 | 2% | 0.000 | 0.96 (0.87–1.07) | 0.47–1.97 |
| T4 muscle area | 2.44 | 0.3 | 1 | 1.46 | 0.48 | 0% | 0.000 | 0.85 (0.74–0.98) | 0.35–2.09 |
| T4 muscle attenuation | 2.67 | 0.26 | 1 | 0.80 | 0.67 | 0% | 0.000 | 0.89 (0.78–1.01) | 0.39–2.03 |
| T4 subcutaneous fat | 3.11 | 0.21 | 1 | 2.22 | 0.33 | 10% | 0.001 | 0.89 (0.79–1.00) | 0.36–2.17 |
| Thoracic bone attenuation | 6.49 | 0.039 | 0.19 | 7.23 | 0.027 | 72% | 0.026 | 1.05 (0.85–1.31) | 0.09–12.62 |

## G. Post hoc sensitivity analyses of the frozen-score validation

Same locked procedure (locked primary(): frozen score added to the cohort clinical model + contrast flag when it varies, 1-df LR test), restricted to subsets defined after the locked results were known. ACRIN diagnostic-CT-only and PET/CT-only already exist in the locked output and are not repeated.

| Subset | n | deaths | HR per unit score (95% CI) | adjusted slope (95% CI) | LR p |
|---|---|---|---|---|---|
| Radiogenomics, complete clinical data (no imputed/indicator/N0-coded covariate) | 158 | 58 | 3.31 (1.03–10.58) | 1.20 (0.03 to 2.36) | 0.043 |
| Radiogenomics, soft kernel only | 52 | 18 | 2.67 (0.26–27.08) | 0.98 (-1.34 to 3.30) | 0.39 |
| Radiogenomics, soft or medium kernel (sharp excluded) | 96 | 27 | 1.64 (0.27–10.07) | 0.49 (-1.33 to 2.31) | 0.59 |
| Radiogenomics, unenhanced only | 88 | 24 | 5.07 (0.94–27.38) | 1.62 (-0.06 to 3.31) | 0.06 |
| Radiogenomics, FOV-truncated scans excluded | 86 | 29 | 2.25 (0.42–11.87) | 0.81 (-0.86 to 2.47) | 0.34 |
| ACRIN, FOV-truncated scans excluded | 133 | 105 | 1.03 (0.45–2.37) | 0.03 (-0.80 to 0.86) | 0.94 |
| ACRIN, soft kernel only | 150 | 116 | 0.59 (0.27–1.27) | -0.53 (-1.29 to 0.24) | 0.18 |

Seven post hoc subsets, no adjustment for multiplicity. A nominal p < 0.05 in any subset is not a validation result and does not change the locked NOT MET conclusions. The Radiogenomics complete-case subset removes the patients whose pT and pN are both missing (they carry the stage_missing indicator and N0 coding in the locked model).

## H. Lung1 development: host-marker LR test (M2 vs M1) under the successive analysis choices

The LR statistic in analyze.lr_test is 2 × (difference in CoxPHFitter.log_likelihood_). With penalizer = 0.01, lifelines stores the PENALISED log partial likelihood (coxph_fitter.py, Newton–Raphson: `ll_ -= elastic_net_penalty(beta, ...)`), so the locked LR tests use the penalised likelihood. Unpenalised refits (penalizer 0) are given for comparison.

| Analysis | n | deaths | penalised LR χ² (df) | p (locked method) | unpenalised χ² | unpenalised p |
|---|---|---|---|---|---|---|
| contrast in M2 only (original analyze.py), all patients (arms-down incl.) | 420 | 373 | 17.68 (6) | 0.0071 | 18.25 | 0.0056 |
| contrast in M1, all patients (arms-down incl.) — fair_comparison.md | 420 | 373 | 14.07 (5) | 0.015 | 14.59 | 0.012 |
| contrast in M1, arms-down excluded — final primary analysis | 406 | 359 | 16.94 (5) | 0.0046 | 17.45 | 0.0037 |

Order of events (PROTOCOL.md): the contrast correction and the arms-down rule were adopted after the Lung1 outcome analysis (and after the Radiogenomics result) but before any ACRIN outcome analysis.

## R2. Round-2 additions (post hoc; requested in review round 2, docs/reviews/round2/)

### R2.1 Marker medians by contrast (primary analysis sets; kernel and FOV groups are in table A2 above and in posthoc_round1.json R2.A2)

| Cohort | Group | n | %LAA−950 | Mean lung HU | T4 muscle HU | T4 muscle cm² | T4 SAT cm² | Bone HU |
|---|---|---|---|---|---|---|---|---|
| Lung1 | contrast yes | 91 | 0.32 | -735 | 41.5 | 168 | 124 | 178 |
| Lung1 | contrast no | 315 | 1.21 | -764 | 32.9 | 162 | 138 | 147 |
| Radiogenomics | contrast yes | 114 | 8.02 | -802 | 51.7 | 139 | 132 | 183 |
| Radiogenomics | contrast no | 88 | 3.51 | -811 | 44.4 | 149 | 150 | 202 |
| ACRIN | contrast yes | 50 | 0.19 | -740 | 41.3 | 165 | 151 | 205 |
| ACRIN | contrast no | 122 | 0.15 | -712 | 37.3 | 170 | 174 | 197 |

### R2.2 Tube voltage split (DICOM kVp; % of scans with kVp recorded)

| Cohort | Set | n | kVp missing | 100 | 120 | 130 | 140 | 130–140 (incl. 135) |
|---|---|---|---|---|---|---|---|---|
| Lung1 | all | 422 | 98 | 0 (0%) | 245 (76%) | 0 (0%) | 79 (24%) | 79 (24%) |
| Lung1 | prim | 406 | 93 | 0 (0%) | 238 (76%) | 0 (0%) | 75 (24%) | 75 (24%) |
| Radiogenomics | all | 211 | 0 | 10 (5%) | 192 (91%) | 1 (0%) | 8 (4%) | 9 (4%) |
| Radiogenomics | prim | 202 | 0 | 9 (4%) | 184 (91%) | 1 (0%) | 8 (4%) | 9 (4%) |
| ACRIN | all | 240 | 0 | 2 (1%) | 115 (48%) | 67 (28%) | 55 (23%) | 123 (51%) |
| ACRIN | prim | 172 | 0 | 1 (1%) | 89 (52%) | 49 (28%) | 32 (19%) | 82 (48%) |
| Lung3 | all | 89 | 0 | 0 (0%) | 74 (83%) | 6 (7%) | 9 (10%) | 15 (17%) |

### R2.3 Image-based contrast flag (aortic blood median > 100 HU, else heart blood; extract.py) vs DICOM contrast tag (ContrastBolusAgent non-empty in image_index.csv; extract.py `contrast_tag`)

| Cohort | Set | n | image+ tag+ | image+ tag− | image− tag+ | image− tag− | image flag missing | agreement | Cohen κ |
|---|---|---|---|---|---|---|---|---|---|
| Lung1 | all | 422 | 0 | 94 | 0 | 327 | 1 | 78% | 0.00 |
| Lung1 | prim | 406 | 0 | 91 | 0 | 315 | 0 | 78% | 0.00 |
| Radiogenomics | all | 211 | 97 | 14 | 8 | 92 | 0 | 90% | 0.79 |
| Radiogenomics | prim | 202 | 93 | 13 | 8 | 88 | 0 | 90% | 0.79 |
| ACRIN | all | 240 | 35 | 21 | 8 | 176 | 0 | 88% | 0.63 |
| ACRIN | prim | 172 | 28 | 18 | 4 | 122 | 0 | 87% | 0.64 |
| Lung3 | all | 89 | 32 | 31 | 2 | 24 | 0 | 63% | 0.32 |

The analysis flag is image OR tag. Lung1 has no contrast tag set in any header.

### R2.4 ACRIN post hoc sensitivity: sex mismatch and deaths with unknown date

- Deaths with unknown date: 13 ACRIN clinical records have a recorded death (os_event = 1) but no usable survival time. In the locked analysis set before the outcome filter (n = 185), 13 patients have no usable survival: 10 deaths with unknown date, 3 with vital status missing and 0 alive without follow-up time. All are already excluded by the locked outcome filter (os_days present and > 0), so no sensitivity analysis excluding them is possible; no imputation was done. Because they are deaths, their exclusion removes events from the ACRIN test.
- Clinical/image sex mismatch (PROTOCOL.md 2026-12-23: cn 15, 187, 206, 237): 2 of 4 are in the primary analysis set (015, 187). Frozen-score validation without them: n = 170, deaths = 131, HR 0.74 (0.36–1.53), adjusted slope -0.30, LR p = 0.42 (locked primary: HR 0.69, p = 0.31).

### R2.5 Power at the Lung1 bootstrap optimism-corrected incremental slope (section E3)

| Cohort | β | power (method 1) | power (method 2) | method 1 at β = shrinkage (D4) | method 1 at β = 1 (D4) |
|---|---|---|---|---|---|
| Radiogenomics | 0.80 | 31% | 30% | 25% | 45% |
| ACRIN | 0.80 | 63% | 60% | 53% | 82% |

### R2.6 Scans whose TotalSegmentator total-task mask contains L1 / L3 completely

Definition (extract.py `vertebrae_present`): the vertebra label (L1 = 31, L3 = 29) is present and does not touch the first or last axial slice of the scan. Read from features.json; spot-checked by recomputing the rule on 24 random segs/<cohort>/<pid>/total.nii.gz masks (seed 2026): 0 disagreements.

| Cohort | Set | n | L1 complete | L3 complete | L1 and L3 complete |
|---|---|---|---|---|---|
| Lung1 | all | 422 | 150 (36%) | 15 (4%) | 15 (4%) |
| Lung1 | prim | 406 | 145 (36%) | 14 (3%) | 14 (3%) |
| Radiogenomics | all | 211 | 76 (36%) | 22 (10%) | 21 (10%) |
| Radiogenomics | prim | 202 | 71 (35%) | 18 (9%) | 17 (8%) |
| ACRIN | all | 240 | 198 (82%) | 177 (74%) | 177 (74%) |
| ACRIN | prim | 172 | 138 (80%) | 121 (70%) | 121 (70%) |
| Lung3 | all | 89 | 48 (54%) | 34 (38%) | 34 (38%) |

