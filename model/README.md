# model/

The survival model developed in Lung1 and **fixed on 2026-12-23**, before the blind external test.

| File | Content |
|---|---|
| `lung1_frozen_2026-12-23.json` | For each of the five measurements: the Lung1 mean and SD and the weight (log hazard ratio per Lung1 SD); the full development model; measurement definitions; the secondary coronary-calcium model; provenance (checksums of code and inputs, software versions) |
| `SHA256SUMS` | Checksums of the model file and of the five scripts that produced and tested it |

**The score**

```text
score = Σ  weight_k × (measurement_k − Lung1 mean_k) / Lung1 SD_k
```

| Measurement | Lung1 mean | Lung1 SD | Weight | HR per SD |
|---|---:|---:|---:|---:|
| Emphysema, log(1 + %LAA−950) | 0.97 | 0.94 | −0.058 | 0.94 |
| T4 muscle area (cm²) | 164.2 | 33.9 | −0.153 | 0.86 |
| T4 muscle attenuation (HU) | 34.3 | 6.9 | −0.143 | 0.87 |
| T4 subcutaneous and chest-wall fat (cm²) | 149.3 | 86.1 | −0.055 | 0.95 |
| Thoracic vertebral bone attenuation (HU) | 159.2 | 41.2 | −0.117 | 0.89 |

A higher score means a higher predicted risk of death. The Lung1 means and SDs are used in every cohort; that is
what "fixed" means.

**Verify** (from the repository root): `sha256sum -c model/SHA256SUMS`

**Use**: `from ctbodycomp import load_model` (the package ships an identical copy and checks its checksum).

> [!WARNING]
> The model did not meet its prespecified criterion in either external cohort. Research use only.
