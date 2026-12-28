<p align="center">
  <img src=".github/banner.png" alt="Chest CT slice with muscle in red, fat in yellow and bone in green. 780 patients in three public cohorts, five automated CT measurements, one model fixed before external testing." width="100%">
</p>

# Can a CT survival score move to another hospital?

**We built one, locked it, and tested it on two new groups of patients. It did not pass.**

[Results](docs/RESULTS.md) · [Methods](docs/METHODS.md) · [Dated decision log](docs/protocol_log.md) · [Use the tool](#measure-your-own-scans) · [Cite](#author-citation-and-licenses) · [![tests](https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml/badge.svg)](https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml)

A chest CT taken for lung cancer shows more than the tumor. It also shows the patient: how much muscle they have, how much fat, how dense their bones are, how damaged their lungs. Software can now measure all of this in minutes, with no extra scan. It is tempting to turn those numbers into a survival score.

But look at two patients from the same cohort.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/two-patients-dark.svg">
  <img src="docs/images/two-patients-light.svg" width="100%" alt="Two typical patients from Lung1 with almost the same muscle area. LUNG1-208, scanned without contrast dye: 170 square cm and 33 HU. LUNG1-037, scanned with contrast dye: 167 square cm and 43 HU.">
</picture>

They have almost the same amount of muscle, but in the second scan it looks brighter. Our score reads brighter muscle as healthier muscle, so that difference alone lowers the second patient's predicted risk. Is it the patient, or the dye?

<sub>Each was picked by a fixed rule as the most typical patient of their scan group.</sub>

A score that cannot tell those apart may work in one hospital and fail in the next. So we tested exactly that.

## What the software measures

Five numbers from one routine scan, with no outline edited by hand.

![Real CT images: lung outline, muscle, fat and bone at the T4 level, and a scan with the arms down that was excluded](figures/fig2_measurements.png)

| Measurement | What it says about the patient |
|---|---|
| **Muscle area** | how much muscle there is |
| **Muscle brightness** (attenuation) | how much fat is inside the muscle: darker means fattier |
| **Fat area** | energy reserve |
| **Bone brightness** (attenuation) | how dense the bones are |
| **Emphysema** | how much lung tissue is destroyed |

Muscle and fat are measured at the fourth thoracic vertebra (T4). Most research uses the lower back (L3), but a chest CT usually stops before it: L3 was fully visible in only 3% of the scans we built the score on.

## Build it once, lock it, then test

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline-dark.svg">
  <img src="docs/images/pipeline-light.svg" width="100%" alt="Six steps: one chest CT per patient; software outlines muscle, fat, bone and lungs; five measurements; one score learned from 406 Lung1 patients; the model fixed on 23 December 2026; the same score tested in Radiogenomics, 202 patients, not blind, and ACRIN 6668, 172 patients, blind. The success rule was not met in either.">
</picture>

We learned the score from 406 patients in the Netherlands (Lung1). There, the five numbers added a little to what age, stage and tumor size already tell: the C-index, where 0.5 is guessing and 1 is perfect, rose from 0.584 to 0.597 (p = 0.0046).

Then we locked the model file and wrote down what would count as success: **p below 0.05 and a hazard ratio above 1**, meaning that a higher score goes with a higher risk of death.

Two things you should know about that lock:

- **Only ACRIN 6668 is a blind test.** We had already looked at outcomes in Radiogenomics before the model was fixed.
- **Two choices came after the first Lung1 results:** how contrast is handled, and leaving out scans with the arms down. Both were made before any ACRIN outcome was analyzed. The main Lung1 result was below 0.05 at every step, but two of its extra checks only passed after the arm rule. [Every change, with dates](docs/METHODS.md#12-changes-to-the-plan-and-why)

## The answer was no, twice

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/transfer-test-dark.svg">
  <img src="docs/images/transfer-test-light.svg" width="100%" alt="The fixed score did not pass in either new cohort. Lung1, development: C-index 0.584 to 0.597. Radiogenomics: 0.717 to 0.718, hazard ratio 2.45, interval 0.83 to 7.25, p = 0.10, not met. ACRIN 6668, blind: 0.606 to 0.611, hazard ratio 0.69, interval 0.34 to 1.40, p = 0.31, not met.">
</picture>

In both new groups, adding the score changed almost nothing.

Was the test too small to see an effect? For Radiogenomics, quite possibly. With 63 deaths, it had about a 31% chance of detecting an effect 80% as strong as in Lung1. ACRIN 6668 had 63%, and its estimate still fell below 1, although the interval includes no effect. That makes ACRIN the more informative test. (These chances were worked out afterwards.)

## The scans were different too

The three groups were not scanned alike. Dye was used in 22%, 56% and 29% of scans. Radiogenomics used thin slices and, in about half of its scans, a "sharp" image filter that no Lung1 scan is recorded as using. And the measurements differed along with the scans.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/scan-shift-dark.svg">
  <img src="docs/images/scan-shift-light.svg" width="100%" alt="Muscle looked brighter on scans made with contrast. Median without and with contrast: Lung1 33 and 42 HU, Radiogenomics 44 and 52 HU, ACRIN 6668 37 and 41 HU. One dot is one patient, and the groups are different patients.">
</picture>

- **Muscle** was brighter with contrast in all three groups, by 4 to 9 HU. The normal spread between Lung1 patients is 6.9 HU.
- **Emphysema** in Radiogenomics had a median of 12.2% on sharp scans and 0.14% on soft ones. In the other two groups the pattern did not repeat, so the filter is not the whole story.
- **Bone** was the least stable. Denser bone went with longer survival in Lung1, but the estimates pointed the other way in both new groups.

These are different patients with different treatments, so this **does not prove that the scans caused the failure**. It shows that the fixed score met measurements unlike those it was built on.

Is anything left inside each hospital? Looking within each group, the five measurements were linked to survival when Lung1 was included (p = 0.0027), but not in the two new groups alone (p = 0.087). By the rule we set for that analysis, there is no evidence of a signal outside Lung1.

## What we would tell a hospital

The study does not show that muscle or fat are unimportant. It shows that a score like this should not be trusted just because it worked somewhere else. Before using one:

1. **Record how each scan was made:** image filter, slice thickness, contrast and arm position.
2. **Prefer the same kind of scan for everyone:** soft filter, arms up, whole body in the picture.
3. **Test it on your own patients first**, and adjust it to them if needed.

**What to hold against us:** the new groups are modest in size, and they differ in treatment and era as well as scanning. The automatic outlines were checked against manual ones for organs, but not for muscle or fat. Bone brightness was not calibrated. [All results and limits](docs/RESULTS.md)

## Measure your own scans

You need Python 3.10 or later. This scores one patient from the study, with no scan and no GPU:

```bash
git clone https://github.com/hash123shaikh/ct-bodycomp-nsclc.git
cd ct-bodycomp-nsclc
pip install -e .
```

```python
import pandas as pd
from ctbodycomp import score

patients = pd.read_csv("data/ct_measurements_all.csv")
one = patients[patients.patient_id == "LUNG1-001"]
print(score(one)[["patient_id", "score"]])   # 0.049975; the Lung1 average is 0
```

<details>
<summary><b>Measure a new CT, then score it</b></summary>
<br>

This adds [TotalSegmentator](https://github.com/wasserth/TotalSegmentator), a large download. The scan must be a NIfTI file in Hounsfield units.

```bash
pip install -e ".[segment]"
ctbodycomp measure ct.nii.gz segs/patient001 --segment --out patient001.json    # no GPU? add --device cpu
```

```python
import json
import pandas as pd
from ctbodycomp import score

patient = pd.DataFrame([json.load(open("patient001.json"))])
print(score(patient)[["score", "score_usable"]])
```

Two of the TotalSegmentator tasks used here, `tissue_types` and `coronary_arteries`, need a license from its authors, which is free for academic use.

</details>

<details>
<summary><b>Score the whole study</b></summary>
<br>

Arm positions are in a separate file. Join them first; otherwise, scans with the arms down are scored too, and nothing warns you.

```python
import pandas as pd
from ctbodycomp import score

keys = ["dataset", "patient_id"]
m = pd.read_csv("data/ct_measurements_all.csv")
arms = pd.read_csv("data/arm_position.csv")[keys + ["arms_down_t4"]]
scored = score(m.merge(arms, on=keys))
print(scored.groupby("dataset").score_usable.sum())   # acrin 185, lung1 407, radiogenomics 202
```

The main analysis has 780 of these 794 patients: 13 had no usable survival data and one had no tumor volume.

</details>

The score did not pass its own test, so it should not guide anyone's care. It is here so that others can test it. [How to test it on your own patients](src/README.md#test-the-model-on-your-cohort)

## Look inside

Every folder has its own short guide.

| Folder | What you find there |
|---|---|
| [data](data/README.md) | the measurements of all 873 scanned patients |
| [model](model/README.md) | the locked score: five weights in one file |
| [results](results/README.md) | the reports as the code wrote them, marked prespecified, exploratory or post hoc |
| [figures](figures/README.md) | the figures of the paper |
| [docs](docs/README.md) | methods, results explained, and the dated log of decisions |
| [src](src/README.md) | the tool you can install |
| [scripts](scripts/README.md) | the study's code, as it ran |
| [tests](tests/README.md) | checks that the tool still gives the study's scores |

**What you can check yourself:** the measurements and scores, from the files here. The survival analysis also needs clinical data, which are not included here. You can get them for free from The Cancer Imaging Archive.

<details>
<summary><b>The three patient groups</b></summary>
<br>

All data are public and de-identified, from The Cancer Imaging Archive.

| | Lung1 | Radiogenomics | ACRIN 6668 |
|---|---|---|---|
| **Role** | build the score | test 1, not blind | test 2, blind |
| **Where** | Maastricht, Netherlands | Stanford and Palo Alto VA, USA | US multicenter trial |
| **Treatment** | radiotherapy, some with chemotherapy | surgery | chemoradiotherapy, stage III |
| **Analyzed / deaths** | 406 / 359 | 202 / 63 | 172 / 132 |
| **Slice thickness**, median | 3 mm | 1.25 mm | 5 mm |
| **Sharp filter** | 0% | 52% | 1% |
| **Contrast** | 22% | 56% | 29% |
| **Source and license** | [NSCLC-Radiomics](https://doi.org/10.7937/K9/TCIA.2015.PF0M9REI), CC BY-NC 3.0 | [NSCLC Radiogenomics](https://doi.org/10.7937/K9/TCIA.2017.7hs46erv), CC BY 3.0 | [ACRIN-NSCLC-FDG-PET](https://doi.org/10.7937/tcia.2019.30ilqfcl), CC BY 3.0 |

Of 873 scanned patients, 780 were analyzed. Most of the others had their arms down. [Who was left out, and why](docs/METHODS.md#7-who-was-analyzed-the-patient-flow)

</details>

<details>
<summary><b>Words used here</b></summary>
<br>

| Word | Meaning |
|---|---|
| **HU** (Hounsfield unit) | brightness on CT: air is -1000, water 0, muscle about 30 to 60 |
| **Contrast** | a dye given into a vein before some scans |
| **Kernel, or filter** | how the image is built: soft is smooth, sharp is crisp but noisier |
| **C-index** | how often the patient who dies first had the higher predicted risk: 0.5 is guessing |
| **Hazard ratio** | how the risk of death changes as the score goes up by one: 1 means no change |
| **Blind** | nobody had looked at the outcomes before the model was fixed |

[More terms](docs/METHODS.md#13-glossary)

</details>

## Author, citation and licenses

**Hasan Shaikh**, Department of Computer Science and Engineering, Aligarh Muslim University, India. Questions are welcome as a [GitHub issue](https://github.com/hash123shaikh/ct-bodycomp-nsclc/issues).

The manuscript is in preparation. Until then, please cite this repository with GitHub's **Cite this repository** button ([CITATION.cff](CITATION.cff)), together with the three collections above and [TotalSegmentator](https://doi.org/10.1148/ryai.230024) (Wasserthal et al., 2023).

Code: [MIT](LICENSE). Data, model, results and figures: [CC BY-NC 4.0](LICENSE-DATA), because part of them comes from Lung1.
