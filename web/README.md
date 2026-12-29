# The website

*The study as a page you can touch: <https://hash123shaikh.github.io/ct-bodycomp-nsclc/>*

The fixed score is computed in the visitor's browser. There is no server, and nothing that is entered leaves the page.

| File | What it holds |
|---|---|
| `index.html`, `style.css`, `theme.js` | the page, its look, light and dark |
| `app.js` | sliders, charts and texts |
| `model.js` | the fixed score, as in [`model.py`](../src/ctbodycomp/model.py) |
| `data/study.json` | the model, the reported test results, and for each of the 780 patients the public TCIA number, five measurements, contrast dye and whether the body is cut off at the image edge; no outcomes |
| `ct.jpg`, `layer-*.png` | a real CT slice of LUNG1-001 at T4 and the tissue found on it, by the study's own limits |
| `fonts/` | Schibsted Grotesk (SIL Open Font License) |

**Look at it:** `python -m http.server 8080 --directory web`, then open <http://localhost:8080>.

**Make the data again:** `python scripts/5_website/export_web.py`. The slice is made by [`ct_layers.py`](../scripts/5_website/ct_layers.py), which needs the scan from TCIA.

**Same answers as Python:** `pytest tests/test_web.py` compares the scores of all 780 patients and 500 random sets of values (needs Node.js), and checks that the data file is up to date.

Scans: NSCLC-Radiomics (Lung1), CC BY-NC 3.0. Data, model and pictures here: [CC BY-NC 4.0](../LICENSE-DATA); code: [MIT](../LICENSE). A push to `main` that changes this folder publishes it. Back to the [project](../README.md).
