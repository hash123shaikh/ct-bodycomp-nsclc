# Corrected comparison (2026-12-23): contrast flag in BOTH models
analyze.py adds the contrast flag only to M2, so its "M2 vs M1" test mixes contrast with host markers.
Script: /mnt/data2/code/host_biomarkers/fair_lr.py (500 bootstraps)

| Model | Apparent C | Optimism-corrected C |
|---|---|---|
| M1 + tumour volume + contrast | 0.600 | 0.579 |
| M2 = same + 5 host markers | 0.614 | 0.587 |

LR test, host markers only: chi2=14.1, df=5, p=0.015  (uncorrected analyze.py: chi2=17.7, df=6, p=0.0071)
Contrast-enhanced scans: 94 of 420.
