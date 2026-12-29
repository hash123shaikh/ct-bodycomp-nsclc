# Changelog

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
