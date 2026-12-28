#!/usr/bin/env python3
"""Draw the README figures as plain SVG, each in a light and a dark version.

Every result is read from the files in data/, results/ and model/. Nothing is simulated: in scan-shift each dot
is one patient of the primary analysis sets. The per-patient reconstruction kernel is not in this repository, so
scan-shift shows muscle attenuation by contrast, not emphysema by kernel. The two patients of two-patients are
chosen by a rule, not by hand: see typical().

Run:  python docs/images/draw_figures.py     (needs pandas)
"""
import math
import re
import sys
from datetime import date
from html import escape
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"

# Cohort colours: scripts/4_figures/figstyle.py; the dark versions are those of .github/banner.png.
# Tissue colours are the CT overlay colours of figstyle.py.
THEMES = {
    "light": dict(bg="#ffffff", card="#f6f8fa", line="#d0d7de", ink="#1f2328", soft="#57606a", bad="#b3261e",
                  lung1="#009090", radiogenomics="#C4661A", acrin="#5B5FC7", on="#ffffff"),
    "dark": dict(bg="#0d1117", card="#161b22", line="#3d444d", ink="#e6edf3", soft="#a5adb7", bad="#ff8a80",
                 lung1="#00B0B0", radiogenomics="#E28C46", acrin="#8C90F0", on="#0d1117"),
}
MUSCLE, FAT, BONE, LUNG = "#E04848", "#F2C230", "#7FD35B", "#56C8F0"
NAMES = {"lung1": "Lung1", "radiogenomics": "Radiogenomics", "acrin": "ACRIN 6668"}


# ------------------------------------------------------------------ values
def rows(path, after=""):
    """First markdown table after the text `after`, as a list of dicts."""
    text = (ROOT / path).read_text(encoding="utf-8")
    table = []
    for ln in text[text.index(after):].splitlines():
        if ln.startswith("|"):
            table.append([c.strip() for c in ln.strip("| ").split("|")])
        elif table:
            break
    return [dict(zip(table[0], r)) for r in table[2:]]


def external(cohort):
    path = f"results/validation_{cohort}.md"
    r = next(r for r in rows(path, "## Primary") if r["Analysis"].startswith("PRIMARY"))
    hr, lo, hi = re.fullmatch(r"([\d.]+) \(([\d.]+)-([\d.]+)\)", r["HR per unit (95% CI)"]).groups()
    verdict = re.search(r"Pre-specified success.*\*\*(.+?)\*\*", (ROOT / path).read_text(encoding="utf-8")).group(1)
    return dict(n=int(r["n"]), deaths=int(r["deaths"]), c0=r["C clinical"], c1=r["C + score"], hr=hr, lo=lo, hi=hi,
                p=float(r["LR p"]), verdict=verdict)


def development():
    text = (ROOT / "results/results.md").read_text(encoding="utf-8")
    n, deaths = re.search(r"# Lung1 development\s+n=(\d+)\s+events=(\d+)", text).groups()
    c = {r["Model"][:2]: r["Optimism-corrected C"] for r in rows("results/results.md")}
    return dict(n=int(n), deaths=int(deaths), c0=c["M1"], c1=c["M2"],
                p=re.search(r"LR test M2 vs M1.*p=([\d.]+)", text).group(1))


def muscle():
    """Muscle attenuation per patient, primary analysis sets; checked against the published medians."""
    key = ["dataset", "patient_id"]
    sets = pd.read_csv(ROOT / "data/primary_analysis_sets.csv")
    d = pd.read_csv(ROOT / "data/ct_measurements_all.csv").merge(sets[sets.primary_analysis_set], on=key,
                                                                 validate="one_to_one")
    published = {(r["Cohort"].lower(), r["Group"]): r for r in rows("results/posthoc_round1.md", "### R2.1")}
    out = {}
    for cohort in NAMES:
        for contrast in (False, True):
            v = d[(d.dataset == cohort) & (d.contrast == contrast)].t4_smm_hu
            ref = published[cohort, "contrast " + ("yes" if contrast else "no")]
            assert len(v) == int(ref["n"]) and abs(v.median() - float(ref["T4 muscle HU"])) < .051, (cohort, contrast)
            out[cohort, contrast] = sorted(v)
    return out


