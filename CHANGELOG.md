# Changelog

## Website, 1 January 2027

**Changed**
- The website shows one numbered step at a time, with Back and Next buttons, and has the look of the portfolio. Nothing was removed: the filters open with one click, and old links still work.
- Every step of the website explains what you see, how to read it, what was found and what to keep in mind, with the technical words in plain language.

Data, models and results are unchanged.

## 1.2.0, 29 December 2026

**Added**
- The website shows the real CT slice of every one of the 780 patients, with muscle, fat, bone and emphysema in color
- A patient list with search, groups and order by score; buttons for previous, next and random; a link for each patient
- Two tests: every patient has a scan, and the colored areas fit the measurements

Data, model and results are the same as in 1.0.0.

## 1.1.1, 29 December 2026

**Changed**
- The website now has a list of all 780 patients and a button at the top that leads to it

Data, model and results are the same as in 1.0.0.

## 1.1.0, 29 December 2026

**Added**
- An [interactive website](https://hash123shaikh.github.io/ct-bodycomp-nsclc/): switch muscle, fat, bone and emphysema on and off on a real CT slice, build the score for any of the 780 patients, and see the external test and the differences between scans
- Two tests: the website gives the same scores as the package, and its data file is up to date

Data, model and results are the same as in 1.0.0.

## 1.0.1, 29 December 2026

Clearer pages and one corrected figure. **The data, the fixed model and every result are the same as in 1.0.0.**

**Corrected**
- Figure 2 and the banner now show the CT in the usual radiology view, with the patient's right side on the left of the picture. Before, they were mirrored. No measurement is affected

**Added**
- An opening picture, a workflow figure and notes that explain the figures in the README
- A guide in every main folder
- This changelog

**Changed**
- The title in the citation file

## 1.0.0, 26 December 2026

The first public version.

- **Software:** measures muscle, fat, bone and emphysema on a chest CT with TotalSegmentator, and scores a patient with the fixed model
- **Fixed model:** built on Lung1 and frozen on 23 December 2026, with checksums
- **Data:** CT measurements for 873 patients from three public cohorts, without images, clinical variables or outcomes
- **Results:** the model improved prediction a little in Lung1 (C-index 0.584 to 0.597) and did not transfer to Radiogenomics or ACRIN 6668
- **Tests:** run automatically on every push
