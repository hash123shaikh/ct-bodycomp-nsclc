<p align="center">
  <img src=".github/banner.png" alt="Chest CT slice with muscle in red, fat in yellow and bone in green. 780 patients in three public cohorts, five automated CT measurements, one model fixed before external testing." width="100%">
</p>

<p align="center">
  <a href="https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml"><img src="https://github.com/hash123shaikh/ct-bodycomp-nsclc/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <a href="https://github.com/hash123shaikh/ct-bodycomp-nsclc/tags"><img src="https://img.shields.io/github/v/tag/hash123shaikh/ct-bodycomp-nsclc?label=version&color=8250DF" alt="version"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="python 3.10+">
  <img src="https://img.shields.io/badge/segmentation-TotalSegmentator-2E8B57" alt="TotalSegmentator">
  <img src="https://img.shields.io/badge/data-TCIA%20(public)-3B5B92" alt="TCIA public data">
  <img src="https://img.shields.io/badge/reporting-TRIPOD%2BAI-B7791F" alt="TRIPOD+AI">
  <img src="https://img.shields.io/badge/code-MIT-2EA44F" alt="MIT license">
  <img src="https://img.shields.io/badge/data-CC%20BY--NC%204.0-lightgrey" alt="CC BY-NC 4.0">
</p>

# Can a CT survival score move to another hospital?