def typical():
    """For Lung1 without and with contrast: the patient closest to the group medians of the five standardized
    measurements and the score."""
    sys.path.insert(0, str(ROOT / "src"))
    from ctbodycomp import MARKERS, load_model, score
    sets = pd.read_csv(ROOT / "data/primary_analysis_sets.csv")
    d = pd.read_csv(ROOT / "data/ct_measurements_all.csv").merge(sets[sets.primary_analysis_set], on=["dataset", "patient_id"])
    d = score(d[d.dataset == "lung1"], load_model()).reset_index(drop=True)
    cols = list(MARKERS)
    z = (d[cols] - d[cols].mean()) / d[cols].std()
    z["score"] = d.score
    out = []
    for contrast in (False, True):
        g = z[d.contrast == contrast]
        out.append(d.loc[((g - g.median()) ** 2).sum(axis=1).idxmin()])
    return out


# ------------------------------------------------------------------ drawing
class Art:
    def __init__(self, theme, w, h, title, desc):
        self.t, self.w, self.h, self.title, self.desc, self.parts = THEMES[theme], w, h, title, desc, []
        self.box(1, 1, w - 2, h - 2, self.t["bg"], self.t["line"], 14)

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=20, fill=None, weight=400, anchor="start"):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
                 f'fill="{fill or self.t["ink"]}">{escape(s)}</text>')

    def box(self, x, y, w, h, fill, stroke="none", r=10):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')

    def line(self, x1, y1, x2, y2, stroke=None, width=2.0, dash=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke or self.t["ink"]}" '
                 f'stroke-width="{width}" stroke-linecap="round"{d}/>')

    def dot(self, x, y, r, fill, stroke="none", width=0.0):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def path(self, d, fill="none", stroke="none", width=0.0):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
                 'stroke-linecap="round" stroke-linejoin="round"/>')

    def cross(self, x, y, r=6):
        self.line(x - r, y - r, x + r, y + r, self.t["bad"], 3.5)
        self.line(x - r, y + r, x + r, y - r, self.t["bad"], 3.5)

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'font-family="{FONT}" role="img" aria-labelledby="t d">\n<title id="t">{escape(self.title)}</title>\n'
                f'<desc id="d">{escape(self.desc)}</desc>\n' + "\n".join(self.parts) + "\n</svg>\n")


def swarm(ys, gap):
    """Sideways offsets so that dots do not cover each other; the heights stay exact."""
    placed = []
    for y in ys:
        near = [(px, py) for px, py in placed if abs(py - y) < gap]
        tries = [0.0] + [s for px, py in near for e in [math.sqrt(gap ** 2 - (py - y) ** 2)] for s in (px - e, px + e)]
        x = min((c for c in tries if all((c - px) ** 2 + (y - py) ** 2 >= gap ** 2 - 1e-6 for px, py in near)), key=abs)
        placed.append((x, y))
    return [p[0] for p in placed]


