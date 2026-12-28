# Model: one file, fixed before the blind test

*Five weights, learned in one cohort and then never changed.*

The model was fixed on 2026-12-23, before any ACRIN 6668 outcome was analyzed. It then missed its prespecified success rule in both external cohorts. It should not guide patient care.

| File | What it tells you |
|---|---|
| [`lung1_frozen_2026-12-23.json`](lung1_frozen_2026-12-23.json) | the Lung1 mean, SD and weight of each measurement; all coefficients of the development model; measurement definitions; the secondary coronary-calcium model; checksums of code and inputs; software versions |
| [`SHA256SUMS`](SHA256SUMS) | checksums of the model file and of five study scripts: measurement, arm check, development, fixing the model, external test |

## The score

```text
score = sum of  weight × (measurement − Lung1 mean) / Lung1 SD
```

| Measurement | Lung1 mean | Lung1 SD | Weight (log HR per SD) | HR per SD (95% CI) |
|---|---:|---:|---:|---:|
| Emphysema, log(1 + % of lung below −950 HU) | 0.97 | 0.94 | −0.058 | 0.94 (0.82 to 1.08) |
| T4 muscle area, cm² | 164.2 | 33.9 | −0.153 | 0.86 (0.72 to 1.02) |
| T4 muscle attenuation, HU | 34.3 | 6.9 | −0.143 | 0.87 (0.73 to 1.03) |
| T4 subcutaneous and chest-wall fat, cm² | 149.3 | 86.1 | −0.055 | 0.95 (0.83 to 1.08) |
| Thoracic bone attenuation, HU | 159.2 | 41.2 | −0.117 | 0.89 (0.78 to 1.01) |

A higher score means a higher predicted risk of death. Every cohort uses the Lung1 means and SDs. That is what "fixed" means. The weights come from 406 patients with 359 deaths, and every interval includes 1.

## Check and use

```bash
sha256sum -c model/SHA256SUMS     # from the repository root; six lines should say OK
```

```python
from ctbodycomp import load_model, score    # after: pip install -e .
model = load_model()                         # refuses a file with the wrong checksum
```

The package ships an identical copy of the model file. Checksums prove that the files are unchanged since they were recorded. They do not prove when that was; for the dates, see the [protocol log](../docs/protocol_log.md).

License: [CC BY-NC 4.0](../LICENSE-DATA).

---

Up: [project](../README.md) · Before: [data](../data/README.md) · Next: [results](../results/README.md) · Written by: [`freeze_model.py`](../scripts/3_analysis/freeze_model.py)
