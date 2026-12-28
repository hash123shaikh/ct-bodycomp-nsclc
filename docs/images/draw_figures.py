#!/usr/bin/env python3
"""Draw the figures of the front page as SVG, each in a light and a dark version: the opening picture, the study workflow,
and the two patients of the opening. The medical drawings are free ones, credited in drawings/README.md. The CT pictures are real scans prepared by scan_slice.py. Every number is read from data/,
results/ and model/, and the two patients are chosen by a rule, not by hand: see typical().

Run:  python docs/images/draw_figures.py     (needs pandas)
"""
import base64
import json
import math
import re
import sys
from datetime import date
from html import escape
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
FONT = "Helvetica,Arial,sans-serif"

# Cohort colors: scripts/4_figures/figstyle.py; the dark versions are those of .github/banner.png.
THEMES = {
    "light": dict(bg="#ffffff", line="#c9ced4", ink="#1f2328", soft="#57606a", bad="#b3261e", zone="#e6f3ec",
                  lung1="#009090", radiogenomics="#C4661A", acrin="#5B5FC7", on="#ffffff"),
    "dark": dict(bg="#0d1117", line="#3d444d", ink="#e6edf3", soft="#a5adb7", bad="#ff8a80", zone="#14291f",
                 lung1="#00B0B0", radiogenomics="#E28C46", acrin="#8C90F0", on="#0d1117"),
}
MUSCLE, FAT, BONE, LUNG = "#E04848", "#D9A514", "#5FB53C", "#2FA9D6"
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
        self.box(0, 0, w, h, self.t["bg"])

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=18, fill=None, weight=400, anchor="start"):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
                 f'fill="{fill or self.t["ink"]}">{escape(s)}</text>')

    def box(self, x, y, w, h, fill, opacity=1.0):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" fill-opacity="{opacity}"/>')

    def line(self, x1, y1, x2, y2, stroke=None, width=1.5, dash=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke or self.t["ink"]}" '
                 f'stroke-width="{width}"{d}/>')

    def dot(self, x, y, r, fill):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{self.t["bg"]}" stroke-width="1.5"/>')

    def photo(self, x, y, w, h, name):
        jpg = base64.b64encode((OUT / name).read_bytes()).decode()
        self.add(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/jpeg;base64,{jpg}"/>')

    def drawing(self, x, y, w, h, name, color=None):
        """A drawing from drawings/, fitted into the box; `color` repaints the patient silhouette."""
        png = OUT / "drawings" / f"{name}.png"
        s = "" if png.exists() else (OUT / "drawings" / f"{name}.svg").read_text(encoding="utf-8")
        if color:
            s = re.sub(r"stop-color(=\"|:)#?[0-9a-fA-F]+", lambda m: f"stop-color{m[1]}{color}", s)
        data = base64.b64encode(png.read_bytes() if png.exists() else s.encode()).decode()
        kind = "png" if png.exists() else "svg+xml"
        self.add(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/{kind};base64,{data}"/>')

    def arrow(self, x1, y1, x2, y2):
        self.line(x1, y1, x2, y2, self.t["soft"])
        a = math.atan2(y2 - y1, x2 - x1)
        pts = " ".join(f"{x2 + 9 * math.cos(a + d):.1f},{y2 + 9 * math.sin(a + d):.1f}" for d in (0, 2.2, -2.2))
        self.add(f'<polygon points="{pts}" fill="{self.t["soft"]}"/>')

    def panel(self, y, letter, title):
        self.text(12, y, letter, 25, weight=700)
        self.text(44, y, title, 21, weight=700)

    def axis(self, y, x, ticks, label):
        self.line(x(ticks[0]), y, x(ticks[-1]), y, self.t["soft"])
        for v in ticks:
            self.line(x(v), y, x(v), y + 6, self.t["soft"])
            self.text(x(v), y + 24, f"{v:g}", 16, self.t["soft"], anchor="middle")
        self.text((x(ticks[0]) + x(ticks[-1])) / 2, y + 47, label, 16, self.t["soft"], anchor="middle")

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'font-family="{FONT}" role="img" aria-labelledby="t d">\n<title id="t">{escape(self.title)}</title>\n'
                f'<desc id="d">{escape(self.desc)}</desc>\n' + "\n".join(self.parts) + "\n</svg>\n")


def log_scale(low, high, x0, x1):
    return lambda v: x0 + (x1 - x0) * math.log(v / low) / math.log(high / low)


def workflow(theme):
    flow = json.loads((ROOT / "data/flow_counts.json").read_text())
    path = next((ROOT / "model").glob("lung1_frozen_*.json"))
    model, dev = json.loads(path.read_text(encoding="utf-8")), development()
    fixed = date.fromisoformat(model["frozen_on"])
    a = Art(theme, 880, 1150, "The study in four steps",
            "a, three public cohorts. b, five measurements from one CT. c, one score learned in Lung1. Then the model is fixed. "
            "d, the same score tested in two new cohorts; the success rule was not met in either.")
    t = a.t

    a.panel(30, "a", "Collect one pretreatment chest CT per patient")
    for i, (c, role) in enumerate((("lung1", "to build the score"), ("radiogenomics", "to test it"), ("acrin", "to test it blind"))):
        y, total, n = 54 + i * 38, flow[c]["clinical"], flow[c].get("analysis_development", flow[c]["analysis"])
        a.text(44, y + 21, NAMES[c], 19, t[c], 700)
        a.box(210, y, total, 28, t[c], .25)
        a.box(210, y, n, 28, t[c])
        a.text(220, y + 20, f"{n} analyzed", 17, t["on"], 700)
        a.text(210 + total + 10, y + 20, f"of {total}", 17, t["soft"])
        a.text(868, y + 20, role, 18, anchor="end")

    a.panel(214, "b", "Let software outline the tissues and take five measurements")
    top, high = 234, 250
    a.photo(44, top, 226, high, "workflow-coronal.jpg")
    ax, wide = 312, 403
    level = top + .287 * high                                   # printed by scan_slice.py
    for y in (top, top + high):
        a.line(270, level, ax, y, t["soft"], 1.2, "4 4")
    a.photo(ax, top, wide, high, "workflow-axial.jpg")
    for fx, fy, ly, color, name, what in ((.833, .29, 256, FAT, "Fat", "area"), (.917, .40, 318, MUSCLE, "Muscle", "area, brightness"),
                                          (.77, .47, 380, LUNG, "Lungs", "emphysema"), (.50, .615, 442, BONE, "Spine", "brightness")):
        x, y, edge, lx = ax + fx * wide, top + fy * high, ax + wide, 738
        ey = y + (ly - 6 - y) * (edge - x) / (lx - 6 - x)
        a.line(x, y, edge, ey, "#000000", 4)
        a.line(x, y, edge, ey, "#ffffff", 1.8)
        a.line(edge, ey, lx - 6, ly - 6, t["ink"], 1.8)
        a.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#ffffff" stroke="#000000" stroke-width="1.5"/>')
        a.box(lx, ly - 13, 13, 13, color)
        a.text(lx + 20, ly, name, 18, weight=700)
        a.text(lx + 20, ly + 21, what, 16, t["soft"])
    a.text(44, top + high + 23, "Patient LUNG1-001", 16, t["soft"])
    a.text(ax, top + high + 23, "The same patient at the dashed line, seen from below", 16, t["soft"])

    a.panel(560, "c", "Learn how the five relate to survival, in Lung1 only")
    x = log_scale(.7, 1.15, 230, 560)
    a.line(x(1), 584, x(1), 748, t["soft"], 1.5, "5 4")
    names = {"t4_smm_cm2": ("Muscle area", MUSCLE), "t4_smm_hu": ("Muscle brightness", MUSCLE), "t4_sat_cm2": ("Fat area", FAT),
             "bone_hu_thoracic_mean": ("Bone brightness", BONE), "emphysema_laa950_log": ("Emphysema", LUNG)}
    for i, (k, (name, color)) in enumerate(names.items()):
        m, y = model["host_markers"][k], 602 + i * 32
        a.text(44, y + 6, name, 18)
        a.line(x(m["hr_95ci"][0]), y, x(m["hr_95ci"][1]), y, color, 4)
        a.dot(x(m["hr_per_sd"]), y, 7.5, color)
    a.axis(752, x, [.7, .8, .9, 1, 1.1], "hazard ratio per standard deviation, 95% interval")
    a.add(f'<path d="M584 594 h12 v144 h-12 M596 666 h14" fill="none" stroke="{t["ink"]}" stroke-width="1.8"/>')
    a.text(622, 636, "One score", 20, t["lung1"], 700)
    a.text(622, 662, f"Together: p = {dev['p']}", 18)
    a.text(622, 687, f"C-index {dev['c0']} to {dev['c1']}", 18)
    a.text(622, 712, "One by one: none is clear", 18)

    y = 846
    a.line(12, y, 868, y, t["ink"], 3)
    label = f"Model fixed on {fixed.day} {fixed:%B %Y}"
    a.box(262, y - 16, 356, 32, t["bg"])
    a.text(440, y + 7, label, 20, weight=700, anchor="middle")
    a.text(440, y + 36, "Nothing in the score was changed below this line", 17, t["soft"], anchor="middle")

    a.panel(928, "d", "Test the same score on new patients")
    x = log_scale(.25, 8, 230, 560)
    a.box(x(1), 948, x(8) - x(1), 124, t["zone"])
    a.text((x(1) + x(8)) / 2, 967, "to pass, lie fully here", 16, t["soft"], anchor="middle")
    a.line(x(1), 948, x(1), 1072, t["soft"], 1.5, "5 4")
    for i, c in enumerate(("radiogenomics", "acrin")):
        e, y = external(c), 995 + i * 48
        assert e["verdict"] == "NOT MET"
        a.text(44, y, NAMES[c], 19, t[c], 700)
        a.text(44, y + 20, f"{e['n']} patients, {e['deaths']} deaths", 16, t["soft"])
        a.line(x(float(e["lo"])), y + 4, x(float(e["hi"])), y + 4, t[c], 4)
        a.dot(x(float(e["hr"])), y + 4, 8, t[c])
        a.text(622, y, f"{e['hr']} ({e['lo']} to {e['hi']})", 19, weight=700)
        a.text(622, y + 21, f"p = {e['p']:.2g}0" if e["p"] == .1 else f"p = {e['p']:.2g}", 18)
        a.text(868, y, "not met", 19, t["bad"], 700, "end")
    a.axis(1076, x, [.25, .5, 1, 2, 4, 8], "hazard ratio per unit of the score, 95% interval")
    return a.svg()


def opening(theme):
    dev = development()
    ext = {c: external(c) for c in ("radiogenomics", "acrin")}
    assert all(e["verdict"] == "NOT MET" for e in ext.values())
    a = Art(theme, 880, 690, "From one staging CT to the question of this study",
            "1, a patient with lung cancer has a chest CT. 2, the scan also shows muscle, fat, bone and lungs. 3, software "
            "takes five measurements. 4, one score is built in Lung1. 5, the fixed score meets new patients. 6, it did not "
            "pass in either cohort.")
    t = a.t
    X, Y = (12, 312, 612), (0, 350)
    heads = (("1", "A patient has lung cancer", "and has a staging chest CT"),
             ("2", "The scan shows more", "than the tumor: a real CT slice"),
             ("3", "Software measures it", "five numbers from the same scan"),
             ("4", "One score is built", f"in Lung1: {dev['n']} patients, {dev['deaths']} deaths"),
             ("5", "New patients, same score", "nothing in the score is changed"),
             ("6", "Does it still work?", "hazard ratio, 95% interval"))
    for i, (n, head, sub) in enumerate(heads):
        x, y = X[i % 3], Y[i // 3]
        a.text(x, y + 30, n, 22, t["lung1"], 700)
        a.text(x + 22, y + 30, head, 18, weight=700)
        a.text(x + 22, y + 53, sub, 15, t["soft"])
    for y in (180, 530):
        a.arrow(274, y, 290, y)
        a.arrow(580, y, 596, y)
    a.line(12, 341, 868, 341, t["line"])

    a.drawing(30, 82, 225, 194, "lung-cancer")
    a.text(142, 304, "one lung with cancer, one healthy", 15, t["soft"], anchor="middle")

    a.photo(312, 92, 258, 160, "workflow-axial.jpg")
    for i, (name, color) in enumerate((("muscle", MUSCLE), ("fat", FAT), ("spine", BONE), ("lungs", LUNG))):
        x = 314 + (0, 74, 124, 190)[i]
        a.box(x, 271, 12, 12, color)
        a.text(x + 17, 282, name, 15)
    a.text(441, 308, "patient LUNG1-001", 14, t["soft"], anchor="middle")

    for x, y, name, what, how, w, h in ((676, 78, "muscle", "Muscle", "area, brightness", 116, 72), (806, 74, "fat", "Fat", "area", 80, 80),
                                        (676, 200, "ribcage", "Spine", "brightness", 80, 80), (806, 200, "emphysema", "Lungs", "emphysema", 80, 80)):
        a.drawing(x - w / 2, y, w, h, name)
        base = 172 if y < 150 else 298
        a.text(x, base, what, 16, weight=700, anchor="middle")
        a.text(x, base + 18, how, 14, t["soft"], anchor="middle")

    lo, hi, x0, x1 = .5, .7, 40, 255
    px = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    for y, name, v, color in ((455, "clinical facts only", dev["c0"], t["soft"]),
                              (520, "with the five measurements added", dev["c1"], t["lung1"])):
        a.text(x0 + 8, y - 16, name, 14.5)
        a.line(x0, y, px(float(v)), y, color, 3)
        a.dot(px(float(v)), y, 8, color)
        a.text(px(float(v)) + 15, y + 6, v, 17, weight=700)
    a.line(x0, 425, x0, 552, t["soft"])
    a.line(x0, 552, x1, 552, t["soft"])
    for v in (.5, .6, .7):
        a.line(px(v), 552, px(v), 558, t["soft"])
        a.text(px(v), 575, f"{v:g}", 14, t["soft"], anchor="middle")
    a.text(148, 600, "C-index: 0.5 is a coin toss, 1 is perfect", 14, t["soft"], anchor="middle")
    a.text(148, 640, "A small gain. Then the score", 16, weight=700, anchor="middle")
    a.text(148, 661, "was fixed.", 16, weight=700, anchor="middle")

    for x, c, name, how in ((378, "radiogenomics", "Radiogenomics", "treated with surgery"), (508, "acrin", "ACRIN 6668", "chemoradiotherapy")):
        a.drawing(x - 40, 424, 80, 172, "patient", t[c])
        a.text(x, 620, name, 16, t[c], 700, "middle")
        a.text(x, 640, f"{ext[c]['n']} patients", 14.5, anchor="middle")
        a.text(x, 659, how, 14, t["soft"], anchor="middle")

    x = log_scale(.25, 8, 625, 855)
    a.box(x(1), 424, x(8) - x(1), 140, t["zone"])
    a.text((x(1) + x(8)) / 2, 442, "to pass: fully here", 14, t["soft"], anchor="middle")
    a.line(x(1), 424, x(1), 564, t["soft"], 1.5, "5 4")
    for y, c in ((484, "radiogenomics"), (540, "acrin")):
        e = ext[c]
        a.line(x(float(e["lo"])), y, x(float(e["hi"])), y, t[c], 4)
        a.dot(x(float(e["hr"])), y, 8, t[c])
        a.text(x(float(e["hr"])), y - 14, e["hr"], 16, weight=700, anchor="middle")
    a.axis(564, x, [.25, .5, 1, 2, 4, 8], "")
    a.text(740, 612, "right of 1: higher score, higher risk", 14, t["soft"], anchor="middle")
    a.text(740, 650, "It passed in neither.", 18, t["bad"], 700, "middle")
    return a.svg()


def two_patients(theme):
    a = Art(theme, 880, 356, "Two typical patients, with and without contrast dye", "")
    t, said, w, h = a.t, [], 432, 267
    for i, (p, how) in enumerate(zip(typical(), ("without contrast dye", "with contrast dye"))):
        x = i * 448
        a.photo(x, 0, w, h, f"patient-{p.patient_id[-3:]}.jpg")
        marks = [("muscle", 20, 40, (.137, .47) if i == 0 else (.155, .48))] + ([("dye in the aorta", 222, 30, (.565, .40))] if i else [])
        for word, tx, ty, (fx, fy) in marks:
            a.text(x + tx, ty, word, 18, "#ffffff", 700)
            a.line(x + tx + 26, ty + 8, x + fx * w, fy * h, "#ffffff", 1.8)
            a.add(f'<circle cx="{x + fx * w:.1f}" cy="{fy * h:.1f}" r="4.5" fill="#ffffff" stroke="#000000" stroke-width="1.5"/>')
        a.text(x, 296, f"{p.patient_id}, {how}", 19, weight=700)
        a.text(x, 322, f"Muscle area {p.t4_smm_cm2:.0f} cm\u00b2", 19)
        a.text(x, 347, f"Muscle brightness {p.t4_smm_hu:.0f} HU", 19, t["bad"] if i else None, 700 if i else 400)
        said.append(f"{p.patient_id}, {how}: muscle area {p.t4_smm_cm2:.0f} square cm, brightness {p.t4_smm_hu:.0f} HU.")
    a.desc = " ".join(said)
    return a.svg()


if __name__ == "__main__":
    for name, draw in (("opening", opening), ("workflow", workflow), ("two-patients", two_patients)):
        for theme in THEMES:
            (OUT / f"{name}-{theme}.svg").write_text(draw(theme), encoding="utf-8")
            print(OUT / f"{name}-{theme}.svg")