def scan_shift(theme):
    data = muscle()
    med = {k: pd.Series(v).median() for k, v in data.items()}
    title = "Muscle looked brighter on scans made with contrast"
    a = Art(theme, 880, 690, title, "Muscle attenuation at the T4 level, one dot per patient; the two groups in each cohort are "
            "different patients. " + " ".join(
                f"{NAMES[c]}: median {med[c, False]:.0f} HU without contrast (n = {len(data[c, False])}), "
                f"{med[c, True]:.0f} HU with contrast (n = {len(data[c, True])})." for c in NAMES))
    t = a.t
    a.text(30, 50, title, 31, weight=700)
    a.text(30, 84, "Contrast is a dye given for some CT scans.", 20, t["soft"])
    a.text(30, 111, "One dot is one patient. The two groups are different patients.", 20, t["ink"], 600)
    top, bottom, lo, hi = 206, 516, 9, 64

    def at(v):
        return bottom - (v - lo) / (hi - lo) * (bottom - top)
    for i, c in enumerate(NAMES):
        x0 = 74 + i * 264
        a.box(x0, 132, 254, 488, t["card"], t["line"])
        a.text(x0 + 127, 163, NAMES[c], 23, t[c], 700, "middle")
        a.text(x0 + 127, 188, ["model built here", "external test 1", "external test 2"][i], 18, t["soft"], anchor="middle")
        for v in (20, 40, 60):
            a.line(x0 + 6, at(v), x0 + 248, at(v), t["line"], 1)
            if i == 0:
                a.text(x0 - 10, at(v) + 6, str(v), 18, t["soft"], anchor="end")
        for contrast in (False, True):
            values, x = data[c, contrast], x0 + (190 if contrast else 66)
            ys = [at(v) for v in values]
            for dx, y in zip(swarm(ys, 4.3), ys):
                if contrast:
                    a.dot(x + dx, y, 2.2, t[c])
                else:
                    a.dot(x + dx, y, 1.7, t["card"], t[c], 1.0)
            y = at(med[c, contrast])
            a.line(x - 54, y, x + 54, y, t["ink"], 4)
            a.text(x, 543, "contrast" if contrast else "no contrast", 18, t["ink"], 600, "middle")
            a.text(x, 575, f"{med[c, contrast]:.0f} HU", 27, weight=700, anchor="middle")
            a.text(x, 604, f"n = {len(values)}", 18, t["soft"], anchor="middle")
    a.text(26, 208, "HU", 18, t["soft"])
    a.text(30, 648, "Bar and large number: median muscle brightness (attenuation, in Hounsfield units).", 18, t["soft"])
    a.text(30, 673, "The groups may also differ in other ways, so this is not proof of cause.", 18, t["soft"])
    return a.svg()


