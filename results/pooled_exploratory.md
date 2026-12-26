# EXPLORATORY pooled analysis (not a validation; plan in PROTOCOL.md 2026-12-25)

Cox stratified by cohort; markers z-scored within cohort (HR per within-cohort SD); each cohort's own clinical covariates + contrast. Arms-down excluded unless stated.

## Joint test of the 5 markers (5-df LR test on top of clinical model)

| Analysis | n by cohort | deaths | joint p |
|---|---|---|---|
| A all cohorts | ACRIN 172, Lung1 407, Radiogenomics 202 | 554 | 0.00265 |
| B without Lung1 | ACRIN 172, Radiogenomics 202 | 195 | 0.0865 |
| D1 all cohorts, arms-down incl. | ACRIN 221, Lung1 421, Radiogenomics 207 | 606 | 0.0124 |
| D2 without Lung1, arms-down incl. | ACRIN 221, Radiogenomics 207 | 233 | 0.207 |

## HR per within-cohort SD (joint model)

| Marker | Lung1 only | A all cohorts | p | B without Lung1 | p |
|---|---|---|---|---|---|
| Emphysema, log(1+%LAA-950) | 0.92 (0.80-1.05) | 0.97 (0.88-1.08) | 0.616 | 1.04 (0.87-1.23) | 0.674 |
| Skeletal muscle area at T4 (cm²) | 0.84 (0.71-0.99) | 0.87 (0.76-0.99) | 0.030 | 0.91 (0.73-1.13) | 0.391 |
| Skeletal muscle density at T4 (HU) | 0.87 (0.74-1.03) | 0.87 (0.77-0.98) | 0.021 | 0.89 (0.74-1.08) | 0.238 |
| Subcutaneous fat area at T4 (cm²) | 0.93 (0.82-1.06) | 0.90 (0.81-0.99) | 0.038 | 0.82 (0.68-0.98) | 0.031 |
| Thoracic vertebral bone density (HU) | 0.90 (0.80-1.02) | 0.99 (0.90-1.09) | 0.850 | 1.16 (0.99-1.37) | 0.069 |

## C) Heterogeneity across cohorts

Marker x cohort interactions (10-df LR test): p = 0.207

| Marker | Lung1 | Radiogenomics | ACRIN |
|---|---|---|---|
| Emphysema, log(1+%LAA-950) | 0.92 (0.80-1.05), p=0.23 | 0.91 (0.66-1.26), p=0.58 | 1.09 (0.89-1.33), p=0.39 |
| Skeletal muscle area at T4 (cm²) | 0.84 (0.71-0.99), p=0.04 | 0.74 (0.51-1.08), p=0.12 | 0.99 (0.73-1.33), p=0.93 |
| Skeletal muscle density at T4 (HU) | 0.87 (0.74-1.03), p=0.10 | 0.81 (0.58-1.14), p=0.23 | 0.97 (0.76-1.23), p=0.79 |
| Subcutaneous fat area at T4 (cm²) | 0.93 (0.82-1.06), p=0.29 | 0.72 (0.53-0.99), p=0.04 | 0.88 (0.70-1.11), p=0.30 |
| Thoracic vertebral bone density (HU) | 0.90 (0.80-1.02), p=0.11 | 1.08 (0.81-1.43), p=0.60 | 1.25 (1.02-1.53), p=0.04 |

(per-cohort joint p: Lung1 0.00443, Radiogenomics 0.122, ACRIN 0.276)

## E) Coronary calcium, unenhanced scans only (HR per within-cohort SD of log(1+Agatston))

| Cohorts | n | deaths | HR (95% CI) | p |
|---|---|---|---|---|
| all cohorts | 527 | 397 | 1.13 (1.01-1.26) | 0.0327 |
| without Lung1 | 211 | 118 | 1.00 (0.81-1.22) | 0.984 |
| Lung1 | 316 | 279 | 1.17 (1.02-1.34) | 0.0242 |
| Radiogenomics | 89 | 24 | 1.24 (0.72-2.14) | 0.432 |
| ACRIN | 122 | 94 | 0.93 (0.74-1.17) | 0.522 |
