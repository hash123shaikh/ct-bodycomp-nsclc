#!/usr/bin/env python3
"""Figures for the manuscript (main and supplementary), plain journal style (see figstyle.py).

Every number is read from the analysis outputs (results/*.md|csv|txt); nothing is typed by hand.
Outputs (to $CTBC_FIG_OUT, default ./figures): fig1_flow fig2_measurements fig3_markers fig4_validation
fig5_forest figS1_rulev3 figS2_dice figS3_sensitivity figS4_cac.
Run:  python make_figures_tex.py [name ...]   (paths at the top of this file and of posthoc_round1.py)
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.patches import FancyBboxPatch, Rectangle, Ellipse, Circle, FancyArrowPatch
from matplotlib.lines import Line2D

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figstyle as fs
from figstyle import COL, COHORTS, INK, MID, RULE, FAINT

fs.setup()
PRJ = Path('/mnt/data2/projects/host_biomarkers')
MS, RES = PRJ / 'manuscript', PRJ / 'results'
MK = ['emphysema_laa950_log', 't4_smm_cm2', 't4_smm_hu', 't4_sat_cm2', 'bone_hu_thoracic_mean']
LAB = {'emphysema_laa950_log': 'Emphysema %LAA\u2212950, log(1 + %)', 't4_smm_cm2': 'T4 muscle area',
       't4_smm_hu': 'T4 muscle attenuation', 't4_sat_cm2': 'T4 subcutaneous and chest-wall fat',
       'bone_hu_thoracic_mean': 'Thoracic vertebral bone attenuation'}
# row label in the .md reports -> marker key
MDLAB = {'Emphysema': 'emphysema_laa950_log', 'Skeletal muscle area': 't4_smm_cm2',
         'Skeletal muscle density': 't4_smm_hu', 'Subcutaneous fat': 't4_sat_cm2', 'Thoracic vertebral': 'bone_hu_thoracic_mean'}
W = 7.0
MINUS = '\u2212'


# ================================================================ parsing helpers
def u(s):
    """typographic minus"""
    return str(s).replace('-', MINUS)


def md_table(path, after=None):
    """First markdown table after the line containing `after` (or the first table) as a list of dicts."""
    lines = Path(path).read_text().splitlines()
    i = 0
    if after is not None:
        i = next(k for k, l in enumerate(lines) if after in l)
    while not lines[i].lstrip().startswith('|'):
        i += 1
    rows = []
    while i < len(lines) and lines[i].lstrip().startswith('|'):
        rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
        i += 1
    hdr = rows[0]
    return [dict(zip(hdr, r)) for r in rows[2:]]


NUM = r'[+\-\u2212]?\d+(?:\.\d+)?'


def est_ci(s):
    """'2.45 (0.83-7.25)', '+0.002 (-0.010 to +0.026)', '-0.27 (-1.03-0.50)' -> (est, lo, hi)"""
    m = re.search(rf'({NUM})\s*\(({NUM})\s*(?:-|to)\s*({NUM})\)', s)
    return tuple(float(x.replace(MINUS, '-')) for x in m.groups())


def ci(s):
    m = re.search(rf'({NUM})\s*(?:-|to)\s*({NUM})', s)
    return tuple(float(x) for x in m.groups())


def mdkey(label):
    return next(v for k, v in MDLAB.items() if label.startswith(k))


def pfmt(p):
    p = float(p)
    if p < 0.001:
        return 'p < 0.001'
    return f'p = {p:.2g}' if p < 0.01 else f'p = {p:.2f}'


FLOW = json.loads((MS / 'flow_counts.json').read_text())


def validation(cohort):
    """Primary row + sensitivity rows of a validation report."""
    rows = md_table(RES / f'validation_{cohort}.md', '## Primary')
    out = []
    for r in rows:
        hr = est_ci(r['HR per unit (95% CI)'])
        out.append(dict(analysis=r['Analysis'], n=int(r['n']), deaths=int(r['deaths']), hr=hr, lrp=float(r['LR p']),
                        c0=float(r['C clinical']), c1=float(r['C + score']), dc=est_ci(r['ΔC (95% CI)']),
                        slope=est_ci(r['calibration slope (95% CI)'])))
    txt = (RES / f'validation_{cohort}.md').read_text()
    met = re.search(r'Pre-specified success.*?\*\*(.+?)\*\*', txt).group(1)
    return out, met


def lung1_dev():
    rows = md_table(RES / 'results.md')
    oc = {r['Model'].split()[0]: float(r['Optimism-corrected C']) for r in rows}
    txt = (RES / 'results.md').read_text()
    p = float(re.search(r'LR test M2 vs M1.*?p=([\d.]+)', txt).group(1))
    return oc['M1'], oc['M2'], p


def tick_log(ax, ticks, lim):
    ax.set_xscale('log')
    ax.xaxis.set_minor_locator(mticker.NullLocator())
    ax.set_xticks(ticks)
    ax.set_xticklabels([f'{t:g}' for t in ticks])
    ax.set_xlim(*lim)


def clean_y(ax):
    ax.spines['left'].set_visible(False)
    ax.tick_params(axis='y', length=0)


def vgrid(ax):
    ax.grid(axis='x', color=FAINT, lw=0.5)
    ax.set_axisbelow(True)


# ================================================================ Fig 1  study design (drawn in code)
def fig1():
    txt = (RES / 'validation_acrin.md').read_text()
    m = re.search(r'Model (\S+) \(sha256 ([0-9a-f]+)\u2026?, frozen ([\d-]+)\)', txt)
    sha, frozen = m.group(2)[:8], m.group(3)
    nl1 = FLOW['lung1'].get('analysis_development', FLOW['lung1']['analysis'])
    nrg, nac = FLOW['radiogenomics']['analysis'], FLOW['acrin']['analysis']
    W_, H_ = 177.8, 165.0
    fig = plt.figure(figsize=(W_ / 25.4, H_ / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W_)
    ax.set_ylim(0, H_)
    ax.axis('off')

    def T(x, y, s_, size=7, color=INK, ha='left', va='center', **kw):
        ax.text(x, y, s_, fontsize=size, color=color, ha=ha, va=va, **kw)

    def box(x0, y0, x1, y1, k):
        fc, ec = fs.TINTS[k]
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle='round,pad=0,rounding_size=1.6', fc=fc,
                                    ec=ec, lw=0.6, zorder=0))

    def panel(x0, y1, letter, title):
        T(x0 + 2.6, y1 - 2.4, letter, size=9, weight='bold', va='top')
        T(x0 + 7.4, y1 - 2.6, title, size=8, weight='bold', va='top')

    def arrow(x0, y0, x1, y1):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle='-|>', mutation_scale=6, color=MID, lw=0.6,
                                     shrinkA=0, shrinkB=0))

    yt0, yt1, yb0, yb1 = 86.6, 164.2, 0.8, 85.8
    A, B, C = (0.8, 50.6), (51.4, 117.0), (117.8, 177.0)
    D, E = (0.8, 66.0), (66.8, 177.0)
    for (x0, x1), k, (y0, y1) in [(A, 0, (yt0, yt1)), (B, 1, (yt0, yt1)), (C, 2, (yt0, yt1)), (D, 3, (yb0, yb1)),
                                  (E, 4, (yb0, yb1))]:
        box(x0, y0, x1, y1, k)

    # ---------------- a  data
    panel(A[0], yt1, 'a', 'Data')
    coh = [('lung1', 'Lung1', 'development', 'radiotherapy'),
           ('radiogenomics', 'Radiogenomics', 'validation 1', 'surgery'),
           ('acrin', 'ACRIN 6668', 'validation 2', 'chemoradiotherapy')]
    for i, (k, name, role, kind) in enumerate(coh):
        n = FLOW[k]['clinical']
        y = yt1 - 15.0 - i * 18.5
        x = A[0] + 2.6
        col = COL[name.split()[0]]
        ax.add_patch(Rectangle((x, y - 1.3), 2.6, 2.6, fc=col, ec='none'))
        T(x + 4.0, y, name, size=7.5, weight='bold')
        T(A[1] - 2.4, y, role, size=7, color=MID, ha='right')
        T(x, y - 4.2, f'{n} patients, {kind}', size=7, color=MID)
        ax.add_patch(Rectangle((x, y - 9.6), n * 0.1, 2.6, fc=col, ec='none'))
    T(A[0] + 2.6, yt0 + 8.0, 'bar length = patients in the clinical file.\nOne scan-selection pipeline; cohort-\n'
      'specific steps listed in the supplement', size=7, color=MID, va='center', linespacing=1.2)

    # ---------------- b  image preparation and QC
    panel(B[0], yt1, 'b', 'Image preparation and QC')
    steps = [('One CT per patient, from DICOM headers', 'axial, \u2265 40 slices, \u2264 5 mm, \u2265 250 mm long;\n'
              'prefer unenhanced \u2192 PET/CT CT \u2192 soft kernel'),
             ('DICOM \u2192 NIfTI; contrast check', 'contrast-enhanced if aortic blood > 100 HU'),
             ('Segmentation QC', 'TotalSegmentator; Dice vs manual (Lung1)'),
             ('Arms down: excluded', 'humerus on the T4 slice'),
             ('Partial-lung rule (ACRIN)', 'lungs cut off at scan edge \u2192 no emphysema;\n'
              'abdominal series replaced (rule v3)')]
    xc = B[0] + 4.8
    y = yt1 - 14.0
    ys = []
    for i, (head, det) in enumerate(steps):
        ys.append(y)
        T(xc + 4.2, y, head, size=7.5, weight='bold')
        T(xc + 4.2, y - 3.4, det, size=7, color=MID, va='top', linespacing=1.2)
        y -= 14.5 if '\n' in det else 11.4
    ax.plot([xc, xc], [ys[-1], ys[0]], color=RULE, lw=0.8, zorder=1)
    for i, yy in enumerate(ys):
        ax.add_patch(Circle((xc, yy), 2.0, fc='white', ec=INK, lw=0.6, zorder=2))
        T(xc, yy, str(i + 1), size=7, ha='center', zorder=3)

    # ---------------- c  measurement (schematic axial T4 slice)
    panel(C[0], yt1, 'c', 'Measurement at T4')
    cx, cy = (C[0] + C[1]) / 2, yt1 - 26.0
    ax.add_patch(Ellipse((cx, cy), 38, 25, fc=fs.FAT, ec='#8A7A50', lw=0.5, zorder=1))
    ax.add_patch(Ellipse((cx, cy), 33.5, 20.5, fc=fs.MUSCLE, ec='none', zorder=2))
    ax.add_patch(Ellipse((cx, cy + 0.4), 28.5, 16, fc='#DDD6CF', ec='none', zorder=3))
    rng = np.random.default_rng(4)
    for sgn in (-1, 1):
        lx = cx + sgn * 7.4
        ax.add_patch(Ellipse((lx, cy + 1.2), 11.0, 13.0, fc='#C2CCD3', ec='#8E9AA2', lw=0.4, zorder=4))
        pts = rng.uniform(-1, 1, (60, 2))
        pts = pts[(pts ** 2).sum(1) < 0.75]
        ax.scatter(lx + pts[:, 0] * 5.0, cy + 1.2 + pts[:, 1] * 6.0, s=0.8, color='#33404A', lw=0, zorder=5)
    ax.add_patch(Circle((cx, cy - 7.6), 2.4, fc=fs.BONE, ec='#4E7F3A', lw=0.5, zorder=6))
    ax.add_patch(Rectangle((cx - 0.6, cy - 11.4), 1.2, 2.2, fc=fs.BONE, ec='#4E7F3A', lw=0.4, zorder=6))
    ax.add_patch(Circle((cx + 0.6, cy + 2.6), 2.1, fc='#CFC5BB', ec='#9C9086', lw=0.4, zorder=6))
    ax.add_patch(Circle((cx + 1.7, cy + 3.6), 0.55, fc='white', ec=INK, lw=0.4, zorder=7))

    def badge(x, y, s_, tx, ty):
        ax.plot([x, tx], [y, ty], color=INK, lw=0.5, zorder=8)
        ax.add_patch(Circle((x, y), 2.0, fc='white', ec=INK, lw=0.6, zorder=9))
        T(x, y, s_, size=7, ha='center', zorder=10, weight='bold')

    badge(cx - 24.0, cy + 8.0, '1', cx - 8.5, cy + 3.5)
    badge(cx - 24.0, cy - 4.0, '2', cx - 13.5, cy - 4.0)
    badge(cx - 24.0, cy - 11.0, '3', cx - 7.0, cy - 8.7)
    badge(cx + 24.0, cy + 8.0, '4', cx + 18.2, cy + 4.5)
    badge(cx + 24.0, cy - 9.0, '5', cx + 2.4, cy - 7.8)
    badge(cx + 11.0, cy + 16.5, '+', cx + 1.9, cy + 3.9)
    items = [('1', 'Emphysema: % lung voxels < \u2212950 HU'), ('2', 'Muscle area (cm\u00b2), \u221229 to 150 HU'),
             ('3', 'Muscle attenuation (mean HU)'), ('4', 'Subcutaneous fat area (cm\u00b2)'),
             ('5', 'Thoracic vertebral bone attenuation (HU)'), ('+', 'Coronary calcium, Agatston (secondary)')]
    y = cy - 19.5
    for k_, t_ in items:
        T(C[0] + 4.0, y, k_, size=7, weight='bold', ha='center')
        T(C[0] + 7.2, y, t_, size=7)
        y -= 4.1
    T(C[0] + 2.6, yt0 + 3.4, 'TotalSegmentator masks; 2\u20134 on the T4 mid-slice', size=7, color=MID)

    # ---------------- d  freeze and lock
    panel(D[0], yb1, 'd', 'Freeze and lock')
    chain = ['Lung1 Cox model with the five markers', 'weights, means and SDs \u2192 read-only JSON',
             f'SHA-256 in the protocol log ({sha}\u2026)', 'validation script locked (own hash)']
    bx0, bx1 = D[0] + 3.0, D[1] - 3.0
    y = yb1 - 12.0
    for i, t_ in enumerate(chain):
        ax.add_patch(FancyBboxPatch((bx0, y - 3.6), bx1 - bx0, 7.2, boxstyle='round,pad=0,rounding_size=0.8',
                                    fc='white', ec=RULE, lw=0.6, zorder=2))
        T((bx0 + bx1) / 2, y, t_, size=7, ha='center', zorder=3)
        arrow((bx0 + bx1) / 2, y - 3.6, (bx0 + bx1) / 2, y - 8.4)
        y -= 12.0
    ax.add_patch(FancyBboxPatch((bx0, y - 5.6), bx1 - bx0, 11.2, boxstyle='round,pad=0,rounding_size=0.8',
                                fc='white', ec=INK, lw=0.9, zorder=2))
    T((bx0 + bx1) / 2, y + 2.2, 'Success rule, fixed in advance', size=7, color=MID, ha='center', zorder=3)
    T((bx0 + bx1) / 2, y - 2.2, 'LR p < 0.05 and HR > 1', size=8, weight='bold', ha='center', zorder=3)
    T(D[0] + 3.0, yb0 + 6.5, f'Frozen {frozen}, before any ACRIN\noutcome was opened.', size=7, color=MID,
      linespacing=1.2)

    # ---------------- e  tests and the question each answers
    panel(E[0], yb1, 'e', 'Tests and the question each answers')
    c1, c2 = E[0] + 3.0, E[0] + 60.0
    yh = yb1 - 12.5
    T(c1, yh, 'Test', size=7.5, weight='bold', color=MID)
    T(c2, yh, 'Question it answers', size=7.5, weight='bold', color=MID)
    ax.plot([c1, E[1] - 3.0], [yh - 2.6, yh - 2.6], color=INK, lw=0.7)
    rows = [('Development', f'Lung1, n = {nl1}; LR test (5 df),\noptimism-corrected C-index',
             'Do the five markers improve a clinical\nCox model?'),
            ('External validation, locked script', 'frozen score; Radiogenomics analysed\nbefore freeze, ACRIN blind',
             'Does the frozen score add to each\ncohort\u2019s own clinical model?'),
            ('Sensitivity analyses\n(some chosen after Lung1 results)', 'arms down included, outliers, contrast,\nCT type, lossy compression',
             'Does the answer depend on choices\nmade during image preparation?'),
            ('Exploratory pooled analysis', 'Cox stratified by cohort; markers\nper within-cohort SD',
             'Do single markers point the same\nway in every cohort?')]
    y = yh - 7.0
    for i, (head, det, q) in enumerate(rows):
        T(c1, y, str(i + 1), size=7.5, weight='bold')
        T(c1 + 4.0, y + 1.6, head, size=7.5, weight='bold', va='top', linespacing=1.15)
        T(c1 + 4.0, y - 2.6 - 3.3 * head.count('\n'), det, size=7, color=MID, va='top', linespacing=1.2)
        T(c2, y + 1.6, q, size=7, va='top', linespacing=1.2)
        extra = 3.3 * head.count('\n')
        if i < len(rows) - 1:
            ax.plot([c1, E[1] - 3.0], [y - 11.0 - extra, y - 11.0 - extra], color=FAINT, lw=0.6)
        y -= 16.5 + extra
    return fs.save(fig, 'fig1_architecture')


def acrin_no_ct(f):
    """Split ACRIN 'no eligible CT' (read-only): patients absent from the TCIA imaging digest vs patients in TCIA
    whose pre-treatment download (CT series within 60 d of the first study) contained no CT series."""
    clin = pd.read_csv('/mnt/data2/NSCLC_ready/clinical_harmonized.csv')
    idx = pd.read_csv('/mnt/data2/NSCLC_ready/image_index.csv')
    dig = pd.read_excel('/mnt/data2/ACRIN-NSCLC-FDG-PET/metadata/nbia_digest_full_collection.xlsx',
                        usecols=['Patient ID'])
    ids = set(clin.loc[clin.dataset == 'acrin', 'patient_id'])
    miss = ids - set(idx.loc[idx.dataset == 'acrin', 'patient_id'])
    not_tcia = len(miss - set(dig['Patient ID']))
    no_pre = len(miss) - not_tcia
    assert len(miss) == f['clinical'] - f['with_ct']
    return (not_tcia, no_pre), ('not imaged in TCIA', 'no pretreatment CT')


# ================================================================ Fig 3  patient flow
def fig3():
    W_, H_ = 177.8, 120.0
    fig = plt.figure(figsize=(W_ / 25.4, H_ / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W_)
    ax.set_ylim(0, H_)
    ax.axis('off')
    names = [('lung1', 'Lung1', 'development'), ('radiogenomics', 'Radiogenomics', 'validation 1'),
             ('acrin', 'ACRIN', 'validation 2')]
    cw = (W_ - 1.6 - 2 * 0.8) / 3
    for i, (k, n, role) in enumerate(names):
        f = FLOW[k]
        c = COL[n]
        x0 = 0.8 + i * (cw + 0.8)
        fc, ec = fs.TINTS[i]
        ax.add_patch(FancyBboxPatch((x0, 0.8), cw, H_ - 1.6, boxstyle='round,pad=0,rounding_size=1.6', fc=fc,
                                    ec=ec, lw=0.6, zorder=0))
        ax.text(x0 + 2.6, H_ - 4.2, 'abc'[i], fontsize=9, weight='bold', va='top')
        ax.add_patch(Rectangle((x0 + 7.0, H_ - 7.3), 2.6, 2.6, fc=c, ec='none'))
        ax.text(x0 + 11.0, H_ - 4.2, n, fontsize=8, weight='bold', va='top')
        ax.text(x0 + 11.0, H_ - 8.4, role, fontsize=7.5, color=MID, va='top')
        last = f.get('analysis_development', f['analysis'])
        arms_up = f['all_markers'] - f['arms_down_excluded']
        steps = [('clinical data', f['clinical']), ('eligible CT', f['with_ct']),
                 ('all 5 markers', f['all_markers']), ('arms up at T4', arms_up),
                 ('analysis set', last)]
        exc = [(f['clinical'] - f['with_ct'], 'no eligible CT') if k != 'acrin' else acrin_no_ct(f),
               (f['with_ct'] - f['all_markers'], 'a marker missing'),
               (f['arms_down_excluded'], 'arms down'),
               (arms_up - last, 'no tumor volume' if k == 'lung1' else 'no usable survival')]
        bw, bh = 22.0, 11.0
        bx = x0 + 4.0
        ys = [H_ - 27.0 - j * 21.0 for j in range(5)]
        for j, ((lab, v), yb) in enumerate(zip(steps, ys)):
            fin = j == 4
            ax.add_patch(FancyBboxPatch((bx, yb), bw, bh, boxstyle='round,pad=0,rounding_size=1.0',
                                        fc=c if fin else 'white', ec=c if fin else RULE, lw=0.8 if fin else 0.6,
                                        zorder=2))
            tc = 'white' if fin else INK
            ax.text(bx + bw / 2, yb + bh - 3.4, f'n = {v}', ha='center', va='center', fontsize=8, weight='bold',
                    color=tc, zorder=3)
            ax.text(bx + bw / 2, yb + 3.1, lab, ha='center', va='center', fontsize=7, color=tc if fin else MID,
                    zorder=3)
            if j < 4:
                y_top, y_bot = yb, ys[j + 1] + bh
                ax.add_patch(FancyArrowPatch((bx + bw / 2, y_top), (bx + bw / 2, y_bot), arrowstyle='-|>',
                                             mutation_scale=6, color=MID, lw=0.6, shrinkA=0, shrinkB=0))
                nx_, why = exc[j]
                ym = (y_top + y_bot) / 2
                ax.plot([bx + bw / 2, bx + bw + 2.0], [ym, ym], color=MID, lw=0.6)
                lab_ = (f'{MINUS}{nx_}\n{why}' if not isinstance(nx_, tuple) else
                        '\n'.join(f'{MINUS}{n_} {w_}' for n_, w_ in zip(nx_, why)))
                ax.text(bx + bw + 3.0, ym, lab_, va='center', fontsize=7,
                        color=INK if (nx_ if not isinstance(nx_, tuple) else sum(nx_)) else MID, linespacing=1.15)
        ax.text(bx + bw / 2, ys[-1] - 3.2, f"{f['deaths']} deaths", ha='center', va='center', fontsize=7.5,
                color=INK)
    return fs.save(fig, 'fig3_flow')


# ================================================================ Fig 4  marker shift
def grid_2x3(h=5.2, top=0.875, bottom=0.09, left=0.085, right=0.985, wspace=0.16, hspace=0.52):
    fig = plt.figure(figsize=(W, h))
    gs = fig.add_gridspec(2, 3, left=left, right=right, top=top, bottom=bottom, wspace=wspace, hspace=hspace)
    axs = [fig.add_subplot(gs[r, c]) for r, c in [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1)]]
    return fig, axs, fig.add_subplot(gs[1, 2])


def fig4():
    d = pd.read_csv(MS / 'shift_data.csv')
    rng = np.random.default_rng(1)
    lo, hi = -4.0, 4.0
    fig, axs, key = grid_2x3()
    for k, (a, mk) in enumerate(zip(axs, MK)):
        sd1 = d[(d.marker == mk) & (d.cohort == 'Lung1')].z.dropna().std(ddof=1)
        for i, g in enumerate(COHORTS):
            v = d[(d.marker == mk) & (d.cohort == g)].z.dropna().values
            vc = v.clip(lo, hi)
            ncl = int(((v < lo) | (v > hi)).sum())
            if ncl:
                a.text(i, lo - 0.65, f'{ncl} clipped', ha='center', va='center', fontsize=7, color=MID)
            if i > 0:
                a.text(i, lo - 1.55, f'SD \u00d7{np.std(v, ddof=1) / sd1:.1f}', ha='center', va='center',
                       fontsize=7, color=INK)
            a.scatter(i + rng.uniform(-0.27, 0.27, len(vc)), vc, s=2.2, color=COL[g], alpha=0.45, lw=0,
                      rasterized=True)
            q = np.percentile(v, [25, 50, 75])
            a.plot([i - 0.34, i + 0.34], [q[1]] * 2, color=INK, lw=1.4, solid_capstyle='butt')
            a.plot([i, i], [q[0], q[2]], color=INK, lw=0.8)
            med = 0.0 if abs(q[1]) < 0.05 else q[1]
            a.text(i, hi + 0.45, u(f'{med:+.1f}').replace(f'{MINUS}0.0', '0.0').replace('+0.0', '0.0'),
                   ha='center', va='bottom', fontsize=7, color=INK)
        a.axhline(0, color='#4A555C', lw=0.7, ls=(0, (3, 2)), zorder=1.5)
        a.set_xticks([0, 1, 2])
        a.set_xticklabels(['Lung1', 'Radio-\ngenomics', 'ACRIN'])
        a.tick_params(axis='x', length=0)
        a.set_ylim(lo - 2.0, hi + 1.35)
        a.set_yticks([-4, -2, 0, 2, 4])
        a.set_yticklabels([u(t) for t in ['-4', '-2', '0', '2', '4']])
        a.set_title(LAB[mk], loc='left', fontsize=7.5, weight='bold', pad=4)
        a.spines['bottom'].set_visible(False)
        a.grid(axis='y', color=FAINT, lw=0.5)
        a.set_axisbelow(True)
        if k in (0, 3):
            a.set_ylabel('Lung1 SD units (0 = Lung1 mean)')
    key.axis('off')
    key.text(0.02, 0.98, 'How to read', fontsize=7.5, weight='bold', va='top', transform=key.transAxes)
    key.text(0.02, 0.84, 'Each dot is one patient; dots are\ncolored by cohort.\n'
             'Black bar: median (printed above).\nVertical line: interquartile range.\n\n'
             'Values standardized with the frozen\nLung1 mean and SD, as the frozen\nmodel sees them.\n\n'
             f'Values beyond \u00b1{int(hi)} SD are drawn\nat \u00b1{int(hi)}; their number is printed\nunder each cohort.\n\nSD \u00d7: SD in that cohort divided by\nthe Lung1 SD.', fontsize=7, color=MID, va='top', linespacing=1.3,
             transform=key.transAxes)
    fs.figure_box(fig, 'Marker levels shift between cohorts (Lung1-SD units)')
    return fs.save(fig, 'fig4_shift')


# ================================================================ Fig 5  validation
def fig5():
    m1, m2, p_dev = lung1_dev()
    ext = {}
    for coh, key in [('Radiogenomics', 'radiogenomics'), ('ACRIN', 'acrin')]:
        rows, met = validation(key)
        ext[coh] = (rows[0], met)
    fig = plt.figure(figsize=(W, 4.6))
    a = fig.add_axes([0.215, 0.565, 0.175, 0.30])
    b = fig.add_axes([0.665, 0.565, 0.17, 0.30])
    ca = fig.add_axes([0.215, 0.115, 0.175, 0.255])
    cb = fig.add_axes([0.665, 0.115, 0.17, 0.255])
    fs.draw_box(fig, 0.004, 0.475, 0.497, 0.995, 0, 'a', 'Discrimination: small gain in development only')
    fs.draw_box(fig, 0.503, 0.475, 0.996, 0.995, 1, 'b', 'Frozen score: success rule not met',
                'rule fixed in advance: LR p < 0.05 and HR > 1')
    fs.draw_box(fig, 0.004, 0.005, 0.996, 0.465, 2, 'c', 'External cohorts: \u0394C near zero; adjusted slopes '
                'imprecise (Radiogenomics) or reversed (ACRIN)')
    PH_ = json.loads((RES / 'posthoc_round1.json').read_text())['D']
    # ---- a  C-index
    rows = [('Lung1', 'Lung1 (development,\noptimism-corrected)', m1, m2, p_dev)]
    rows += [(g, f'{g}\n(apparent, score refitted)', ext[g][0]['c0'], ext[g][0]['c1'], ext[g][0]['lrp'])
             for g in ['Radiogenomics', 'ACRIN']]
    for i, (g, lab, c0, c1, p) in enumerate(rows):
        y = 2 - i
        a.plot([c0, c1], [y, y], color=COL[g], lw=1.4, zorder=1)
        a.plot(c0, y, '|', ms=10, mew=1.6, color=COL[g], zorder=2)
        a.plot(c1, y, 'o', ms=5, color=COL[g], mec='white', mew=0.6, zorder=3)
        a.text(1.04, y, f'{c0:.3f} \u2192 {c1:.3f}\nLR {pfmt(p)}', transform=a.get_yaxis_transform(),
               va='center', fontsize=7, color=INK, linespacing=1.2)
    a.set_yticks([2, 1, 0])
    a.set_yticklabels([r[1] for r in rows], linespacing=1.15)
    a.set_ylim(-0.6, 2.6)
    a.set_xlim(0.55, 0.75)
    a.set_xticks([0.55, 0.60, 0.65, 0.70, 0.75])
    a.set_xticklabels(['0.55', '0.60', '0.65', '0.70', '0.75'])
    a.set_xlabel('Harrell C-index')
    clean_y(a)
    vgrid(a)
    a.legend(handles=[Line2D([], [], marker='|', ls='', color=MID, mew=1.6, ms=10, label='clinical model'),
                      Line2D([], [], marker='o', ls='', color=MID, ms=5, label='+ score')],
             loc='lower center', bbox_to_anchor=(0.5, 1.03), ncol=2, frameon=False, handletextpad=0.2,
             columnspacing=1.2, borderaxespad=0)
    # ---- b  frozen-score HR
    for i, g in enumerate(['Radiogenomics', 'ACRIN']):
        r, met = ext[g]
        hr, lo, hi = r['hr']
        y = 1 - i
        b.plot([lo, hi], [y, y], color=COL[g], lw=1.4, solid_capstyle='butt')
        b.plot(hr, y, 'o', ms=5, color=COL[g], mec='white', mew=0.6)
        b.text(1.04, y, f'{hr:.2f} ({lo:.2f}\u2013{hi:.2f})\nLR {pfmt(r["lrp"])}\n{met.lower()}',
               transform=b.get_yaxis_transform(), va='center', fontsize=7, linespacing=1.2)
    b.axvline(1, color='#4A555C', lw=0.7, ls=(0, (3, 2)), zorder=1.5)
    tick_log(b, [0.25, 0.5, 1, 2, 4, 8], (0.22, 9.5))
    b.set_yticks([1, 0])
    b.set_yticklabels(['Radiogenomics', 'ACRIN'])
    b.set_ylim(-0.6, 1.6)
    b.set_xlabel('HR per unit of fixed score (95% CI)')
    clean_y(b)
    vgrid(b)
    # ---- c  ΔC and calibration slope (replaces a table)
    for j, (s, field, xl, ref, lim, ticks) in enumerate([
            (ca, 'dc', '\u0394C-index, + score vs clinical (95% CI)', 0, (-0.04, 0.04), [-0.04, -0.02, 0, 0.02, 0.04]),
            (cb, 'slope', 'Slope of fixed score (95% CI)', 1, (-1.4, 2.3), [-1, 0, 1, 2])]):
        for i, g in enumerate(['Radiogenomics', 'ACRIN']):
            e, lo, hi = ext[g][0][field]
            y = 1 - i
            fmt = (lambda v: u(f'{v:+.3f}')) if field == 'dc' else (lambda v: u(f'{v:.2f}'))
            if field == 'dc':
                s.plot([lo, hi], [y, y], color=COL[g], lw=1.4, solid_capstyle='butt')
                s.plot(e, y, 'o', ms=5, color=COL[g], mec='white', mew=0.6)
                s.text(1.04, y, f'{fmt(e)}\n({fmt(lo)} to {fmt(hi)})', transform=s.get_yaxis_transform(),
                       va='center', fontsize=7, linespacing=1.2)
                continue
            # locked: score fitted alone (filled); post hoc: adjusted for clinical covariates (open)
            pk = PH_['radiogenomics' if g == 'Radiogenomics' else 'acrin']
            for dy, (ee, ll, hh), filled in [(0.2, (e, lo, hi), True),
                                             (-0.2, (pk['adj_slope'], pk['adj_slope_lo'], pk['adj_slope_hi']), False)]:
                s.plot([ll, hh], [y + dy, y + dy], color=COL[g], lw=1.4 if filled else 1.0, solid_capstyle='butt',
                       ls='-' if filled else (0, (2.5, 1.2)))
                if filled:
                    s.plot(ee, y + dy, 'o', ms=5, color=COL[g], mec='white', mew=0.6, zorder=3)
                else:
                    s.plot(ee, y + dy, 'o', ms=5, mfc='white', mec=COL[g], mew=1.2, zorder=3)
                    s.text(ll, y + dy + 0.07, 'post hoc', ha='left', va='bottom', fontsize=7, style='italic',
                           color=COL[g])
                s.text(1.04, y + dy, f'{fmt(ee)} ({fmt(ll)} to {fmt(hh)})', transform=s.get_yaxis_transform(),
                       va='center', fontsize=7)
        s.axvline(ref, color='#4A555C', lw=0.7, ls=(0, (3, 2)), zorder=1.5)
        s.set_xlim(*lim)
        s.set_ylim(-0.6, 1.6)
        s.set_yticks([1, 0])
        s.set_yticklabels(['Radiogenomics', 'ACRIN'])
        s.set_xticks(ticks)
        s.set_xticklabels([u(f'{t:g}') for t in ticks])
        s.set_xlabel(xl)
        clean_y(s)
        vgrid(s)
    cb.legend(handles=[Line2D([], [], marker='o', color=MID, mec='white', ms=5, lw=1.4,
                              label='prespecified: score fitted alone'),
                       Line2D([], [], marker='o', mfc='white', mec=MID, mew=1.2, color=MID, ms=5, lw=1.0,
                              ls=(0, (2.5, 1.2)), label='post hoc: adjusted for clinical covariates')],
              loc='lower right', bbox_to_anchor=(0.985, 0.378), bbox_transform=fig.transFigure, ncol=2,
              frameon=False, handletextpad=0.3,
              columnspacing=1.0, borderaxespad=0, handlelength=2.0)
    return fs.save(fig, 'fig5_validation')


# ================================================================ Fig 6  forest per marker
def fig6():
    d = pd.read_csv(MS / 'forest_data.csv')
    groups = COHORTS + ['Pooled, all cohorts', 'Pooled, without Lung1']
    ylab = ['Lung1', 'Radiogenomics', 'ACRIN', 'Pooled, all', 'Pooled, no Lung1']
    ypos = [4.9, 3.9, 2.9, 1.25, -0.35]
    fig, axs, key = grid_2x3(h=5.1 if fs.PLAIN else 5.4, top=0.95 if fs.PLAIN else 0.875, left=0.15, wspace=0.12,
                             hspace=0.55)
    for k, (a, mk) in enumerate(zip(axs, MK)):
        s = d[d.marker == mk].set_index('group').loc[groups]
        for i, g in enumerate(groups):
            r = s.loc[g]
            y = ypos[i]
            a.plot([r.lo, r.hi], [y, y], color=COL[g], lw=1.3, solid_capstyle='butt')
            a.plot(r.hr, y, 'D' if i >= 3 else 'o', ms=4.2 if i >= 3 else 4.6, color=COL[g], mec='white', mew=0.5)
            if i >= 3:
                a.text(r.hr, y + 0.42, f'{r.hr:.2f} ({r.lo:.2f}\u2013{r.hi:.2f})', ha='center', va='bottom',
                       fontsize=7, color=INK, zorder=3,
                       bbox=dict(boxstyle='square,pad=0.1', fc='white' if fs.PLAIN else fs.TINTS[0][0], ec='none'))
        a.axvline(1, color='#4A555C', lw=0.7, ls=(0, (3, 2)), zorder=1.5)
        a.axhline(2.25, color=RULE, lw=0.5)
        tick_log(a, [0.5, 0.75, 1, 1.5], (0.45, 1.75))
        a.set_title(LAB[mk], loc='left', fontsize=7.5, weight='normal' if fs.PLAIN else 'bold', pad=4)
        vgrid(a)
        clean_y(a)
        a.set_ylim(-0.85, 5.4)
        a.set_yticks(ypos)
        a.set_yticklabels(ylab if k in (0, 3) else [])
        a.set_xlabel('HR per SD (95% CI)')
    key.axis('off')
    key.text(0.02, 0.98, 'How to read', fontsize=7.5, weight='bold', va='top', transform=key.transAxes)
    key.text(0.02, 0.84, 'Hazard ratio per 1 SD within each\ncohort, adjusted for the cohort\u2019s\n'
             'clinical model and contrast.\n\nHR < 1: longer survival with more\nof the marker.\n\n'
             'Dots: single cohorts. Diamonds:\nexploratory Cox model stratified\nby cohort, HR (95% CI) printed.', fontsize=7,
             color=MID, va='top', linespacing=1.3, transform=key.transAxes)
    fs.figure_box(fig, 'Exploratory: muscle and fat estimates below 1 in most cohorts; bone discordant')
    return fs.save(fig, 'fig6_forest')


# ================================================================ Fig S1  coronary calcium
def figS1():
    rows = md_table(RES / 'pooled_exploratory.md', '## E)')
    per = {r['Cohorts']: (int(r['n']), int(r['deaths']), est_ci(r['HR (95% CI)']), float(r['p'])) for r in rows}
    order = [('Lung1', 'Lung1', COL['Lung1']), ('Radiogenomics', 'Radiogenomics', COL['Radiogenomics']),
             ('ACRIN', 'ACRIN', COL['ACRIN']), ('all cohorts', 'Pooled, all', COL['Pooled, all cohorts']),
             ('without Lung1', 'Pooled, no Lung1', COL['Pooled, without Lung1'])]
    # categories: Lung1 from sensitivity.md (S5), external cohorts from the validation reports
    cat = {}
    for r in md_table(RES / 'sensitivity.md', '## S5'):
        if r['HR'] != '1 (ref)':
            cat.setdefault('Lung1', {})[r['CAC category']] = (float(r['HR']),) + ci(r['95% CI'])
    for g, key in [('Radiogenomics', 'radiogenomics'), ('ACRIN', 'acrin')]:
        for r in md_table(RES / f'validation_{key}.md', '| CAC category'):
            if r['HR (95% CI)'] != '1 (ref)':
                cat.setdefault(g, {})[r['CAC category']] = est_ci(r['HR (95% CI)'])
    cats = ['1-100', '101-400', '>400']
    fig = plt.figure(figsize=(W, 3.5))
    a = fig.add_axes([0.155, 0.17, 0.20, 0.62])
    b = fig.add_axes([0.70, 0.17, 0.27, 0.62])
    fs.draw_box(fig, 0.004, 0.008, 0.497, 0.992, 0, 'a', 'Per SD of log(1 + Agatston)',
                'exploratory; unenhanced scans; HR per within-cohort SD')
    fs.draw_box(fig, 0.503, 0.008, 0.996, 0.992, 1, 'b', 'By category (reference: CAC = 0)',
                'adjusted for each cohort\u2019s clinical model (Lung1: + tumor volume)')
    ypos = [4.2, 3.2, 2.2, 0.8, -0.2]
    for (k, lab, c), y in zip(order, ypos):
        n, d, (hr, lo, hi), p = per[k]
        a.plot([lo, hi], [y, y], color=c, lw=1.3, solid_capstyle='butt')
        a.plot(hr, y, 'D' if y < 1.5 else 'o', ms=4.4, color=c, mec='white', mew=0.5)
        a.text(1.04, y, f'{hr:.2f} ({lo:.2f}\u2013{hi:.2f})\nn = {n}, {d} deaths', transform=a.get_yaxis_transform(),
               va='center', fontsize=7, linespacing=1.15)
    a.axvline(1, color='#4A555C', lw=0.7, ls=(0, (3, 2)), zorder=1.5)
    a.axhline(1.5, color=RULE, lw=0.5)
    tick_log(a, [0.5, 1, 2], (0.45, 2.4))
    a.set_ylim(-0.8, 4.8)
    a.set_yticks(ypos)
    a.set_yticklabels([o[1] for o in order])
    a.set_xlabel('HR per SD (95% CI)')
    clean_y(a)
    vgrid(a)
    off = {'Lung1': 0.25, 'Radiogenomics': 0.0, 'ACRIN': -0.25}
    for i, ct in enumerate(cats):
        for g in COHORTS:
            hr, lo, hi = cat[g][ct]
            y = 2 - i + off[g]
            b.plot([lo, hi], [y, y], color=COL[g], lw=1.3, solid_capstyle='butt')
            b.plot(hr, y, 'o', ms=4.4, color=COL[g], mec='white', mew=0.5)
    for i in range(len(cats) - 1):
        b.axhline(1.5 - i, color=RULE, lw=0.5)
    b.axvline(1, color='#4A555C', lw=0.7, ls=(0, (3, 2)), zorder=1.5)
    tick_log(b, [0.05, 0.1, 0.25, 0.5, 1, 2, 4], (0.04, 5))
    b.set_ylim(-0.6, 2.6)
    b.set_yticks([2, 1, 0])
    b.set_yticklabels([f'CAC {u(c).replace(MINUS, chr(8211))}' for c in cats])
    b.set_xlabel('HR vs CAC = 0 (95% CI)')
    b.legend(handles=[Line2D([], [], marker='o', ls='', color=COL[g], ms=4.4, label=g) for g in COHORTS],
             loc='lower left', bbox_to_anchor=(-0.02, 1.0), ncol=3, frameon=False, handletextpad=0.1,
             columnspacing=0.9, borderaxespad=0.1)
    clean_y(b)
    vgrid(b)
    return fs.save(fig, 'figS1_cac')


# ================================================================ Fig S2  sensitivity analyses
def figS2():
    l1 = md_table(RES / 'sensitivity.md', '| Analysis')
    ext = []
    for g, key in [('Radiogenomics', 'radiogenomics'), ('ACRIN', 'acrin')]:
        rows, _ = validation(key)
        ext += [(g, r) for r in rows]
    G = json.loads((RES / 'posthoc_round1.json').read_text())['G']
    GLAB = [('rg_complete', 'Radiogenomics', 'complete clinical data'), ('rg_soft', 'Radiogenomics', 'soft kernel only'),
            ('rg_softmed', 'Radiogenomics', 'sharp kernels excluded'), ('rg_unenh', 'Radiogenomics', 'unenhanced only'),
            ('rg_nofov', 'Radiogenomics', 'FOV-truncated excluded'), ('ac_nofov', 'ACRIN', 'FOV-truncated excluded'),
            ('ac_soft', 'ACRIN', 'soft kernel only')]
    fig = plt.figure(figsize=(W, 7.0))
    a = fig.add_axes([0.40, 0.675, 0.30, 0.240])
    b = fig.add_axes([0.40, 0.072, 0.30, 0.452])
    fs.draw_box(fig, 0.004, 0.608, 0.996, 0.995, 0, 'a', 'Lung1: host markers add to the clinical model in most sets',
                'LR test of the five markers (5 df) on top of clinical + tumor volume + contrast')
    fs.draw_box(fig, 0.004, 0.005, 0.996, 0.598, 1, 'b', 'External cohorts: rule not met in any locked set; '
                'post hoc subsets are exploratory',
                'fixed score added to each cohort\u2019s clinical model; HR per unit of score')
    n = len(l1)
    for i, r in enumerate(l1):
        y = n - 1 - i
        p = float(r['LR p (host)'])
        a.plot([p], [y], 'o', ms=4.6, color=COL['Lung1'], mec='white', mew=0.5)
        a.plot([1e-3, p], [y, y], color=COL['Lung1'], lw=0.6, alpha=0.5)
        a.text(1.04, y, f"n = {r['n']}   C {r['C M1']} \u2192 {r['C M2']}", transform=a.get_yaxis_transform(),
               va='center', fontsize=7)
    a.axvline(0.05, color='#4A555C', lw=0.7, ls=(0, (3, 2)), zorder=1.5)
    a.text(0.05, n - 0.35, ' p = 0.05', fontsize=7, color=MID, va='bottom', ha='left')
    a.set_xscale('log')
    a.xaxis.set_minor_locator(mticker.NullLocator())
    a.set_xticks([0.001, 0.01, 0.05, 0.1, 1])
    a.set_xticklabels(['0.001', '0.01', '0.05', '0.1', '1'])
    a.set_xlim(1e-3, 1.2)
    a.set_ylim(-0.6, n + 0.2)
    a.set_yticks(range(n))
    a.set_yticklabels([r['Analysis'] for r in l1][::-1])
    a.set_xlabel('LR p for the five CT markers (log scale)')
    clean_y(a)
    vgrid(a)
    m = len(ext)
    nG = len(GLAB)
    off = nG + 1.6          # post hoc rows sit below the locked rows, after a heading row
    for j, (k, g, lab) in enumerate(GLAB):
        r = G[k]
        y = nG - 1 - j
        b.plot([r['lo'], r['hi']], [y, y], color=COL[g], lw=1.0, solid_capstyle='butt', ls=(0, (2.5, 1.2)))
        b.plot(r['hr'], y, 'o', ms=4.6, mfc='white', mec=COL[g], mew=1.1)
        pp = r['p']
        pt = f'p = {pp:.2g}' if pp < 0.1 else f'p = {pp:.2f}'
        b.text(1.04, y, f"n = {r['n']}   {r['hr']:.2f} ({r['lo']:.2f}\u2013{r['hi']:.2f}),  LR {pt}",
               transform=b.get_yaxis_transform(), va='center', fontsize=7)
    b.axhline(nG + 0.05, color=INK, lw=0.6)
    b.text(-0.03, nG + 0.55, 'post hoc (not pre-specified; unadjusted)', transform=b.get_yaxis_transform(),
           ha='right', va='center', fontsize=7.5, weight='bold', color=INK)
    for i, (g, r) in enumerate(ext):
        y = off + m - 1 - i
        hr, lo, hi = r['hr']
        b.plot([lo, hi], [y, y], color=COL[g], lw=1.3, solid_capstyle='butt')
        b.plot(hr, y, 'o', ms=4.6, color=COL[g], mec='white', mew=0.5)
        b.text(1.04, y, f"n = {r['n']}   {hr:.2f} ({lo:.2f}\u2013{hi:.2f}),  LR {pfmt(r['lrp'])}",
               transform=b.get_yaxis_transform(), va='center', fontsize=7)
    b.axvline(1, color='#4A555C', lw=0.7, ls=(0, (3, 2)), zorder=1.5)
    nr = sum(1 for g, _ in ext if g == 'Radiogenomics')
    b.axhline(off + m - nr - 0.5, color=RULE, lw=0.5)
    b.axhline(nG - 5 - 0.5, color=RULE, lw=0.5)
    tick_log(b, [0.125, 0.25, 0.5, 1, 2, 4, 8, 16, 32], (0.1, 36))
    b.set_xticklabels(['0.125', '0.25', '0.5', '1', '2', '4', '8', '16', '32'])
    b.set_ylim(-0.6, off + m - 0.4)
    b.set_yticks(list(range(nG)) + [off + q for q in range(m)])
    b.set_yticklabels([f'{g}, {lab}' for _, g, lab in GLAB][::-1] +
                      [f"{g}: {r['analysis']}" for g, r in ext][::-1])
    b.set_xlabel('HR per unit of fixed score (95% CI)')
    clean_y(b)
    vgrid(b)
    return fs.save(fig, 'figS2_sensitivity')


# ================================================================ Fig S3  Dice
def figS3():
    d = pd.read_csv(RES / 'qc_dice_lung1.csv')
    names = {'lung_left': 'Left lung', 'lung_right': 'Right lung', 'heart': 'Heart', 'spinal_cord': 'Spinal cord',
             'esophagus': 'Esophagus'}
    order = [o for o in ['lung_left', 'lung_right', 'heart', 'spinal_cord', 'esophagus'] if o in set(d.organ)]
    rng = np.random.default_rng(3)
    labs = []
    fig = plt.figure(figsize=(W, 3.3))
    a = fig.add_axes([0.13, 0.17, 0.70, 0.71 if fs.PLAIN else 0.62])
    for i, o in enumerate(order):
        v = d[d.organ == o].dice.values
        y = len(order) - 1 - i
        a.scatter(v, y + rng.uniform(-0.22, 0.22, len(v)), s=3, color=COL['Lung1'], alpha=0.4, lw=0, rasterized=True)
        q = np.percentile(v, [25, 50, 75])
        a.add_patch(Rectangle((q[0], y - 0.3), q[2] - q[0], 0.6, fc='none', ec=INK, lw=0.8, zorder=3))
        a.plot([q[1], q[1]], [y - 0.3, y + 0.3], color=INK, lw=1.6, zorder=4)
        a.text(1.03, y, f'median {q[1]:.2f}\nIQR {q[0]:.2f}\u2013{q[2]:.2f}', transform=a.get_yaxis_transform(),
               va='center', fontsize=7, linespacing=1.15)
        labs.append(f'{names[o]}\nn = {len(v)}')
    a.set_xlim(0, 1.0)
    a.set_ylim(-0.6, len(order) - 0.4)
    a.set_yticks(range(len(order)))
    a.set_yticklabels(labs[::-1], linespacing=1.15)
    a.set_xlabel('Dice coefficient, TotalSegmentator vs manual contour')
    clean_y(a)
    vgrid(a)
    fs.figure_box(fig, 'Automatic contours agree closely with the manual Lung1 contours')
    fig.text(0.016, 0.975 if fs.PLAIN else 0.885, 'each dot is one patient; box: interquartile range; thick line: median', fontsize=7,
             color=MID, va='top')
    return fs.save(fig, 'figS3_dice')


# ================================================================ CT helpers
def load_ct(pid, ds='lung1', segs=('total', 'tissue')):
    import nibabel as nib
    ct = nib.as_closest_canonical(nib.load(f'/mnt/data2/NSCLC_ready/{ds}/{pid}/ct.nii.gz'))
    out = [np.asanyarray(ct.dataobj)]
    for n in segs:
        img = nib.as_closest_canonical(nib.load(str(PRJ / 'segs' / ds / pid / f'{n}.nii.gz')))
        out.append(np.asanyarray(img.dataobj))
    return out, tuple(float(z) for z in ct.header.get_zooms())


def radiology_view(vols):
    """Patient's right on the left of the picture. Only the display changes (added 2026-12-28); no measurement uses this."""
    return [v[::-1] for v in vols]