def transfer_test(theme):
    dev, ext = development(), {c: external(c) for c in ("radiogenomics", "acrin")}
    title = "The fixed score did not pass in either new cohort"
    a = Art(theme, 880, 786, title,
            f"Lung1, development cohort: optimism-corrected C-index {dev['c0']} for the clinical model and {dev['c1']} with the five "
            "measurements. " + " ".join(f"{NAMES[c]}, external: C-index {e['c0']} and {e['c1']} with the score, not corrected; hazard ratio "
                                         f"{e['hr']}, 95% CI {e['lo']} to {e['hi']}, p = {e['p']:.2f}, {e['verdict'].lower()}."
                                         for c, e in ext.items()))
    t = a.t
    a.text(30, 50, title, 31, weight=700)
    a.text(30, 84, "Built in one cohort, then applied unchanged to two others.", 20, t["soft"])
    cx0, cx1, hx0, hx1 = 312, 552, 612, 836
    a.text(cx0 - 6, 126, "How well patients are ranked", 19, weight=700)
    a.text(cx0 - 6, 150, "C-index: 0.5 = chance, 1 = perfect", 16, t["soft"])
    a.text(hx0 - 6, 126, "Hazard ratio of the score", 19, weight=700)
    a.text(hx0 - 6, 150, "line = 95% interval", 16, t["soft"])

    def cat(v):
        return cx0 + (float(v) - .5) / .25 * (cx1 - cx0)

    def hat(v):
        return hx0 + math.log(float(v) / .25) / math.log(32) * (hx1 - hx0)
    for i, (c, r) in enumerate([("lung1", dev), *ext.items()]):
        y = 166 + i * 156
        a.box(20, y, 840, 144, t["card"], t["line"])
        a.box(20, y, 9, 144, t[c], r=4)
        a.text(44, y + 38, NAMES[c], 25, t[c], 700)
        a.text(44, y + 67, "Development cohort" if c == "lung1" else ["", "Test 1, not blind", "Test 2, blind"][i], 19, weight=700)
        a.text(44, y + 94, f"{r['n']} patients", 18, t["soft"])
        a.text(44, y + 118, f"{r['deaths']} deaths", 18, t["soft"])
        a.text(cx0 - 6, y + 38, f"{r['c0']} → {r['c1']}", 25, weight=700)
        a.text(cx0 - 6, y + 64, "optimism-corrected" if c == "lung1" else "not corrected", 17, t["soft"], 600 if c == "lung1" else 400)
        a.line(cx0, y + 100, cx1, y + 100, t["line"], 3)
        a.line(cx0, y + 90, cx0, y + 110, t["soft"], 2)
        a.dot(cat(r["c0"]), y + 100, 10, t["card"], t["ink"], 2.5)
        a.dot(cat(r["c1"]), y + 100, 5.5, t[c])
        if c == "lung1":
            a.text(hx0 - 6, y + 38, "Not a test", 22, weight=700)
            for k, s in enumerate(["The score was built on", "these patients. Adding the", f"measurements: p = {r['p']}"]):
                a.text(hx0 - 6, y + 66 + 25 * k, s, 18, t["soft"])
            continue
        a.text(hx0 - 6, y + 38, r["hr"], 25, weight=700)
        a.text(hx0 + 54, y + 38, f"({r['lo']} to {r['hi']})", 20)
        a.cross(hx0 + 2, y + 62)
        a.text(hx0 + 18, y + 69, r["verdict"].capitalize(), 20, t["bad"], 700)
        a.text(hx1 + 12, y + 69, f"p = {r['p']:.2f}", 18, t["soft"], anchor="end")
        a.line(hat(1), y + 84, hat(1), y + 134, t["ink"], 2, "2 5")
        a.line(hat(r["lo"]), y + 108, hat(r["hi"]), y + 108, t[c], 5)
        a.add(f'<rect x="{hat(r["hr"]) - 7:.1f}" y="{y + 101}" width="14" height="14" fill="{t[c]}" stroke="{t["card"]}" stroke-width="2"/>')
    for v in (.5, .6, .7):
        a.text(cat(v), 650, f"{v}", 17, t["soft"], anchor="middle")
    for v in (.5, 1, 2, 4):
        a.text(hat(v), 650, f"{v:g}", 17, t["ink"] if v == 1 else t["soft"], 700 if v == 1 else 400, "middle")
    a.dot(40, 681, 9, t["bg"], t["ink"], 2.5)
    a.text(57, 687, "clinical model alone", 18)
    a.dot(252, 681, 6, t["ink"])
    a.text(266, 687, "with the CT score added", 18)
    for k, line in enumerate(["Blind: no outcome was looked at before the model was fixed. Radiogenomics had been looked at.",
                              "To pass: p below 0.05 and a hazard ratio above 1. Each cohort has its own clinical model",
                              "(Lung1 includes tumor volume), so compare within a row, not between rows."]):
        a.text(30, 718 + 24 * k, line, 17, t["soft"])
    return a.svg()


def body(a, cx, cy, outlined):
    """A schematic chest cross-section: plain grey, or with the outlined tissues in the overlay colours."""
    fat, mus, lung, bone = (FAT, MUSCLE, LUNG, BONE) if outlined else ("#8b949e", "#a9b1ba", "#22272e", "#e8ebee")
    a.box(cx - 88, cy - 58, 176, 116, "#10151c", a.t["line"], 8)
    for rx, ry, col in ((78, 48, fat), (68, 39, mus), (56, 31, "#5c656f")):
        a.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{col}"/>')
    for s in (-1, 1):
        a.path(f"M{cx + s * 12} {cy - 20} C{cx + s * 30} {cy - 34} {cx + s * 52} {cy - 16} {cx + s * 50} {cy + 6} "
               f"C{cx + s * 48} {cy + 25} {cx + s * 24} {cy + 27} {cx + s * 14} {cy + 12} Z",
               "#22272e", lung, 3 if outlined else 0)
    a.dot(cx, cy + 22, 9, bone, "#10151c", 1.5)
    a.path(f"M{cx} {cy + 31} V{cy + 40} M{cx - 12} {cy + 34} H{cx + 12}", stroke=bone, width=4)


