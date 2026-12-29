# Tests: does the package still give the study's numbers?

*Eight quick checks that the package, the website and the study have not drifted apart.*

They use only files in this repository: no scans, no outcomes, no GPU. They run on every push and pull request, on Python 3.10 and 3.12 ([workflow](../.github/workflows/tests.yml)).

| File | Checks | Compared with |
|---|---|---|
| [`test_features_verbatim.py`](test_features_verbatim.py) | every measurement function in the package is identical to the study code | [`extract.py`](../scripts/2_measurement/extract.py) |
| [`test_model.py`](test_model.py) | the packaged model has the right checksum and comes from 406 patients | [the model](../model/README.md) |
| | Radiogenomics: 202 scores, mean −0.34, SD 0.30 | [`validation_radiogenomics.md`](../results/validation_radiogenomics.md) |
| | ACRIN: 185 scores, mean −0.22, SD 0.33 | [`validation_acrin.md`](../results/validation_acrin.md) |
| [`test_web.py`](test_web.py) | the website gives the same scores as the package, for all 780 patients and 500 random sets of values | [`model.py`](../src/ctbodycomp/model.py) |
| | every patient has a scan, and the colored muscle and fat fit the measurements | [`ct_measurements_all.csv`](../data/README.md) |
| | the website's data file is up to date | [`export_web.py`](../scripts/5_website/export_web.py) |

ACRIN has 185 scores here and 172 patients in the final test, because 13 have no usable survival data.

## Run them

From the repository root:

```bash
pip install -e ".[test]"
pytest
```

**What they do not check.** Passing means the scores are reproduced. It does not repeat the survival analysis, which needs clinical data from TCIA, or the segmentation. It also does not mean the model works: it [did not transfer](../results/README.md).

---

Up: [project](../README.md) · Before: [package](../src/README.md) · Start again: [scripts](../scripts/README.md)
