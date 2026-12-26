"""Apply the fixed Lung1 model to new patients.

The score is the weighted sum of the five CT measurements, each standardized with the Lung1 mean and SD:

    score = sum_k  w_k * (x_k - lung1_mean_k) / lung1_sd_k

Higher scores mean higher predicted hazard *in the Lung1 development cohort*. In the study, adding this score
to each external cohort's clinical model did NOT meet the prespecified success criterion in either external
cohort (see README). Use the score for research and for local validation, not for patient care.
"""
from __future__ import annotations

import hashlib
import json
import warnings
from importlib import resources

import numpy as np
import pandas as pd

MODEL_FILE = "lung1_frozen_2026-12-23.json"
MODEL_SHA256 = "c2c03b41ec3b16b8"  # first 16 hex digits, as reported in the paper

#: The five model inputs, in model order, with the column the study's extraction code produces.
MARKERS = {
    "emphysema_laa950_log": "log(1 + laa950_pct): % lung voxels below -950 HU, log-transformed",
    "t4_smm_cm2": "skeletal muscle area on the T4 mid-vertebral slice (cm2)",
    "t4_smm_hu": "mean attenuation of that muscle (HU)",
    "t4_sat_cm2": "subcutaneous and chest-wall fat area on the T4 slice (cm2)",
    "bone_hu_thoracic_mean": "thoracic vertebral bone attenuation, mean over T1-T12 (HU)",
}


def load_model(path: str | None = None, verify: bool = True) -> dict:
    """Load the fixed model file shipped with the package (or a file at ``path``)."""
    if path is None:
        raw = resources.files("ctbodycomp").joinpath("data", MODEL_FILE).read_bytes()
    else:
        with open(path, "rb") as fh:
            raw = fh.read()
    if verify and not hashlib.sha256(raw).hexdigest().startswith(MODEL_SHA256):
        raise ValueError("model file checksum does not match the fixed study model")
    return json.loads(raw)


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Add the model inputs that are derived from raw measurements (log emphysema)."""
    out = df.copy()
    if "emphysema_laa950_log" not in out and "laa950_pct" in out:
        out["emphysema_laa950_log"] = np.log1p(out["laa950_pct"])
    return out


def score(df: pd.DataFrame, model: dict | None = None, drop_arms_down: bool = True) -> pd.DataFrame:
    """Return ``df`` with z-scores per marker, the fixed score and a ``score_usable`` flag.

    Rows are flagged unusable (score left as NaN) when any marker is missing or, if ``drop_arms_down`` and an
    ``arms_down_t4`` column is present, when the arms were down at T4: the study excluded those scans because
    arm tissue inflates T4 muscle and fat.
    """
    model = model or load_model()
    hm = model["host_markers"]
    out = prepare(df)
    missing = [k for k in hm if k not in out]
    if missing:
        raise KeyError(f"missing measurement columns: {missing}")
    for k, v in hm.items():
        out[f"z_{k}"] = (out[k] - v["lung1_mean"]) / v["lung1_sd"]
    s = sum(out[f"z_{k}"] * v["weight_log_hr_per_sd"] for k, v in hm.items())
    usable = out[list(hm)].notna().all(axis=1)
    if drop_arms_down and "arms_down_t4" in out:
        usable &= ~out["arms_down_t4"].astype("boolean").fillna(False).astype(bool)
    elif not drop_arms_down:
        warnings.warn("arms-down scans were excluded in the study; T4 muscle and fat are inflated on them")
    out["score"] = s.where(usable)
    out["score_usable"] = usable
    return out
