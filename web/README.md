# The website

*The study as a page you can touch: <https://hash123shaikh.github.io/ct-bodycomp-nsclc/>*

The fixed score is computed in the visitor's browser. There is no server, and nothing that is entered leaves the page.

| File | What it holds |
|---|---|
| `index.html`, `style.css`, `theme.js` | the page, its look, light and dark |
| `steps.js`, `steps.css` | one numbered step at a time, with Back and Next; fonts and colors of the portfolio. Without JavaScript all steps are on one page |
| `app.js` | sliders, charts and texts |
| `model.js` | the fixed score, as in [`model.py`](../src/ctbodycomp/model.py) |
| `data/study.json` | the model, the reported test results, and for each of the 780 patients the public TCIA number, five measurements, contrast dye and whether the body is cut off at the image edge; no outcomes |
| `ct/ID.webp` | the real CT slice of each of the 780 patients, at the middle of T4 |
| `ct/ID.png` | what the software found on it, by the study's own limits; values added up per pixel and multiplied by 16: 1 muscle, 2 fat, 4 vertebra, 8 lung outline and emphysema |
| `ct/index.json` | width of each picture in mm |
| `fonts/` | Source Serif 4, Source Sans 3 and Schibsted Grotesk (SIL Open Font License) |

**Look at it:** `python -m http.server 8080 --directory web`, then open <http://localhost:8080>.

**Make the data again:** `python scripts/5_website/export_web.py`. The slices are made by [`ct_layers.py`](../scripts/5_website/ct_layers.py), which needs the scans from TCIA and their label maps. It writes a patient only if muscle and fat on the slice equal the study's values.

**Same answers as Python:** `pytest tests/test_web.py` compares the scores of all 780 patients and 500 random sets of values (needs Node.js), and checks that the data file is up to date, that every patient has a scan, and that the colored areas fit the measurements.

**Link to one patient:** add `?patient=LUNG1-037` to the address.

Scans, cropped and made smaller: [NSCLC-Radiomics](https://doi.org/10.7937/K9/TCIA.2015.PF0M9REI) (CC BY-NC 3.0), [NSCLC Radiogenomics](https://doi.org/10.7937/K9/TCIA.2017.7hs46erv) (CC BY 3.0) and [ACRIN-NSCLC-FDG-PET](https://doi.org/10.7937/tcia.2019.30ilqfcl) (CC BY 3.0), from TCIA. Data, model and pictures here: [CC BY-NC 4.0](../LICENSE-DATA); code: [MIT](../LICENSE). A push to `main` that changes this folder publishes it. Back to the [project](../README.md).