LUNGS = [10, 11, 12, 13, 14]


def t4_mid(t):
    """T4 mid-slice exactly as extract.py chooses it: middle of all axial slices holding any T4 (label 40) voxel"""
    zs = np.where((t == 40).any(axis=(0, 1)))[0]
    return int(zs[len(zs) // 2])


def bone_core(t, vb, sp, lab=40):
    """vertebral-body core used by extract.py for bone attenuation: (vertebra & vertebral body) eroded 2 mm in-plane"""
    from scipy import ndimage
    from extract import ball
    return ndimage.binary_erosion((t == lab) & (vb == 1), ball(2, sp, inplane_only=True))


def show(ax, img, sp_x, sp_y, win, cx, cy, wmm, ratio, cmap='gray'):
    """img indexed [row=y, col=x] (already transposed), origin lower; window centred at (cx, cy) mm"""
    ny, nx = img.shape
    ax.imshow(np.clip(img, *win), cmap=cmap, origin='lower', extent=(0, nx * sp_x, 0, ny * sp_y),
              interpolation='antialiased', vmin=win[0], vmax=win[1])
    hmm = wmm * ratio
    ax.set_xlim(cx - wmm / 2, cx + wmm / 2)
    ax.set_ylim(cy - hmm / 2, cy + hmm / 2)
    ax.set_facecolor('black')
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def overlay(ax, mask_colors, sp_x, sp_y, shape):
    ny, nx = shape
    ov = np.zeros(shape + (4,))
    for m, c, al in mask_colors:
        ov[m] = matplotlib.colors.to_rgba(c, al)
    ax.imshow(ov, origin='lower', extent=(0, nx * sp_x, 0, ny * sp_y), interpolation='nearest')


def scalebar(ax, mm=50, yf=0.05):
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    xe = x1 - 0.05 * (x1 - x0)
    ye = y0 + yf * (y1 - y0)
    ax.plot([xe - mm, xe], [ye, ye], color='white', lw=1.5, solid_capstyle='butt')
    ax.text(xe - mm / 2, ye + 0.015 * (y1 - y0), f'{mm // 10} cm', color='white', fontsize=7, ha='center',
            va='bottom')


def body_center(sl, sp_x, sp_y):
    from scipy import ndimage
    lab, n = ndimage.label(ndimage.binary_opening(sl > -500, iterations=2))
    big = np.argmax(np.bincount(lab.ravel())[1:]) + 1
    ys, xs = np.where(lab == big)
    return ((xs.min() + xs.max()) / 2 * sp_x, (ys.min() + ys.max()) / 2 * sp_y, (xs.max() - xs.min()) * sp_x,
            (ys.max() - ys.min()) * sp_y)


def label(ax, letter, text):
    bb = dict(boxstyle='square,pad=0.25', fc='black', ec='none', alpha=0.6)
    ax.text(0.025, 0.975, letter, transform=ax.transAxes, color='white', fontsize=9, weight='bold', va='top', bbox=bb)
    ax.text(0.085, 0.972, text, transform=ax.transAxes, color='white', fontsize=7.5, va='top', bbox=bb)


# ================================================================ Fig 2  measurements on real CT
def fig2():
    PW, PH = 3.5, 3.15
    fig = plt.figure(figsize=(2 * PW, 2 * PH))
    axa = fig.add_axes([0, 0.5, 0.5, 0.5])
    axb = fig.add_axes([0.5, 0.5, 0.5, 0.5])
    axc = fig.add_axes([0, 0, 0.5, 0.5])
    axd = fig.add_axes([0.5, 0, 0.5, 0.5])
    ratio = PH / PW
    (c, t, ti, vb), sp = load_ct('LUNG1-001', segs=('total', 'tissue', 'vbody'))
    c, t, ti, vb = radiology_view((c, t, ti, vb))
    z = t4_mid(t)
    y = int(np.argmax(np.isin(t, LUNGS).sum(axis=(0, 2))))
    cor = c[:, y, :].T
    zext = cor.shape[0] * sp[2]
    bx, _, bw, _ = body_center(c[:, :, z].T, sp[0], sp[1])
    show(axa, cor, sp[0], sp[2], (-1000, 400), bx, zext / 2, zext / ratio, ratio)
    axa.contour(np.isin(t[:, y, :], LUNGS).T, levels=[0.5], colors=[fs.LUNGLINE], linewidths=0.8,
                extent=(0, cor.shape[1] * sp[0], 0, zext), origin='lower')
    zl = (z + 0.5) * sp[2]
    axa.axhline(zl, color=fs.T4LINE, lw=0.9, ls=(0, (4, 2)))
    x0, x1 = axa.get_xlim()
    axa.text(x1 - 0.03 * (x1 - x0), zl + 4, 'T4 mid-slice', color='white', fontsize=7.5, va='bottom', ha='right',
             bbox=dict(boxstyle='square,pad=0.2', fc='black', ec='none', alpha=0.6))
    label(axa, 'a', 'Coronal: lung outline and T4 level')
    scalebar(axa)
    # sagittal inset through the T4 centroid: thoracic vertebrae, T4 highlighted
    xs4 = int(np.round(np.where(t == 40)[0].mean()))
    sag = c[xs4, ::-1, :].T        # front of the body on the left
    tsg = t[xs4, ::-1, :].T
    ys4 = np.where(tsg == 40)
    ins = axa.inset_axes([0.02, 0.02, 0.17, 0.36])
    cy_ = ys4[1].mean() * sp[1]
    zc_ = ys4[0].mean() * sp[2]
    hh = 150.0
    ri = 0.36 * PH / (0.17 * PW)
    show(ins, sag, sp[1], sp[2], (-200, 600), cy_ - 15, zc_, hh / ri, ri)
    thor = np.isin(tsg, [44 - i for i in range(1, 13)]) & (tsg != 40)
    overlay(ins, [(thor, 'white', 0.25), (tsg == 40, fs.BONE, 0.85)], sp[1], sp[2], sag.shape)
    ins.axhline(zl, color=fs.T4LINE, lw=0.8, ls=(0, (3, 2)))
    x0i, x1i = ins.get_xlim()
    ins.text(x1i - 0.06 * (x1i - x0i), zl + 5, 'T4', color='white', fontsize=7, weight='bold', va='bottom', ha='right',
             bbox=dict(boxstyle='square,pad=0.15', fc='black', ec='none', alpha=0.6))
    ins.text(0.5, 0.03, 'sagittal', transform=ins.transAxes, color='white', fontsize=7, ha='center', va='bottom',
             bbox=dict(boxstyle='square,pad=0.15', fc='black', ec='none', alpha=0.6))
    for spn in ins.spines.values():
        spn.set_visible(True)
        spn.set_color('white')
        spn.set_linewidth(0.8)
    # b  axial T4 arms up
    sl = c[:, :, z].T
    tt = ti[:, :, z].T
    musc = (tt == 3) & (sl >= -29) & (sl <= 150)
    fat = (tt == 1) & (sl >= -190) & (sl <= -30)
    bone = bone_core(t, vb, sp)[:, :, z].T
    cx, cy, w_, h_ = body_center(sl, sp[0], sp[1])
    wmm = max(w_ * 1.08, h_ * 1.2 / ratio)
    show(axb, sl, sp[0], sp[1], (-200, 250), cx, cy + 0.02 * wmm * ratio, wmm, ratio)
    overlay(axb, [(musc, fs.MUSCLE, 0.6), (fat, fs.FAT, 0.6), (bone, fs.BONE, 0.7)], sp[0], sp[1], sl.shape)
    label(axb, 'b', 'Axial T4 mid-slice, arms up (LUNG1-001)')
    scalebar(axb)
    # c  arms down
    (c3, t3, ti3), sp3 = load_ct('LUNG1-003')
    c3, t3, ti3 = radiology_view((c3, t3, ti3))
    z3 = t4_mid(t3)
    sl3 = c3[:, :, z3].T
    tt3 = ti3[:, :, z3].T
    musc3 = (tt3 == 3) & (sl3 >= -29) & (sl3 <= 150)
    hum = np.isin(t3[:, :, z3].T, [69, 70])
    fat3 = (tt3 == 1) & (sl3 >= -190) & (sl3 <= -30)
    cx, cy, w_, h_ = body_center(sl3, sp3[0], sp3[1])
    wmm = max(w_ * 1.04, h_ * 1.2 / ratio)
    show(axc, sl3, sp3[0], sp3[1], (-200, 250), cx, cy + 0.02 * wmm * ratio, wmm, ratio)
    overlay(axc, [(musc3, fs.MUSCLE, 0.6), (fat3, fs.FAT, 0.6), (hum, fs.HUMERUS, 0.9)], sp3[0], sp3[1], sl3.shape)
    label(axc, 'c', 'Axial T4, arms down: excluded (LUNG1-003)')
    scalebar(axc, yf=0.16)
    # d  legend
    axd.axis('off')
    axd.set_xlim(0, 1)
    axd.set_ylim(0, 1)
    axd.text(0.06, 0.93, 'd', fontsize=9, weight='bold', va='top')
    axd.text(0.12, 0.925, 'Key', fontsize=8, weight='bold', va='top')
    items = [('line', fs.LUNGLINE, 'Lung outline (emphysema: % of lung voxels < \u2212950 HU)'),
             ('dash', '#222222', 'T4 mid-slice = middle of all slices containing T4\n(level of the T4 measurements)'),
             ('patch', fs.MUSCLE, 'Skeletal muscle, \u221229 to 150 HU (area, attenuation)'),
             ('patch', fs.FAT, 'Subcutaneous and chest-wall fat (TotalSegmentator\n\u2018subcutaneous_fat\u2019), \u2212190 to \u221230 HU (area)'),
             ('patch', fs.BONE, 'Vertebral-body core (bone attenuation ROI): T4\nshown; marker = mean of per-vertebra medians\nover all fully imaged thoracic bodies'),
             ('patch', fs.HUMERUS, 'Humerus on the T4 slice = arms down')]
    for i, (kind, col, txt) in enumerate(items):
        yy = 0.82 - i * 0.096
        if kind == 'patch':
            axd.add_patch(Rectangle((0.06, yy - 0.022), 0.06, 0.044, fc=col, ec='none', alpha=0.85))
        elif kind == 'line':
            axd.plot([0.06, 0.12], [yy, yy], color=col, lw=1.6)
        else:
            axd.plot([0.06, 0.12], [yy, yy], color=col, lw=1.0, ls=(0, (4, 2)))
        axd.text(0.15, yy, txt, va='center', fontsize=7.5)
    axd.text(0.06, 0.24, 'All masks from TotalSegmentator (total and tissue\ntasks), '
             'with the HU windows applied on top.\nWith the arms down, arm muscle and fat lie in the\n'
             'T4 slice, so these scans were excluded from the\nprimary analyses.', fontsize=7.5, color=MID,
             va='top', linespacing=1.3)
    fig.add_artist(Line2D([0.5, 0.5], [0.5, 1], transform=fig.transFigure, color='white', lw=1.5))
    fig.add_artist(Line2D([0, 0.5], [0.5, 0.5], transform=fig.transFigure, color='white', lw=1.5))
    return fs.save(fig, 'fig2_measurements')


# ================================================================ Fig S4  rule v3 montage
V3 = ['024', '028', '048', '072', '147', '184', '209', '238']


def figS4():
    FH = 4.6
    fig = plt.figure(figsize=(W, FH))
    m, top, gap = 0.012, (0.90 if fs.PLAIN else 0.835), 0.006
    pw = (1 - 2 * m - 3 * gap) / 4
    ph = (top - m - gap) / 2
    ratio = (ph * FH) / (pw * W)
    for k, sfx in enumerate(V3):
        pid = f'ACRIN-NSCLC-FDG-PET-{sfx}'
        (c, t), sp = load_ct(pid, 'acrin', segs=('total',))
        r, col = divmod(k, 4)
        ax = fig.add_axes([m + col * (pw + gap), m + (1 - r) * (ph + gap), pw, ph])
        y = int(np.argmax(np.isin(t, LUNGS).sum(axis=(0, 2))))
        cor = c[:, y, :].T
        zext = cor.shape[0] * sp[2]
        xs = np.where((c[:, y, :] > -500).any(axis=1))[0]
        cx = (xs.min() + xs.max()) / 2 * sp[0]
        wmm = max((xs.max() - xs.min()) * sp[0] * 1.02, zext / ratio)
        show(ax, cor, sp[0], sp[2], (-1000, 400), cx, zext / 2, wmm, ratio)
        ax.contour(np.isin(t[:, y, :], LUNGS).T, levels=[0.5], colors=[fs.LUNGLINE], linewidths=0.6,
                   extent=(0, cor.shape[1] * sp[0], 0, zext), origin='lower')
        t4 = t == 40
        notes = []
        zspan = (c.shape[2] - 1) * sp[2]
        if 200 <= zspan < 250:                         # PROTOCOL rule v3: last-resort chest series, 200-249 mm
            notes.append('last-resort series\n(200\u2013249 mm)')
        lung = np.isin(t, LUNGS)
        if max(lung[:, :, 0].sum(), lung[:, :, -1].sum()) > 10000:   # partial-lung rule
            notes.append('lung bases cut off:\nemphysema missing')
        if t4[:, :, 0].any() or t4[:, :, -1].any():   # extract.py: T4 touching the scan edge -> no T4 features
            notes.append('stray T4 voxels\non top slice:\nT4 features missing')
        else:
            z = t4_mid(t)
            ax.axhline((z + 0.5) * sp[2], color='white', lw=0.8, ls=(0, (4, 2)))
        if notes:
            ax.text(0.96, 0.97, '\n'.join(notes), transform=ax.transAxes, color='white', fontsize=7, ha='right',
                    va='top', linespacing=1.15, bbox=dict(boxstyle='square,pad=0.2', fc='black', ec='none', alpha=0.6))
        bb = dict(boxstyle='square,pad=0.2', fc='black', ec='none', alpha=0.6)
        ax.text(0.04, 0.97, f'ACRIN-{sfx}', transform=ax.transAxes, color='white', fontsize=7.5, weight='bold',
                va='top', bbox=bb)
        ax.text(0.04, 0.03, f'{cor.shape[0]} slices \u00d7 {sp[2]:g} mm ({zspan:g} mm)', transform=ax.transAxes, color='white',
                fontsize=7, va='bottom', bbox=bb)
    fs.figure_box(fig, 'Selection rule v3: the series now used for the eight ACRIN patients whose selected CT changed')
    fig.text(0.016, 0.985 if fs.PLAIN else 0.918, 'coronal slice through the widest part of the lungs; blue: lung outline (TotalSegmentator); '
             'dashed: T4 mid-slice (middle of all slices containing T4);\nbottom: slices \u00d7 thickness '
             '(z-extent). Seven replaced an abdominal series; ACRIN-024 had no eligible CT under rule v2.',
             fontsize=7, color=MID, va='top', linespacing=1.2)
    for ax in fig.axes:
        ax.set_facecolor('black')
    return fs.save(fig, 'figS4_rulev3')


# ================================================================ NEW Fig 1  study flow (plain CONSORT/STARD style)
def _box(ax, x, y, w, h, text, fill='white', bold_first=False, fs_=7.2, ha='center'):
    ax.add_patch(Rectangle((x, y), w, h, fc=fill, ec='black', lw=0.6, zorder=2))
    tx = x + w / 2 if ha == 'center' else x + 1.6
    if bold_first and '\n' in text:
        head, rest = text.split('\n', 1)
        nl = rest.count('\n') + 1
        lh = fs_ * 0.3528 * 1.25        # line height in mm
        yt = y + h / 2 + nl * lh / 2
        ax.text(tx, yt, head, ha=ha, va='center', fontsize=fs_, weight='bold', zorder=3)
        ax.text(tx, yt - lh * (nl + 1) / 2, rest, ha=ha, va='center', fontsize=fs_, zorder=3, linespacing=1.25)
    else:
        ax.text(tx, y + h / 2, text, ha=ha, va='center', fontsize=fs_, zorder=3, linespacing=1.25)


def _arrow(ax, p0, p1):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=6, color='black', lw=0.6,
                                 shrinkA=0, shrinkB=0, zorder=1))


