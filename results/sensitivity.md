# Sensitivity analyses — Lung1

Primary set excludes arms-down scans (humerus on T4 slice). Bootstrap resamples for optimism correction: 200. M1 = clinical + log tumour volume + contrast; M2 = M1 + 5 host markers. Last column: muscle density at T4, HR per 1 SD in M2.

| Analysis | n | deaths | C M1 | C M2 | gain | LR p (host) | Muscle density HR |
|---|---|---|---|---|---|---|---|
| S0 primary (arms-down excluded) | 406 | 359 | 0.585 | 0.598 | +0.014 | 0.0046 | 0.87 (0.73-1.03), p=0.097 |
| S0b all patients incl. 14 arms-down | 420 | 373 | 0.579 | 0.586 | +0.008 | 0.015 | 0.80 (0.68-0.94), p=0.0068 |
| S1 excl. segmentation failures (1) | 406 | 359 | 0.585 | 0.598 | +0.014 | 0.0046 | 0.87 (0.73-1.03), p=0.097 |
| S2 excl. >3 SD outliers (12) | 394 | 347 | 0.593 | 0.601 | +0.009 | 0.019 | 0.90 (0.76-1.08), p=0.26 |
| S3 complete cases | 354 | 311 | 0.578 | 0.587 | +0.009 | 0.028 | 0.90 (0.75-1.07), p=0.23 |
| S4 unenhanced scans only | 315 | 279 | 0.563 | 0.575 | +0.013 | 0.039 | 0.92 (0.77-1.10), p=0.36 |
| S4b contrast scans only | 91 | 80 | 0.650 | 0.616 | -0.034 | 0.64 | 0.91 (0.68-1.22), p=0.54 |

Segmentation failures (lung Dice < 0.5): LUNG1-246

## S5 Coronary calcium (unenhanced scans, n=315, deaths=279)

Adjusted for clinical + log tumour volume. Reference: CAC = 0.

| CAC category | n | HR | 95% CI | p |
|---|---|---|---|---|
| 0 | 47 | 1 (ref) | | |
| 1-100 | 79 | 1.42 | 0.94-2.14 | 0.094 |
| 101-400 | 67 | 1.81 | 1.18-2.76 | 0.006 |
| >400 | 122 | 1.52 | 1.01-2.30 | 0.046 |

CAC (log, per SD) added on top of M2: HR 1.17 (1.02-1.35), LR p=0.024

## Who got contrast?

| index | contrast | unenhanced |
|---|---|---|
| n | 91 | 315 |
| age, median | 67.4 | 69.0 |
| male % | 71.0 | 68.0 |
| stage I-II % | 23.0 | 35.0 |
| stage IIIb % | 56.0 | 37.0 |
| tumour vol ml, median | 56.0 | 36.0 |
| muscle HU, median | 41.5 | 32.9 |
| median OS days | 456.0 | 632.0 |
| patient ID range | LUNG1-002..LUNG1-411 | LUNG1-001..LUNG1-422 |

Contrast share by patient-ID block (IDs roughly follow inclusion order):

| patient_id | unenhanced | contrast |
|---|---|---|
| (0, 100] | 37 | 59 |
| (100, 200] | 76 | 20 |
| (200, 300] | 91 | 7 |
| (300, 422] | 111 | 5 |

## Outliers > 3 SD for visual QC (n=12)

| patient_id | markers |
|---|---|
| LUNG1-018 | t4_smm_hu z=+4.0 |
| LUNG1-098 | t4_smm_hu z=-3.5 |
| LUNG1-106 | t4_sat_cm2 z=+3.0 |
| LUNG1-170 | t4_sat_cm2 z=+3.0 |
| LUNG1-244 | t4_sat_cm2 z=+3.6 |
| LUNG1-249 | t4_smm_cm2 z=+3.2 |
| LUNG1-287 | bone_hu_thoracic_mean z=+3.0 |
| LUNG1-334 | t4_sat_cm2 z=+3.9 |
| LUNG1-362 | bone_hu_thoracic_mean z=+3.6 |
| LUNG1-367 | t4_sat_cm2 z=+3.3 |
| LUNG1-373 | t4_sat_cm2 z=+3.1 |
| LUNG1-422 | t4_sat_cm2 z=+3.8 |
