# Figures: the study in seven pictures

*If you look at only one, open Figure 4. It shows the test, and that it was not passed.*

| Figure | What it shows | Status |
|---|---|---|
| [`fig1_flow.png`](fig1_flow.png) | who was included: 406, 202 and 172 patients, and why others were left out | description |
| [`fig2_measurements.png`](fig2_measurements.png) | the five measurements on real CT images, and why arms-down scans were excluded | description |
| [`fig3_markers.png`](fig3_markers.png) | measurements differ with the type of scan: in Radiogenomics, median emphysema is 9.4% on medium or sharp kernels and 0.14% on soft ones | post hoc |
| [`fig4_validation.png`](fig4_validation.png) | the external test: HR 2.45 (0.83 to 7.25) in Radiogenomics, 0.69 (0.34 to 1.40) in ACRIN; not met in either | **prespecified**; hollow dots post hoc |
| [`fig5_forest.png`](fig5_forest.png) | each measurement within each cohort: muscle and fat mostly point the same way, bone does not | exploratory |
| [`figS2_dice.png`](figS2_dice.png) | automatic against manual outlines in Lung1: median Dice from 0.79 (esophagus) to 0.97 (lungs) | quality control |
| [`figS3_sensitivity.png`](figS3_sensitivity.png) | the result under other choices, in Lung1 and in the external cohorts | development and prespecified; hollow dots post hoc |

Each figure is explained in [docs/RESULTS.md](../docs/RESULTS.md); Figures 1, 2 and S2 are explained in [docs/METHODS.md](../docs/METHODS.md).

**Reading hazard ratios.** In Figure 4b, success needed a value above 1 with p < 0.05. In Figure 5, a value below 1 means longer survival with more of that measurement. In Figures 3 to 5, teal is Lung1, orange is Radiogenomics and violet is ACRIN.

**Missing numbers.** The script also draws S1 (ACRIN scans affected by the last selection rule) and S4 (coronary calcium). They are not in this folder. The calcium numbers are in the [reports](../results/README.md).

**How they were made.** [`make_figures_tex.py`](../scripts/4_figures/make_figures_tex.py) reads its numbers from the reports and measurements. It needs the CT scans and clinical data from TCIA, so it does not run from this repository alone; see [scripts](../scripts/README.md). The script also writes PDF and TIFF; only the PNG files are kept here. On 2026-12-28, the CT pictures of Figure 2 were flipped to the usual radiology view (patient's right on the left). No measurement changed.

License: [CC BY-NC 4.0](../LICENSE-DATA).

---

Up: [project](../README.md) · Before: [results](../results/README.md) · Next: [documents](../docs/README.md)