def fig1_flow():
    W_, H_ = 177.8, 133.0
    fig = plt.figure(figsize=(W_ / 25.4, H_ / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W_)
    ax.set_ylim(0, H_)
    ax.axis('off')
    names = [('lung1', 'Lung1', 'Development cohort\n(radiotherapy)'),
             ('radiogenomics', 'NSCLC Radiogenomics', 'External validation cohort\n(surgery)'),
             ('acrin', 'ACRIN 6668', 'External validation cohort\n(chemoradiotherapy)')]
    cw = W_ / 3
    bw, bh, sw = 22.0, 9.6, 31.6
    for i, (k, n, role) in enumerate(names):
        f = FLOW[k]
        x0 = i * cw
        bx = x0 + 1.5
        sx = bx + bw + 3.5
        ax.text(bx, H_ - 2.0, n, fontsize=8, weight='bold', va='top')
        ax.text(bx, H_ - 6.2, role, fontsize=7.2, va='top', linespacing=1.2)
        last = f.get('analysis_development', f['analysis'])
        arms_up = f['all_markers'] - f['arms_down_excluded']
        steps = [f"Clinical file\nn = {f['clinical']}", f"Eligible CT\nn = {f['with_ct']}",
                 f"All five markers\nn = {f['all_markers']}", f"Arms up at T4\nn = {arms_up}",
                 f"Analysis set\nn = {last}\n{f['deaths']} deaths"]
        if k == 'acrin':
            (n1, n2), _ = acrin_no_ct(f)
            e1 = f'Not imaged in TCIA, n = {n1}\nNo pretreatment CT, n = {n2}'
        else:
            e1 = f"No eligible CT\nn = {f['clinical'] - f['with_ct']}"
        exc = [e1, f"A marker missing\nn = {f['with_ct'] - f['all_markers']}",
               f"Arms down at T4\nn = {f['arms_down_excluded']}",
               (f'No tumor volume\nn = {arms_up - last}' if k == 'lung1'
                else f'No usable survival data\nn = {arms_up - last}')]
        ytop = H_ - 15.0
        step = 16.8
        ys = [ytop - bh - j * step for j in range(5)]
        for j, (txt, yb) in enumerate(zip(steps, ys)):
            h = bh + (3.0 if j == 4 else 0)
            yy = yb - (3.0 if j == 4 else 0)
            _box(ax, bx, yy, bw, h, txt, fill='#E6E6E6' if j == 4 else 'white')
            if j < 4:
                xm = bx + bw / 2
                _arrow(ax, (xm, yb), (xm, ys[j + 1] + bh))
                ym = (yb + ys[j + 1] + bh) / 2
                eh = 8.4 if '\n' in exc[j] else 5.6
                ax.plot([xm, sx], [ym, ym], color='black', lw=0.6, zorder=1)
                _box(ax, sx, ym - eh / 2, sw, eh, exc[j], fs_=7, ha='left')
    # ---- model development and testing band
    yb0 = 6.0
    bh2 = 13.0
    ax.plot([1.5, W_ - 1.5], [yb0 + bh2 + 9.0] * 2, color='#999999', lw=0.5)
    ax.text(1.5, yb0 + bh2 + 7.2, 'Model development and testing', fontsize=7.5, weight='bold', va='top')
    b1 = (1.5, 40.0)
    b2 = (52.0, 36.0)
    _box(ax, b1[0], yb0, b1[1], bh2, 'Model developed in Lung1\n(Cox model, 5 CT markers)')
    _box(ax, b2[0], yb0, b2[1], bh2, 'Model fixed before\nexternal testing')
    _arrow(ax, (b1[0] + b1[1], yb0 + bh2 / 2), (b2[0], yb0 + bh2 / 2))
    x3, w3, h3 = 101.0, 75.3, 6.0
    _box(ax, x3, yb0 + bh2 - h3 + 1.5, w3, h3, 'Radiogenomics (outcomes analyzed before the model was fixed)', fs_=7)
    _box(ax, x3, yb0 - 1.5, w3, h3, 'ACRIN 6668 (blind test)', fs_=7)
    xs = b2[0] + b2[1]
    xm = xs + 4.0
    ax.plot([xs, xm], [yb0 + bh2 / 2] * 2, color='black', lw=0.6)
    for yy in [yb0 + bh2 - h3 / 2 + 1.5, yb0 - 1.5 + h3 / 2]:
        ax.plot([xm, xm], [yb0 + bh2 / 2, yy], color='black', lw=0.6)
        _arrow(ax, (xm, yy), (x3, yy))
    return fs.save(fig, 'fig1_flow')


# ================================================================ NEW Fig 3  marker values in native units
def _primary_sets():
    """Primary analysis sets exactly as the locked code builds them (posthoc_round1 helpers: analyze.prep +
    locked cohort_frame/add_score + outcome filter; Lung1 development rule). Read-only; no files are written."""
    import posthoc_round1 as P
    V = P.load_locked()
    df, _ = P.load_all()
    return {'Lung1': P.lung1_dev(df), 'Radiogenomics': P.ext_set(V, df, 'radiogenomics'),
            'ACRIN': P.ext_set(V, df, 'acrin')}, P.kernel_class


def fig3_markers():
    sets, kclass = _primary_sets()
    panels = [('laa950_pct', 'Emphysema, %LAA\u2212950 (%)', 'kernel'),
              ('t4_smm_cm2', 'T4 muscle area (cm\u00b2)', 'contrast'),
              ('t4_smm_hu', 'T4 muscle attenuation (HU)', 'contrast'),
              ('t4_sat_cm2', 'T4 subcutaneous and chest-wall fat (cm\u00b2)', 'contrast'),
              ('bone_hu_thoracic_mean', 'Thoracic vertebral bone attenuation (HU)', 'contrast')]
    fig = plt.figure(figsize=(W, 5.6))
    gs = fig.add_gridspec(2, 3, left=0.075, right=0.99, top=0.91, bottom=0.10, wspace=0.30, hspace=0.70)
    axs = [fig.add_subplot(gs[r, c]) for r in range(2) for c in range(3)]
    rng = np.random.default_rng(7)
    LOG_FLOOR = 0.01
    counts = {}
    for k, (a, (col, lab, split)) in enumerate(zip(axs, panels)):
        ymax_txt = []
        for i, g in enumerate(COHORTS):
            d = sets[g]
            if split == 'kernel':
                kc = d.kernel.map(kclass)
                groups = [('soft', d[kc == 'soft']), ('medium/sharp', d[kc.isin(['medium', 'sharp'])])]
                counts[(g, 'kernel unknown')] = int((kc == 'unknown').sum())
            else:
                cf = d.contrast.astype(bool)
                groups = [('unenhanced', d[~cf]), ('contrast', d[cf])]
            for j, (gname, sub) in enumerate(groups):
                v = pd.to_numeric(sub[col], errors='coerce').dropna().values
                counts[(g, col, gname)] = len(v)
                x = i + (-0.19 if j == 0 else 0.19)
                if len(v) == 0:
                    a.text(x, 0.02, 'n = 0', transform=a.get_xaxis_transform(), ha='center', fontsize=7, color=MID)
                    continue
                vp = np.maximum(v, LOG_FLOOR) if split == 'kernel' else v
                a.scatter(x + rng.uniform(-0.09, 0.09, len(vp)), vp, s=1.6, lw=0, alpha=0.35,
                          color=COL[g] if j == 1 else '#9AA3A8', zorder=1, rasterized=True)
                bp = a.boxplot([vp], positions=[x], widths=0.3, whis=(5, 95), showfliers=False, patch_artist=True,
                               medianprops=dict(color='black', lw=1.1), whiskerprops=dict(color='black', lw=0.6),
                               capprops=dict(color='black', lw=0.6),
                               boxprops=dict(lw=0.7, ec=COL[g], fc=COL[g] if j == 1 else 'white', alpha=0.9))
                for b in bp['boxes']:
                    b.set_zorder(2)
                med = float(np.median(v))
                ymax_txt.append((x, med, np.percentile(vp, 95)))
                a.text(x, -0.035, f'{len(v)}', transform=a.get_xaxis_transform(), ha='center', va='top', fontsize=7,
                       color=INK)
        a.set_xticks([0, 1, 2])
        a.set_xticklabels(['Lung1', 'Radio-\ngenomics', 'ACRIN'])
        a.tick_params(axis='x', length=0, pad=13)
        a.set_xlim(-0.55, 2.55)
        if split == 'kernel':
            a.set_yscale('log')
            a.set_ylim(LOG_FLOOR * 0.6, 1500)
            a.set_yticks([0.01, 0.1, 1, 10, 100])
            a.set_yticklabels(['\u22640.01', '0.1', '1', '10', '100'])
            a.yaxis.set_minor_locator(mticker.NullLocator())
        lo_, hi_ = a.get_ylim()
        for x, med, p95 in ymax_txt:
            if split == 'kernel':
                yt = p95 * 1.35
                txt = f'{med:.2g}' if med < 1 else f'{med:.1f}'
            else:
                yt = p95 + 0.035 * (hi_ - lo_)
                txt = f'{med:.0f}'
            a.text(x, yt, u(txt), ha='center', va='bottom', fontsize=7, color=INK)
        if split != 'kernel':
            a.set_ylim(lo_, hi_ + 0.10 * (hi_ - lo_))
        if split == 'kernel':
            a.legend([Rectangle((0, 0), 1, 1, fc='white', ec='#555555', lw=0.7),
                      Rectangle((0, 0), 1, 1, fc='#555555', ec='#555555', lw=0.7)],
                     ['soft kernel', 'medium or sharp kernel'], loc='upper left', bbox_to_anchor=(0.01, 1.0),
                     frameon=False, handlelength=1.2, handleheight=0.8, fontsize=7, borderaxespad=0.2,
                     labelspacing=0.25)
        a.text(-0.55, -0.035, 'n', transform=a.get_xaxis_transform(), ha='left', va='top', fontsize=7, color=MID)
        a.set_title(lab, loc='left', fontsize=7.5, pad=4)
        a.text(-0.16, 1.10, 'abcde'[k], transform=a.transAxes, fontsize=9, weight='bold', va='bottom')
        a.grid(axis='y', color=FAINT, lw=0.5)
        a.set_axisbelow(True)
    key = axs[5]
    key.axis('off')
    hs = [Rectangle((0, 0), 1, 1, fc='white', ec='#555555', lw=0.7),
          Rectangle((0, 0), 1, 1, fc='#555555', ec='#555555', lw=0.7)]
    key.legend(hs, ['unenhanced', 'contrast-enhanced'],
               loc='upper left', bbox_to_anchor=(0.0, 1.02), frameon=False, handlelength=1.4, fontsize=7,
               borderaxespad=0)
    unk = counts[('Lung1', 'kernel unknown')]
    key.text(0.0, 0.80, 'Contrast split: panels b\u2013e. Panel a is\nsplit by kernel (legend in panel a).\n\n'
             'Box: interquartile range; line: median\n(value printed above); whiskers:\n'
             '5th\u201395th percentile; dots: patients.\nn under each box. Colors: cohorts.\n\n'
             f'a: log scale, values \u2264 0.01% drawn at\n0.01%. Lung1 scans with no kernel\nrecorded (n = {unk}) '
             'are not shown.', transform=key.transAxes, fontsize=7, color=MID, va='top', linespacing=1.3)
    fig3_markers.counts = counts
    return fs.save(fig, 'fig3_markers')


NEW = {'fig1_flow': ('fig1_flow', None), 'fig2_measurements': ('fig2', 'fig2_measurements'),
       'fig3_markers': ('fig3_markers', None), 'fig4_validation': ('fig5', 'fig5_validation'),
       'fig5_forest': ('fig6', 'fig6_forest'), 'figS1_rulev3': ('figS4', 'figS4_rulev3'),
       'figS2_dice': ('figS3', 'figS3_dice'), 'figS3_sensitivity': ('figS2', 'figS2_sensitivity'),
       'figS4_cac': ('figS1', 'figS1_cac')}


if __name__ == '__main__':
    # plain journal style; new file names (old files are kept untouched)
    fs.PLAIN = True
    _save = fs.save
    REN = {old: new for new, (_, old) in NEW.items() if old}
    fs.save = lambda fig, name: _save(fig, REN.get(name, name))
    todo = sys.argv[1:] or list(NEW)
    for name in todo:
        w, h = globals()[NEW[name][0]]()
        print(f'{name}: {w:.2f} x {h:.2f} in')