def pipeline(theme):
    dev, ext = development(), {c: external(c) for c in ("radiogenomics", "acrin")}
    fixed = date.fromisoformat(re.search(r"\d{4}-\d\d-\d\d", next((ROOT / "model").glob("lung1_frozen_*.json")).name).group())
    not_met = all(e["verdict"] == "NOT MET" for e in ext.values())
    assert not_met
    title = "From one chest CT to a test in two new cohorts"
    steps = [("One chest CT", "for each patient,", "before treatment"),
             ("Software outlines it", "muscle, fat, bone, lungs;", "no editing by hand"),
             ("Five measurements", "the same way", "for every patient"),
             ("One score", "learned from Lung1 only", f"({dev['n']} patients)"),
             ("Model fixed", f"on {fixed.day} {fixed:%B %Y};", "no changes after that"),
             ("Two new cohorts", "same score, unchanged:", "success rule not met")]
    a = Art(theme, 880, 696, title, " ".join(f"{i}. {h}: {b} {c}." for i, (h, b, c) in enumerate(steps, 1)))
    t = a.t
    a.text(30, 50, title, 31, weight=700)
    W, H = 256, 276
    for i, (head, l1, l2) in enumerate(steps):
        x, y = 20 + (i % 3) * 292, 76 + (i // 3) * 300
        cx, cy = x + W / 2, y + 90
        a.box(x, y, W, H, t["card"], t["line"], 12)
        a.dot(x + 25, y + 26, 16, t["ink"])
        a.text(x + 25, y + 33, str(i + 1), 20, t["bg"], 700, "middle")
        a.text(cx, y + 194, head, 23, weight=700, anchor="middle")
        a.text(cx, y + 224, l1, 19, t["soft"], anchor="middle")
        a.text(cx, y + 249, l2, 19, t["bad"] if i == 5 else t["soft"], 700 if i == 5 else 400, "middle")
        if i % 3 < 2:
            ax, ay = x + W + 7, y + H / 2
            a.line(ax, ay, ax + 18, ay, t["soft"], 3.5)
            a.path(f"M{ax + 11} {ay - 8} L{ax + 20} {ay} L{ax + 11} {ay + 8}", stroke=t["soft"], width=3.5)
        if i < 2:
            body(a, cx, cy + 6, i == 1)
        elif i == 2:
            for k, (col, name) in enumerate([(MUSCLE, "muscle area"), (MUSCLE, "muscle density"), (FAT, "fat area"),
                                             (BONE, "bone density"), (LUNG, "emphysema")]):
                yy = y + 36 + k * 28
                if k == 1:  # same tissue, second property: striped
                    a.box(x + 63, yy - 9, 18, 18, "none", col, 4)
                    a.path(f"M{x + 66} {yy + 5} L{x + 77} {yy - 6} M{x + 71} {yy + 7} L{x + 79} {yy - 1}", stroke=col, width=2)
                else:
                    a.box(x + 62, yy - 10, 20, 20, col, t["soft"], 4)
                a.text(x + 92, yy + 6, name, 19)
        elif i == 3:
            for k, col in enumerate([MUSCLE, MUSCLE, FAT, BONE, LUNG]):
                yy = cy - 48 + k * 26
                a.path(f"M{cx - 72} {yy} C{cx - 20} {yy} {cx - 20} {cy + 4} {cx + 20} {cy + 4}", stroke=t["soft"], width=2.5)
                a.dot(cx - 74, yy, 9, col, t["soft"], 1)
            a.dot(cx + 48, cy + 4, 32, t["lung1"])
            a.text(cx + 48, cy + 10, "score", 19, t["on"], 700, "middle")
        elif i == 4:
            a.path(f"M{cx - 24} {cy - 4} V{cy - 26} a24 24 0 0 1 48 0 V{cy - 4}", stroke=t["ink"], width=9)
            a.box(cx - 42, cy - 6, 84, 64, t["lung1"], r=9)
            a.dot(cx, cy + 20, 8, t["on"])
            a.line(cx, cy + 22, cx, cy + 40, t["on"], 6)
        else:
            for k, (c, e) in enumerate(ext.items()):
                yy = y + 52 + k * 56
                a.box(x + 24, yy, W - 48, 48, t["bg"], t[c], 8)
                a.text(x + 36, yy + 21, NAMES[c], 19, t[c], 700)
                a.text(x + 36, yy + 41, f"n = {e['n']}, {'blind' if c == 'acrin' else 'not blind'}", 17)
                a.cross(x + W - 46, yy + 24, 8)
    a.text(30, 678, "Drawings, not patient scans. Not blind: outcomes had been looked at before the model was fixed.", 17, t["soft"])
    return a.svg()


def two_patients(theme):
    a = Art(theme, 880, 372, "Same amount of muscle, different brightness", "")
    t, said = a.t, []
    a.text(30, 46, "Same amount of muscle, different brightness", 30, weight=700)
    a.text(30, 78, "Two typical patients from the same cohort", 20, t["soft"])
    a.add('<defs><linearGradient id="g"><stop offset="0" stop-color="#2b2b2b"/><stop offset="1" stop-color="#f2f2f2"/></linearGradient></defs>')
    for i, (p, how) in enumerate(zip(typical(), ("scan without contrast dye", "scan with contrast dye"))):
        x, w = 20 + i * 425, 415
        a.box(x, 98, w, 214, t["card"], t["line"])
        a.text(x + 20, 130, p.patient_id, 22, t["lung1"], 700)
        a.text(x + w - 20, 130, how, 19, t["ink"], 700, "end")
        a.text(x + 20, 170, "Muscle area", 19, t["soft"])
        a.text(x + w - 20, 171, f"{p.t4_smm_cm2:.0f} cm\u00b2", 24, weight=700, anchor="end")
        a.box(x + 20, 182, w - 40, 14, t["line"], r=7)
        a.box(x + 20, 182, (w - 40) * p.t4_smm_cm2 / 250, 14, MUSCLE, r=7)
        a.text(x + 20, 236, "Muscle brightness on CT", 19, t["soft"])
        a.text(x + w - 20, 237, f"{p.t4_smm_hu:.0f} HU", 24, weight=700, anchor="end")
        a.box(x + 20, 250, w - 40, 18, "url(#g)", t["soft"], 9)
        at = x + 20 + (w - 40) * p.t4_smm_hu / 60
        a.path(f"M{at} 272 l-10 18 h20 z", t["ink"])
        a.text(x + 20, 292, "0", 16, t["soft"])
        a.text(x + w - 20, 292, "60", 16, t["soft"], anchor="end")
        said.append(f"{p.patient_id}, {how}: {p.t4_smm_cm2:.0f} square cm, {p.t4_smm_hu:.0f} HU.")
    a.text(30, 346, "Is the difference in the patient or in the scan? Two different people cannot tell us.", 20)
    a.desc = " ".join(said)
    return a.svg()


if __name__ == "__main__":
    for name, draw in (("two-patients", two_patients), ("scan-shift", scan_shift), ("transfer-test", transfer_test), ("pipeline", pipeline)):
        for theme in THEMES:
            (OUT / f"{name}-{theme}.svg").write_text(draw(theme), encoding="utf-8")
            print(OUT / f"{name}-{theme}.svg")
