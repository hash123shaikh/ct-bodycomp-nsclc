# Documents: how it was done, what it means, and when each decision was made

*Three documents, for three kinds of question.*

The study's answer is negative: the fixed model did not transfer to new hospitals. These pages let you judge whether the test was fair.

| Read | To find out | Start here if |
|---|---|---|
| [METHODS.md](METHODS.md) | how each step was done, with exact thresholds, and a glossary | you want to check or repeat the study |
| [RESULTS.md](RESULTS.md) | what every figure and table shows, and how to read it | you want to understand the finding |
| [protocol_log.md](protocol_log.md) | the first plan, and each later decision, problem and rerun, with its date | you want to know what was decided before the results |

The pictures on the front page are in [`images/`](images/), drawn from the study's own files by [`draw_figures.py`](images/draw_figures.py). The two CT pictures in the pipeline are a real scan, LUNG1-001, prepared by [`scan_slice.py`](images/scan_slice.py).

## Dates that matter

All from the [protocol log](protocol_log.md).

| Date | What happened |
|---|---|
| 2026-12-23 | Lung1 and Radiogenomics outcomes analyzed; contrast handling corrected; arms-down scans excluded |
| 2026-12-23 | the model fixed, then the external test and its success rule locked |
| 2026-12-24 | last change to the ACRIN scan-selection rule, still before any ACRIN outcome |
| 2026-12-24 | ACRIN tested once: success rule **not met** |
| 2026-12-25 | exploratory pooled analysis planned, then run; post hoc analyses added |

So ACRIN 6668 is the only blind test. The log is a working document in its original words: it uses British spelling, its first section is a draft that was later changed, and its file names and folders are those of the author's computer.

---

Up: [project](../README.md) · Before: [figures](../figures/README.md) · Next: [package](../src/README.md) · Raw reports: [results](../results/README.md)
