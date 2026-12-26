# External validation of the frozen Lung1 model: acrin
Model lung1_frozen_2026-12-23.json (sha256 c2c03b41ec3b16b8…, frozen 2026-12-23); bootstrap 1000.
Segmented with all 5 markers: 237; arms-down excluded: 52; analysis set before outcome filter: 185.

Host score in this cohort: mean: -0.22, std: 0.33, min: -1.03, 50%: -0.18, max: 0.52
Marker means in Lung1 SD units (0 = Lung1 average): emphysema_laa950_log -0.48, t4_smm_cm2 +0.08, t4_smm_hu +0.66, t4_sat_cm2 +0.34, bone_hu_thoracic_mean +1.05
CT kind: {'PET/CT CT': 119, 'diagnostic CT': 66}; contrast (image/tag): 57

## Primary: host score added to the cohort clinical model (+ contrast)

| Analysis | n | deaths | HR per unit (95% CI) | HR per cohort SD | LR p | C clinical | C + score | ΔC (95% CI) | calibration slope (95% CI) |
|---|---|---|---|---|---|---|---|---|---|
| PRIMARY (arms-down excluded) | 172 | 132 | 0.69 (0.34-1.40) | 0.88 | 0.31 | 0.606 | 0.611 | +0.005 (-0.005 to +0.026) | 0.23 (-0.30-0.75) |
| S1 arms-down included | 221 | 170 | 1.06 (0.66-1.69) | 1.02 | 0.81 | 0.589 | 0.588 | -0.001 (-0.005 to +0.014) | 0.22 (-0.16-0.59) |
| S2 PET/CT CT only | 114 | 89 | 0.91 (0.36-2.25) | 0.97 | 0.83 | 0.646 | 0.647 | +0.001 (-0.009 to +0.032) | 0.72 (0.06-1.39) |
| S3 diagnostic CT only | 58 | 43 | 0.39 (0.12-1.27) | 0.72 | 0.12 | 0.593 | 0.615 | +0.022 (-0.023 to +0.092) | -0.67 (-1.58-0.24) |
| S4 lossy-compressed excluded | 169 | 130 | 0.67 (0.33-1.37) | 0.88 | 0.28 | 0.607 | 0.613 | +0.006 (-0.006 to +0.025) | 0.21 (-0.32-0.73) |

Pre-specified success (LR p < 0.05 and HR > 1): **NOT MET**

## Secondary (c): each marker in the adjusted model (Lung1-standardised)

| Marker | Lung1 HR/SD | cohort HR/SD (95% CI) | p | same direction |
|---|---|---|---|---|
| Emphysema, log(1+%LAA-950) | 0.94 | 1.11 (0.87-1.41) | 0.39 | no |
| Skeletal muscle area at T4 (cm²) | 0.86 | 0.99 (0.77-1.27) | 0.93 | yes |
| Skeletal muscle density at T4 (HU) | 0.87 | 0.97 (0.77-1.23) | 0.79 | yes |
| Subcutaneous fat area at T4 (cm²) | 0.95 | 0.90 (0.74-1.10) | 0.3 | yes |
| Thoracic vertebral bone density (HU) | 0.89 | 1.21 (1.01-1.45) | 0.035 | no |

## Secondary (d): coronary calcium, unenhanced scans (n=122, deaths=94)

log(1+Agatston) per Lung1 SD: HR 0.93 (0.75-1.16), p=0.52  (Lung1: 1.19)
| CAC category | n | HR (95% CI) | p |
|---|---|---|---|
| 0 | 43 | 1 (ref) | |
| 1-100 | 35 | 0.59 (0.34-1.02) | 0.059 |
| 101-400 | 20 | 1.09 (0.58-2.03) | 0.79 |
| >400 | 24 | 0.63 (0.33-1.19) | 0.15 |
