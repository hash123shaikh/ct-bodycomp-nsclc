"""The website gives the same scores as the package, and its data file is up to date."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ctbodycomp import score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/5_website"))
from export_web import export  # noqa: E402

FIELDS = ["laa950_pct", "t4_smm_cm2", "t4_smm_hu", "t4_sat_cm2", "bone_hu_thoracic_mean"]


def test_data_file_is_up_to_date():
    study = json.loads((ROOT / "web/data/study.json").read_text())
    assert study == json.loads(json.dumps(export()))
    assert pd.Series([p[0] for p in study["patients"]]).value_counts().to_dict() == {"lung1": 406, "radiogenomics": 202, "acrin": 172}


def test_every_patient_has_a_scan():
    ids = {p[1] for p in json.loads((ROOT / "web/data/study.json").read_text())["patients"]}
    assert set(json.loads((ROOT / "web/ct/index.json").read_text())) == ids
    for end in ("webp", "png"):
        assert {f.stem for f in (ROOT / "web/ct").glob(f"*.{end}")} == ids


def test_the_colors_match_the_measurements():
    """Muscle and fat counted on the small pictures are close to the study's values, for every patient."""
    image = pytest.importorskip("PIL.Image")
    width = json.loads((ROOT / "web/ct/index.json").read_text())
    for p in json.loads((ROOT / "web/data/study.json").read_text())["patients"]:
        found = np.asarray(image.open(ROOT / f"web/ct/{p[1]}.png").convert("L")) // 16
        cm2 = (width[p[1]] / found.shape[1]) ** 2 / 100
        for bit, real in ((1, p[3]), (2, p[5])):
            assert abs(((found & bit) > 0).sum() * cm2 - real) < 1 + .03 * real, p[1]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_same_scores_as_the_package(tmp_path):
    study = json.loads((ROOT / "web/data/study.json").read_text())
    names = [m["name"] for m in study["model"]]
    rng = np.random.default_rng(1)
    rows = [p[2:7] for p in study["patients"]] + rng.uniform([0, 50, 5, 0, 60], [50, 280, 65, 650, 380], (500, 5)).tolist()
    (tmp_path / "model.mjs").write_text((ROOT / "web/model.js").read_text())
    (tmp_path / "in.json").write_text(json.dumps([study["model"], [dict(zip(names, r)) for r in rows]]))
    (tmp_path / "run.mjs").write_text(
        'import fs from "fs"; import { score } from "./model.mjs";'
        'const [m, rows] = JSON.parse(fs.readFileSync(new URL("in.json", import.meta.url)));'
        'console.log(JSON.stringify(rows.map(r => score(m, r).score)));')
    web = json.loads(subprocess.run(["node", str(tmp_path / "run.mjs")], capture_output=True, text=True, check=True, timeout=60).stdout)
    python = score(pd.DataFrame(rows, columns=FIELDS)).score
    assert np.abs(np.array(web) - python.values).max() < 1e-9
    full = pd.read_csv(ROOT / "data/ct_measurements_all.csv").set_index("patient_id").loc[[p[1] for p in study["patients"]]]
    assert np.abs(np.array(web[:780]) - score(full).score.values).max() < 1e-4     # rounding of the published values
