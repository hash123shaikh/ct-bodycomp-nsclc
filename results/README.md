# Results: the model did not transfer

*It helped a little where it was built. It did not help anywhere else.*

The rule was set in advance: p < 0.05 and a hazard ratio above 1. Neither external cohort met it.

| Cohort | Patients / deaths | Result | Verdict |
|---|---:|---|---|
| Lung1, development | 406 / 359 | C-index 0.584 to 0.597, p = 0.0046 | small gain |
| Radiogenomics, external | 202 / 63 | HR 2.45 (0.83 to 7.25), p = 0.10 | **not met** |
| ACRIN 6668, external and blind | 172 / 132 | HR 0.69 (0.34 to 1.40), p = 0.31 | **not met** |

HR is per unit of the fixed score, with its 95% CI. In ACRIN it is below 1, but the interval includes no effect.

## Find the right report

These files are as the analysis scripts wrote them. For a guided tour, read [docs/RESULTS.md](../docs/RESULTS.md).

| Report | Question | Status | Script |
|---|---|---|---|
| [`results.md`](results.md) | Do the five measurements help in Lung1? It ends with an early look at Radiogenomics. | development | [`analyze.py`](../scripts/3_analysis/analyze.py) |
| [`sensitivity.md`](sensitivity.md) | Does the Lung1 result survive other choices? Also: outliers, coronary calcium, who got contrast. | development | [`sensitivity.py`](../scripts/3_analysis/sensitivity.py) |
| [`validation_radiogenomics.md`](validation_radiogenomics.md) | Does the fixed score work in Radiogenomics? | **prespecified**, not blind | [`validate_external.py`](../scripts/3_analysis/validate_external.py) |
| [`validation_acrin_dryrun.md`](validation_acrin_dryrun.md) | Is everything ready for ACRIN? Counts and scores only, no outcomes. | check before the test | `validate_external.py --dry-run` |
| [`validation_acrin.md`](validation_acrin.md) | Does the fixed score work in ACRIN 6668? | **prespecified**, blind | `validate_external.py` |
| [`pooled_exploratory.md`](pooled_exploratory.md) | Is there any signal within each cohort? p = 0.0027 with Lung1, 0.087 without. | exploratory | [`pooled.py`](../scripts/3_analysis/pooled.py) |
| [`posthoc_round1.md`](posthoc_round1.md) | Why did it fail? Scan differences, arm position, calibration, power, subsets. | post hoc | [`posthoc_round1.py`](../scripts/3_analysis/posthoc_round1.py) |
| [`posthoc_round1.json`](posthoc_round1.json) | The same post hoc numbers for a computer; the figure script reads them. | post hoc | `posthoc_round1.py` |

## What the labels mean

- **Prespecified.** Analysis and success rule were written down before any ACRIN outcome was analyzed. The verdict rests only on these two reports. Radiogenomics outcomes had already been seen before the model was fixed, so ACRIN is the only blind test.
- **Development.** Two choices were made after Lung1 outcomes had been seen, but before any ACRIN outcome: adding contrast to the comparison model, and leaving out arms-down scans. Section H of the post hoc report shows the effect of each.
- **Exploratory.** Planned on 2026-12-25, after the external results, and written down before it was run.
- **Post hoc.** Chosen after all results were known. One of seven subsets reached p = 0.043, with no correction for multiple tests. It does not change the verdict.

Two small differences are expected. The pooled report counts 407 Lung1 patients, not 406, because it does not need the tumor volume. `sensitivity.md` gives C-indices of 0.585 and 0.598, not 0.584 and 0.597, because each script ran its own bootstrap correction.

License: [CC BY-NC 4.0](../LICENSE-DATA).

---

Up: [project](../README.md) · Before: [model](../model/README.md) · Next: [figures](../figures/README.md)