[Results](docs/RESULTS.md) · [Methods](docs/METHODS.md) · [Dated decision log](docs/protocol_log.md) · [Use the tool](#try-it-yourself) · [Cite](#author-citation-and-licenses)

Every patient with lung cancer has a chest CT. The radiologist looks at the tumor. But the same scan has also recorded the person around it: how much muscle they have, how much fat lies inside that muscle, how dense their bones are, how damaged their lungs.

These things matter. Low muscle, fatty muscle, emphysema and weak bones have all been linked with shorter survival in lung cancer. Measuring them used to take an expert and a lot of time. Today, open software does it in minutes, on a scan the patient already has. So the idea is tempting: turn those measurements into a survival score, and put it in every radiology report.

We built such a score. Then we asked the question that decides whether it is worth anything to the next hospital.

> [!IMPORTANT]
> **The question.** Does a survival score built from CT measurements in one group of patients keep its value, **unchanged**, in patients and scans from somewhere else?
>
> **The answer in this study: no.** It helped a little where it was built. In two other groups, it did not meet the rule for success that we had written down.

The rest of this page is the story of how we found out, and what the scans themselves had to do with it.

## Two patients, one puzzle

Here are two people from the same group. Both scans are shown at the same level of the chest, with the same brightness settings.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/two-patients-dark.svg">
  <img src="docs/images/two-patients-light.svg" width="100%" alt="CT slices of two typical Lung1 patients. LUNG1-208, without contrast dye: muscle area 170 square cm, brightness 33 HU. LUNG1-037, with contrast dye, which makes the aorta white: muscle area 167 square cm, brightness 43 HU.">
</picture>

They have almost the same amount of muscle. But the muscle of the second patient measures 10 units brighter, and to our score, brighter muscle means healthier muscle. That difference alone lowers the second patient's predicted risk of death.

Is this person really healthier? Or is it the contrast dye, which was given to make the blood vessels visible and also flows through the muscle?

> [!NOTE]
> From two different people, nobody can tell. We did not pick them to make a point: a fixed rule chose the most typical patient with dye and the most typical patient without it.

Keep this puzzle in mind. It comes back later, with 780 patients.

## How we set up the test

A score can always be made to look good on the patients it was built from. The honest test is on patients it has never been fitted to, with no chance to adjust it afterwards. So we divided the work in two, with a line in between.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/workflow-dark.svg">
  <img src="docs/images/workflow-light.svg" width="100%" alt="The study in four steps. a: one pretreatment chest CT per patient; Lung1, 406 of 422 analyzed, to build the score; Radiogenomics, 202 of 211, to test it; ACRIN 6668, 172 of 251, to test it blind. b: software outlines fat, muscle, lungs and spine on real CT of patient LUNG1-001 and takes five measurements. c: hazard ratios of the five measurements in Lung1; together p = 0.0046, C-index 0.584 to 0.597. The model was fixed on 23 December 2026. d: the same score in new patients: Radiogenomics 2.45, 0.83 to 7.25, and ACRIN 6668 0.69, 0.34 to 1.40; not met in either.">
</picture>

> [!NOTE]
> **How to read it.** **(a)** Each bar is one group of patients; the pale end shows those we had to leave out. **(b)** The dashed line marks the level of the fourth thoracic vertebra (T4), where muscle and fat are measured. **(c)** Each dot is one measurement. Left of the dashed line means that more of it went with longer survival. **(d)** The same score in new patients. This time the hoped-for side is the right: a higher score should mean a higher risk.

> [!TIP]
> **Why it is done this way.** The thick line is the heart of the study. Above it, we were allowed to learn. Below it, we were only allowed to look. A score that can still be adjusted after seeing the test is not being tested.

### The patients

Everything is public and de-identified, from The Cancer Imaging Archive. The three groups come from different places, had different treatments and, above all, were scanned in different ways.

| | Lung1 | Radiogenomics | ACRIN 6668 |
|---|---|---|---|
| **Role** | ![build the score](https://img.shields.io/badge/-build%20the%20score-009090) | ![test 1, not blind](https://img.shields.io/badge/-test%201%2C%20not%20blind-C4661A) | ![test 2, blind](https://img.shields.io/badge/-test%202%2C%20blind-5B5FC7) |
| **Where** | Maastricht, Netherlands | Stanford and Palo Alto VA, USA | US multicenter trial |
| **Treatment** | radiotherapy, some with chemotherapy | surgery | chemoradiotherapy, stage III |
| **Analyzed / deaths** | 406 / 359 | 202 / 63 | 172 / 132 |
| **Slice thickness**, median | 3 mm | 1.25 mm | 5 mm |
| **Sharp filter** | 0% | 52% | 1% |
| **Contrast** | 22% | 56% | 29% |
| **Source and license** | [NSCLC-Radiomics](https://doi.org/10.7937/K9/TCIA.2015.PF0M9REI), CC BY-NC 3.0 | [NSCLC Radiogenomics](https://doi.org/10.7937/K9/TCIA.2017.7hs46erv), CC BY 3.0 | [ACRIN-NSCLC-FDG-PET](https://doi.org/10.7937/tcia.2019.30ilqfcl), CC BY 3.0 |

Of 873 scanned patients, 780 were analyzed. Most of the others had their arms beside the body, so arm muscle would have been counted as chest muscle. [Who was left out, and why](docs/METHODS.md#7-who-was-analyzed-the-patient-flow)

### The five measurements

| Measurement | What it says about the patient | How it is measured | Lung1 median |
|---|---|---|---:|
| **Muscle area** | how much muscle there is | muscle between -29 and 150 HU on one slice | 164 cm² |
| **Muscle brightness** (attenuation) | fat inside the muscle: darker means fattier | average HU of that muscle | 34 HU |
| **Fat area** | energy reserve | fat under the skin and on the chest wall, same slice | 138 cm² |
| **Bone brightness** (attenuation) | how dense the bones are | middle of each thoracic vertebra, averaged | 154 HU |
| **Emphysema** | how much lung tissue is destroyed | share of the lung below -950 HU | 0.9% |

![The measurements on real CT: lung outline and T4 level, tissues with the arms up, and an excluded scan with the arms down](figures/fig2_measurements.png)

> [!NOTE]
> **How to read it.** **(a)** The chest from the front, with the lung outline in blue. **(b)** The T4 slice with the arms up: muscle red, fat yellow, the core of the vertebra green. **(c)** A patient with the arms down. The arm bones, in pink, give it away, and the scan is excluded. In this figure the patient's left is on the left side; the other scans on this page follow the usual radiology view, with the patient's right on the left.

> [!TIP]
> **Why T4?** Most research measures muscle in the lower back, at the vertebra L3. A chest CT usually stops before it: L3 was fully visible in only 3% of the Lung1 scans. T4 is in almost every chest CT.

## Did it help where it was built?

Yes, a little. In Lung1, we first predicted survival from what doctors already know, such as age, stage and tumor size. Then we added the five measurements.

They improved the prediction (p = 0.0046), but not by much. The C-index, which says how well patients are put in order of risk, went from 0.584 to 0.597. On that scale, 0.5 is guessing and 1 is perfect. No single measurement was convincing on its own.

On 23 December 2026 we saved the score in one file, wrote down what would count as success, and stopped changing it. **To pass, it needed p < 0.05 and a hazard ratio above 1 in the new patients.**

> [!WARNING]
> **What you should know before trusting the next part.**
> - **Only ACRIN 6668 is a blind test.** We had already looked at outcomes in Radiogenomics before the model was fixed.
> - **Two decisions came after the first Lung1 results:** how contrast is handled, and leaving out arms-down scans. Both were made before any ACRIN outcome was analyzed. The main Lung1 result was below 0.05 at every step, but two of its extra checks passed only after the arm rule. [Every change, with dates](docs/METHODS.md#12-changes-to-the-plan-and-why)

## Did it work anywhere else?

![The external test: C-index with and without the score, hazard ratio of the fixed score, and gain with intervals](figures/fig4_validation.png)

> [!NOTE]
> **How to read it.** **(a)** The bar is the prediction without our score, the dot is with it. The further right the dot moves, the more the score helps. **(b)** The test itself. To pass, a line should lie clearly to the right of 1. **(c)** Left: the gain, where 0 means none. Right: how strong the score is, where 1 means as strong as in Lung1 and 0 means no effect.

No. The dots barely move.

| | Radiogenomics | ACRIN 6668 (blind) |
|---|:---:|:---:|
| Patients / deaths | 202 / 63 | 172 / 132 |
| Hazard ratio of the score (95% interval) | 2.45 (0.83 to 7.25) | 0.69 (0.34 to 1.40) |
| p | 0.10 | 0.31 |
| C-index, without and with the score | 0.717, 0.718 | 0.606, 0.611 |
| Rule for success | ![not met](https://img.shields.io/badge/-not%20met-CF222E) | ![not met](https://img.shields.io/badge/-not%20met-CF222E) |

> [!IMPORTANT]
> **The main result.** The fixed score added no measurable information in either new group.

Could we simply have had too few patients? In Radiogenomics, yes. With 63 deaths, there was only about a 31% chance of detecting an effect 80% as strong as in Lung1. ACRIN 6668 had 63%, and there the estimate even fell below 1, although its interval still includes no effect.

> [!TIP]
> **What it means.** Radiogenomics alone cannot settle the question. ACRIN 6668 says more: it was blind, it was larger in deaths, and it gave no sign that the score works. We calculated these chances after the test.

<details>
<summary><b>Each measurement on its own, in all three groups</b></summary>
<br>

Hazard ratio for one Lung1 standard deviation more of each measurement, with its 95% interval. Below 1 means longer survival. ✅ = same direction as in Lung1.

| Measurement | Lung1 | Radiogenomics | | ACRIN 6668 | |
|---|---:|---|:-:|---|:-:|
| Emphysema | 0.94 | 0.92 (0.70–1.22) | ✅ | 1.11 (0.87–1.41) | ❌ |
| Muscle area | 0.86 | 0.77 (0.56–1.07) | ✅ | 0.99 (0.77–1.27) | ✅ |
| Muscle brightness | 0.87 | 0.83 (0.61–1.13) | ✅ | 0.97 (0.77–1.23) | ✅ |
| Fat area | 0.95 | 0.70 (0.50–0.98) | ✅ | 0.90 (0.74–1.10) | ✅ |
| Bone brightness | 0.89 | 1.06 (0.86–1.31) | ❌ | 1.21 (1.01–1.45) | ❌ |

Most of these intervals include 1, so read the directions with care. [More](docs/RESULTS.md#5-marker-by-marker-in-the-external-cohorts)

</details>

## Back to the puzzle: patient or scan?

Now we can look at the question from the beginning with all 780 patients. We split every group by how the scan was made, and compared the raw measurements.

![The five measurements by group and type of scan](figures/fig3_markers.png)

> [!NOTE]
> **How to read it.** Each box is one group and one type of scan. Hollow means no contrast dye, filled means dye. Panel a is different: there, hollow is a soft image filter (kernel) and filled is a medium or sharp one. The number above each box is the median.

Look at panel c first. With dye, muscle was brighter in **all three groups**: 33 against 42 HU, 44 against 52, 37 against 41. The normal spread between Lung1 patients is 6.9 HU, so in two of the groups the gap is larger than that.

Then panel a. In Radiogenomics, the median emphysema was 0.14% on soft filters and 9.4% on medium or sharp ones (12.2% on sharp filters alone). It is tempting to blame the filter. But in the other two groups the pattern did not repeat, so the filter cannot be the whole story.

And panel e. Bone was brighter in both new groups than in Lung1. It was also the measurement that behaved least consistently: denser bone went with longer survival in Lung1, but both new estimates pointed the other way.

> [!TIP]
> **What it means.** The score learned what "normal" looks like from Lung1, where most scans had no dye and none is recorded with a sharp filter. In the new groups it met measurements unlike those it was built on.

> [!CAUTION]
> **This does not prove that the scans caused the failure.** The groups also differ in treatment, disease stage and time period. To solve the puzzle for good, the same patients would have to be scanned in both ways.

## Is there anything left?

One hope remained. Perhaps the score fails only because its scale shifts between hospitals, while inside each hospital patients with more muscle still live longer. So we compared patients only with others from their own group.

![Hazard ratio of each measurement within each group and pooled](figures/fig5_forest.png)

> [!NOTE]
> **How to read it.** Dots are single groups, diamonds are groups taken together. Left of 1 means longer survival with more of the measurement.

With Lung1 included, the five measurements were linked to survival (p = 0.0027). In the two new groups alone, they were not (p = 0.087). By the rule we had set for this analysis, that is **no evidence of a signal outside Lung1**.

> [!WARNING]
> We planned this analysis after seeing the test results. It can suggest what to study next. It cannot rescue the score.

## What we learned

Muscle, fat and bone may still matter; this study does not say otherwise. It says that a score which worked in one place should not be trusted in another until someone has checked. The way a scan is made is part of the measurement.

> [!IMPORTANT]
> **Before a hospital uses a score like this**
> 1. Record how every scan was made: filter, slice thickness, contrast and arm position.
> 2. Use the same kind of scan for everyone where possible: soft filter, arms up, whole body in the picture.
> 3. Test the score on your own patients first, and adjust it if needed.

> [!CAUTION]
> **Limits of our study.** The new groups are modest in size. The automatic outlines were checked against manual ones for organs, but not for muscle or fat. Bone brightness was not calibrated. The groups differ in more than their scans. [All results and limits](docs/RESULTS.md)

## Try it yourself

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

> [!WARNING]
> The score did not pass its own test, so it should not guide anyone's care. It is here so that others can test it. [How to test it on your own patients](src/README.md#test-the-model-on-your-cohort)

## What is in this repository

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

> [!NOTE]
> **What you can check yourself.** The measurements and scores, from the files here. The survival analysis also needs clinical data, which are not included; they are free from The Cancer Imaging Archive.

<details>
<summary><b>Words used on this page</b></summary>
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

<details>
<summary><b>Research skills behind this study</b></summary>
<br>

| Area | Evidence in this repository |
|---|---|
| **Quantitative medical image analysis** | automated segmentation and measurement on 873 CTs from three collections ([`extract.py`](scripts/2_measurement/extract.py)) |
| **Study design** | development, fixed model, blind external test, dated decision log ([`protocol_log.md`](docs/protocol_log.md)) |
| **Survival statistics** | Cox models, likelihood-ratio tests, optimism-corrected C-index, calibration, power ([`3_analysis/`](scripts/3_analysis/)) |
| **Critical evaluation** | explanation of a negative result: acquisition, positioning, case mix ([`posthoc_round1.md`](results/posthoc_round1.md)) |
| **Research software** | installable package, reproduction tests, continuous integration ([`src/`](src/ctbodycomp/), [`tests/`](tests/)) |

</details>

## Author, citation and licenses

**Hasan Shaikh**, Department of Computer Science and Engineering, Aligarh Muslim University, India. Questions are welcome as a [GitHub issue](https://github.com/hash123shaikh/ct-bodycomp-nsclc/issues).

The manuscript is in preparation. Until then, please cite this repository with GitHub's **Cite this repository** button ([CITATION.cff](CITATION.cff)), together with the three collections above and [TotalSegmentator](https://doi.org/10.1148/ryai.230024) (Wasserthal et al., 2023).

Code: [MIT](LICENSE). Data, model, results and figures: [CC BY-NC 4.0](LICENSE-DATA), because part of them comes from Lung1.
