"""Score the published CT measurements with the fixed Lung1 model and compare cohorts.

Run from the repository root:  python examples/quickstart.py
"""
import pandas as pd

pd.set_option("display.width", 160)

from ctbodycomp import MARKERS, load_model, score

m = pd.read_csv("data/ct_measurements_all.csv")
arms = pd.read_csv("data/arm_position.csv")[["dataset", "patient_id", "arms_down_t4"]]
sets = pd.read_csv("data/primary_analysis_sets.csv")
df = m.merge(arms, on=["dataset", "patient_id"]).merge(sets, on=["dataset", "patient_id"], how="left")

model = load_model()
print("Fixed model:", model["name"], "| fixed on", model["frozen_on"])
for k, v in model["host_markers"].items():
    print(f"  {v['label']:<45} weight {v['weight_log_hr_per_sd']:+.3f} per Lung1 SD")

s = score(df)
prim = s[s.primary_analysis_set.astype("boolean").fillna(False).astype(bool)]
print("\nScore in the primary analysis sets (0 = Lung1 average risk; higher = higher Lung1 hazard):")
print(prim.groupby("dataset").score.describe()[["count", "mean", "std", "min", "50%", "max"]].round(2))

print("\nMedian of each measurement by cohort (values differ between cohorts and scan protocols):")
print(prim.groupby("dataset")[["laa950_pct"] + list(MARKERS)[1:]].median().round(1))
