"""The packaged model reproduces the score distributions reported by the study's external-test script."""
from pathlib import Path

import pandas as pd
import pytest

from ctbodycomp import load_model, score

DATA = Path(__file__).resolve().parents[1] / "data"


def _cohort(name):
    m = pd.read_csv(DATA / "ct_measurements_all.csv")
    a = pd.read_csv(DATA / "arm_position.csv")[["dataset", "patient_id", "arms_down_t4"]]
    return m.merge(a, on=["dataset", "patient_id"], how="left").query("dataset == @name")


def test_model_checksum():
    assert load_model()["development_cohort"]["n"] == 406


@pytest.mark.parametrize("cohort, n, mean, sd", [
    # results/validation_radiogenomics.md and validation_acrin.md, line 5 (before the outcome filter in ACRIN)
    ("radiogenomics", 202, -0.34, 0.30),
    ("acrin", 185, -0.22, 0.33),
])
def test_score_matches_study(cohort, n, mean, sd):
    s = score(_cohort(cohort))
    u = s[s.score_usable]
    assert len(u) == n
    assert round(u.score.mean(), 2) == mean
    assert round(u.score.std(), 2) == sd
