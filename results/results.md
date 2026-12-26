# Lung1 development  n=406  events=359  (of 422 segmented; arms-down scans excluded: 14)

| Model | Apparent C | Optimism-corrected C |
|---|---|---|
| M0 clinical | 0.558 | 0.532 |
| M1 + tumour volume + contrast | 0.606 | 0.584 |
| M2 + host markers | 0.624 | 0.597 |

LR test M2 vs M1 (host markers only): chi2=16.9, df=5, p=0.0046

Host markers in M2 (HR per 1 SD, adjusted for clinical + tumour volume + contrast):

| Marker | HR | 95% CI | p |
|---|---|---|---|
| Emphysema, log(1+%LAA-950) | 0.94 | 0.82-1.08 | 0.4 |
| Skeletal muscle area at T4 (cm²) | 0.86 | 0.72-1.02 | 0.082 |
| Skeletal muscle density at T4 (HU) | 0.87 | 0.73-1.03 | 0.097 |
| Subcutaneous fat area at T4 (cm²) | 0.95 | 0.83-1.08 | 0.41 |
| Thoracic vertebral bone density (HU) | 0.89 | 0.78-1.01 | 0.074 |

Secondary — coronary calcium (unenhanced only, n=315, events=279): HR per SD 1.19 (1.04-1.37), p=0.013
  CAC categories: {'0': 47, '1-100': 79, '101-400': 67, '>400': 122}

# Radiogenomics external validation  n=202  events=63
Host score (frozen Lung1 weights) HR per unit 2.45 (0.83-7.25), p=0.1
C clinical 0.717 -> +host score 0.718; LR p=0.1
Host score alone C = 0.485
