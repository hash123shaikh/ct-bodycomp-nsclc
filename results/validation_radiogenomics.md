# External validation of the frozen Lung1 model: radiogenomics
Model lung1_frozen_2026-12-23.json (sha256 c2c03b41ec3b16b8…, frozen 2026-12-23); bootstrap 200.
Segmented with all 5 markers: 207; arms-down excluded: 5; analysis set before outcome filter: 202.

Host score in this cohort: mean: -0.34, std: 0.30, min: -1.42, 50%: -0.34, max: 0.39
Marker means in Lung1 SD units (0 = Lung1 average): emphysema_laa950_log +0.86, t4_smm_cm2 -0.58, t4_smm_hu +1.85, t4_sat_cm2 +0.10, bone_hu_thoracic_mean +0.93

## Primary: host score added to the cohort clinical model (+ contrast)

| Analysis | n | deaths | HR per unit (95% CI) | HR per cohort SD | LR p | C clinical | C + score | ΔC (95% CI) | calibration slope (95% CI) |
|---|---|---|---|---|---|---|---|---|---|
| PRIMARY (arms-down excluded) | 202 | 63 | 2.45 (0.83-7.25) | 1.31 | 0.1 | 0.717 | 0.718 | +0.002 (-0.010 to +0.026) | -0.27 (-1.03-0.50) |
| S1 arms-down included | 207 | 63 | 2.41 (0.81-7.18) | 1.30 | 0.11 | 0.718 | 0.722 | +0.003 (-0.008 to +0.029) | -0.31 (-1.08-0.46) |

Pre-specified success (LR p < 0.05 and HR > 1): **NOT MET**

## Secondary (c): each marker in the adjusted model (Lung1-standardised)

| Marker | Lung1 HR/SD | cohort HR/SD (95% CI) | p | same direction |
|---|---|---|---|---|
| Emphysema, log(1+%LAA-950) | 0.94 | 0.92 (0.70-1.22) | 0.58 | yes |
| Skeletal muscle area at T4 (cm²) | 0.86 | 0.77 (0.56-1.07) | 0.12 | yes |
| Skeletal muscle density at T4 (HU) | 0.87 | 0.83 (0.61-1.13) | 0.23 | yes |
| Subcutaneous fat area at T4 (cm²) | 0.95 | 0.70 (0.50-0.98) | 0.04 | yes |
| Thoracic vertebral bone density (HU) | 0.89 | 1.06 (0.86-1.31) | 0.6 | no |

## Secondary (d): coronary calcium, unenhanced scans (n=88, deaths=24)

log(1+Agatston) per Lung1 SD: HR 1.20 (0.72-1.99), p=0.48  (Lung1: 1.19)
| CAC category | n | HR (95% CI) | p |
|---|---|---|---|
| 0 | 13 | 1 (ref) | |
| 1-100 | 21 | 0.28 (0.05-1.68) | 0.16 |
| 101-400 | 18 | 0.38 (0.06-2.21) | 0.28 |
| >400 | 36 | 0.94 (0.22-3.95) | 0.93 |
