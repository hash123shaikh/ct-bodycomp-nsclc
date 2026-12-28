# Package: measure your own CT scans the same way

*Same measurement code, same fixed model, on your patients.*

`ctbodycomp` measures a chest CT with the functions used in the study and applies the fixed Lung1 model. The model did not meet its success rule in either external cohort. Use it to repeat the test on your own data, not for patient care.

| File | What it does | In | Out |
|---|---|---|---|
| [`cli.py`](ctbodycomp/cli.py) | the `ctbodycomp` command | a CT or a table | JSON or CSV |
| [`measure.py`](ctbodycomp/measure.py) | runs TotalSegmentator, then measures one CT and checks arm position | CT in HU (NIfTI), optional tumor mask | the five measurements, contrast flag, arm position and secondary values |
| [`model.py`](ctbodycomp/model.py) | loads the fixed model, checks its checksum, computes the score | table of measurements | the table plus `score` and `score_usable` |
| [`_features.py`](ctbodycomp/_features.py) | the study's measurement functions; do not edit | CT and label maps | all measurements |
| [`data/lung1_frozen_2026-12-23.json`](ctbodycomp/data/lung1_frozen_2026-12-23.json) | the fixed model, identical to the one in [`model/`](../model/README.md) | | |
| [`__init__.py`](ctbodycomp/__init__.py) | what you can import: `MARKERS`, `load_model`, `prepare`, `score` | | |

## Run it

From the repository root, with Python 3.10 or later:

```bash
pip install -e .              # enough to score measurements you already have
pip install -e ".[segment]"   # adds TotalSegmentator, to measure new scans

ctbodycomp measure ct.nii.gz segs/patient001 --segment --out patient001.json
ctbodycomp score my_measurements.csv --out my_scores.csv
```

`--segment` uses a GPU by default (`--device` changes that). The `tissue_types` and `coronary_arteries` tasks need a license from the TotalSegmentator authors, free for academic use. Other options: `--gtv` for a tumor mask, `--contrast-tag` if the DICOM header records contrast.

`measure` writes JSON and the `score` command reads CSV. To go from one to the other:

```python
import json
import pandas as pd
pd.DataFrame([json.load(open("patient001.json"))]).to_csv("my_measurements.csv", index=False)
```

The table to score needs `laa950_pct` (or `emphysema_laa950_log`), `t4_smm_cm2`, `t4_smm_hu`, `t4_sat_cm2` and `bone_hu_thoracic_mean`. The [data dictionary](../data/README.md) defines them.

**Include `arms_down_t4`.** The study excluded arms-down scans. With this column, `score` leaves them blank. Without it, they are scored and nothing warns you.

## Test the model on your cohort

1. Measure one pretreatment CT per patient.
2. Keep patients with all five measurements and the arms up.
3. Compute the score. Do not re-standardize it to your own patients.
4. Add it to your clinical Cox model, with the contrast flag, and run a likelihood-ratio test with one degree of freedom.
5. The study's rule for success was p < 0.05 and a hazard ratio above 1.

The code is under the [MIT license](../LICENSE). The model file is [CC BY-NC 4.0](../LICENSE-DATA).

---

Up: [project](../README.md) · Before: [documents](../docs/README.md) · Next: [tests](../tests/README.md)
