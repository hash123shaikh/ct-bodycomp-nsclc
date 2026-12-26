# results/

The study's result reports, as written by the analysis scripts. Every report states whether it is prespecified,
exploratory or post hoc. A plain-language walk-through of all of them is in [docs/RESULTS.md](../docs/RESULTS.md).

| Report | Type | What it contains | Script |
|---|---|---|---|
| [`results.md`](results.md) | development | Lung1 models M0–M2, C-index, likelihood-ratio test, marker hazard ratios | `3_analysis/analyze.py` |
| [`sensitivity.md`](sensitivity.md) | development | Lung1 sensitivity analyses, outlier list, coronary calcium | `3_analysis/sensitivity.py` |
| [`validation_radiogenomics.md`](validation_radiogenomics.md) | **prespecified** | external test 1 (outcomes seen before the model was fixed) | `3_analysis/validate_external.py` |
| [`validation_acrin_dryrun.md`](validation_acrin_dryrun.md) | check | dry run on 9 patients without outcomes | `3_analysis/validate_external.py` |
| [`validation_acrin.md`](validation_acrin.md) | **prespecified** | external test 2, the blind test | `3_analysis/validate_external.py` |
| [`pooled_exploratory.md`](pooled_exploratory.md) | exploratory | all cohorts, stratified by cohort, markers standardized within cohort | `3_analysis/pooled.py` |
| [`posthoc_round1.md`](posthoc_round1.md) | post hoc | acquisition by cohort, arm position, calibration, power, heterogeneity, subsets | `3_analysis/posthoc_round1.py` |
| `posthoc_round1.json` | post hoc | the same results in machine-readable form (used by the figure script) | `3_analysis/posthoc_round1.py` |

> [!NOTE]
> The verdict of the study rests only on the two **prespecified** reports. Exploratory and post hoc analyses
> help explain it but cannot change it.
