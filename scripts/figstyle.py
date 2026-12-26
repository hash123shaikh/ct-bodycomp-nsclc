"""Shared figure style for the host-marker manuscript (LaTeX builds).

Plain figure style (Liberation Sans, small ink-coloured text, each panel in its own
lightly tinted rounded box, bold panel letter top-left, optional one-line bold message title per panel), adapted to
the journal rules of this paper: width <= 7.0 in, height <= 7.0 in, every text >= 7 pt at final size, vector PDF
with embedded TrueType fonts, 600-dpi LZW TIFF for upload and a 300-dpi PNG preview.

Cohort colours were checked with the dataviz skill's validate_palette.js (light mode, surfaces #FFFFFF and all five
panel tints, --pairs all): all checks pass (worst CVD pair teal/orange protan dE 14.6; worst normal-vision pair
violet/teal dE 18.6). Output in manuscript/latex/figures/palette_check.txt.
"""
import io
import os
from pathlib import Path
from PIL import Image
import matplotlib
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
from matplotlib.text import Text
import matplotlib.pyplot as plt

# ---------------------------------------------------------------- palette
LUNG1, RADIO, ACRIN = '#009090', '#C4661A', '#5B5FC7'
POOL_ALL, POOL_EXT = '#222222', '#5E6A71'
INK, MID, RULE, FAINT = '#222222', '#5E6A71', '#C9D1D6', '#E6EAED'
COL = {'Lung1': LUNG1, 'Radiogenomics': RADIO, 'ACRIN': ACRIN,
       'Pooled, all cohorts': POOL_ALL, 'Pooled, without Lung1': POOL_EXT}
COHORTS = ['Lung1', 'Radiogenomics', 'ACRIN']
# anatomy overlays on CT (a separate encoding, kept away from the cohort hues)
MUSCLE, FAT, BONE, HUMERUS, LUNGLINE, T4LINE = '#E04848', '#F2C230', '#7FD35B', '#E05BD0', '#56C8F0', '#FFFFFF'

FAM = 'Liberation Sans'
MIN_PT = 7.0
BASE_PT = 7.5
MAX_IN = 7.0

# same five tints and borders pale blue, teal, lavender, sand, sage
TINTS = [('#EDF2F7', '#C9D6E3'), ('#E8F3F2', '#BFDCD9'), ('#F1EEF6', '#D3CBE2'), ('#F7F2EA', '#E3D6C1'),
         ('#EEF3EC', '#CCDAC7')]

OUT = Path(os.environ.get("CTBC_FIG_OUT", "figures"))


def setup():
    for f in Path('/usr/share/fonts/truetype/liberation').glob('LiberationSans-*.ttf'):
        font_manager.fontManager.addfont(str(f))
    plt.rcParams.update({'font.family': FAM, 'font.size': BASE_PT, 'axes.titlesize': BASE_PT,
                         'axes.labelsize': BASE_PT, 'xtick.labelsize': 7, 'ytick.labelsize': 7,
                         'legend.fontsize': 7, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.edgecolor': '#555555', 'axes.linewidth': 0.6, 'xtick.major.width': 0.6,
                         'ytick.major.width': 0.6, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5,
                         'xtick.color': '#444444', 'ytick.color': '#444444', 'axes.labelcolor': INK,
                         'text.color': INK, 'savefig.dpi': 300, 'pdf.fonttype': 42, 'ps.fonttype': 42,
                         'mathtext.fontset': 'custom', 'mathtext.rm': FAM, 'mathtext.it': f'{FAM}:italic',
                         'mathtext.bf': f'{FAM}:bold', 'axes.titlelocation': 'left', 'axes.titleweight': 'normal'})


PLAIN = False   # True: standard journal style (no tinted boxes, no bold message titles; letters only)


def figure_box(fig, msg=None, tint=0, letter=None):
    """One tinted rounded box over the whole figure, with an optional bold message title top-left."""
    W, H = fig.get_size_inches()
    ar = W / H
    if PLAIN:
        for ax in fig.axes:
            ax.set_facecolor('none')
        if letter:
            fig.text(0.010, 1 - 0.012 * ar, letter, fontsize=9, fontweight='bold', ha='left', va='top', color=INK)
        fig.patch.set_facecolor('white')
        return
    fc, ec = TINTS[tint % len(TINTS)]
    fig.add_artist(FancyBboxPatch((0.004, 0.004 * ar), 0.992, 1 - 0.008 * ar, transform=fig.transFigure,
                                  boxstyle='round,pad=0,rounding_size=0.012', mutation_aspect=ar, fc=fc, ec=ec,
                                  lw=0.6, zorder=-10))
    for ax in fig.axes:
        ax.set_facecolor('none')
    x = 0.016
    if letter:
        fig.text(x, 1 - 0.016 * ar, letter, fontsize=9, fontweight='bold', ha='left', va='top', color=INK)
        x += 0.03
    if msg:
        fig.text(x, 1 - 0.0175 * ar, msg, fontsize=8, fontweight='bold', ha='left', va='top', color=INK)
    fig.patch.set_facecolor('white')


def box_panels(fig, axes=None, pad=0.012, gap=0.008, relayout=True, tints=None, w_pad=3.6, h_pad=1.6,
               tight_rect=None):
    """Draw one tinted box behind each axes, covering its labels, titles and legends.

    Boxes in the same row share their top and bottom; neighbouring boxes are split halfway between the panels
    so that they never overlap. A panel letter given as a one-character left title (ax.set_title('a', loc='left'))
    moves to the box's top-left corner; ax.msg (optional) is a one-line bold message title next to it.
    relayout re-runs tight_layout with extra padding; pass False for figures laid out with subplots_adjust.
    """
    axes = list(fig.axes if axes is None else axes)
    W, H = fig.get_size_inches()
    ar = W / H
    tints = tints or TINTS
    if relayout:
        kw = dict(pad=1.0, w_pad=w_pad, h_pad=h_pad)
        if tight_rect is not None:
            kw['rect'] = tight_rect
        fig.tight_layout(**kw)
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    inv = fig.transFigure.inverted()
    if len(axes) == 1:
        boxes = [[0.004, 0.004 * ar, 0.996, 1 - 0.004 * ar]]
    else:
        full = [ax.get_tightbbox(r).transformed(inv) for ax in axes]
        core = [ax.get_tightbbox(r, bbox_extra_artists=[]).transformed(inv) for ax in axes]
        boxes = [[b.x0 - pad, b.y0 - pad * ar, b.x1 + pad, b.y1 + pad * ar] for b in full]
        order = sorted(range(len(axes)), key=lambda i: -core[i].y1)
        rows = []
        for i in order:
            for row in rows:
                if min(core[i].y1, core[row[0]].y1) > max(core[i].y0, core[row[0]].y0):
                    row.append(i)
                    break
            else:
                rows.append([i])
        for row in rows:
            y0 = min(boxes[i][1] for i in row)
            y1 = max(boxes[i][3] for i in row)
            row.sort(key=lambda i: core[i].x0)
            for i in row:
                boxes[i][1], boxes[i][3] = y0, y1
            for a, b in zip(row[:-1], row[1:]):
                if boxes[a][2] + gap > boxes[b][0]:
                    mid = (core[a].x1 + core[b].x0) / 2
                    boxes[a][2], boxes[b][0] = mid - gap / 2, mid + gap / 2
        if len(rows) > 1 and all(len(rw) == 1 for rw in rows):
            x0c, x1c = min(bx[0] for bx in boxes), max(bx[2] for bx in boxes)
            for bx in boxes:
                bx[0], bx[2] = x0c, x1c
        for bx in boxes:
            bx[0], bx[1] = max(bx[0], 0.004), max(bx[1], 0.004 * ar)
            bx[2], bx[3] = min(bx[2], 0.996), min(bx[3], 1 - 0.004 * ar)
    for k, (ax, (x0, y0, x1, y1)) in enumerate(zip(axes, boxes)):
        fc, ec = tints[k % len(tints)]
        fig.add_artist(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, transform=fig.transFigure,
                                      boxstyle='round,pad=0,rounding_size=0.012', mutation_aspect=ar, fc=fc,
                                      ec=ec, lw=0.6, zorder=-10))
        ax.set_facecolor('none')
        lt = ax._left_title
        msg = getattr(ax, 'msg', None)
        if len(lt.get_text().strip()) == 1:
            fig.text(x0 + 0.010, y1 - 0.010 * ar, lt.get_text(), fontsize=9, fontweight='bold', ha='left',
                     va='top', color=INK)
            lt.set_text('')
            if msg:
                fig.text(x0 + 0.034, y1 - 0.0115 * ar, msg, fontsize=8, fontweight='bold', ha='left', va='top',
                         color=INK)
        elif msg:
            fig.text(x0 + 0.010, y1 - 0.0115 * ar, msg, fontsize=8, fontweight='bold', ha='left', va='top',
                     color=INK)
    fig.patch.set_facecolor('white')
    return boxes


def check_text(fig, name):
    """Every visible text artist must be >= MIN_PT."""
    small = []
    for t in fig.findobj(Text):
        if t.get_visible() and t.get_text().strip() and t.get_fontsize() < MIN_PT - 1e-6:
            small.append((t.get_text()[:30], t.get_fontsize()))
    assert not small, (name, small[:10])


def save(fig, name, out=OUT):
    """PDF (vector, TrueType fonts embedded) + PNG preview (300 dpi) + TIFF 600 dpi LZW."""
    w, h = fig.get_size_inches()
    assert w <= MAX_IN + 1e-6 and h <= MAX_IN + 1e-6, (name, w, h)
    check_text(fig, name)
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f'{name}.pdf')
    fig.savefig(out / f'{name}.png', dpi=300)
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=600)
    buf.seek(0)
    Image.open(buf).convert('RGB').save(out / f'{name}.tif', compression='tiff_lzw', dpi=(600, 600))
    plt.close(fig)
    return w, h


def draw_box(fig, x0, y0, x1, y1, tint=0, letter=None, msg=None, sub=None):
    """A tinted panel box at explicit figure coordinates, with letter, bold message title and a grey subtitle."""
    W, H = fig.get_size_inches()
    ar = W / H
    if PLAIN:
        x = x0 + 0.006
        if letter:
            fig.text(x, y1 - 0.008 * ar, letter, fontsize=9, fontweight='bold', ha='left', va='top', color=INK)
            x += 0.024
        if sub:
            fig.text(x, y1 - 0.0095 * ar, sub, fontsize=7, ha='left', va='top', color=MID)
        for ax in fig.axes:
            ax.set_facecolor('none')
        fig.patch.set_facecolor('white')
        return
    fc, ec = TINTS[tint % len(TINTS)]
    fig.add_artist(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, transform=fig.transFigure,
                                  boxstyle='round,pad=0,rounding_size=0.012', mutation_aspect=ar, fc=fc, ec=ec,
                                  lw=0.6, zorder=-10))
    x = x0 + 0.010
    if letter:
        fig.text(x, y1 - 0.010 * ar, letter, fontsize=9, fontweight='bold', ha='left', va='top', color=INK)
        x += 0.024
    if msg:
        fig.text(x, y1 - 0.0115 * ar, msg, fontsize=8, fontweight='bold', ha='left', va='top', color=INK)
    if sub:
        fig.text(x, y1 - 0.0115 * ar - 11.5 / 72 / H, sub, fontsize=7, ha='left', va='top', color=MID)
    for ax in fig.axes:
        ax.set_facecolor('none')
    fig.patch.set_facecolor('white')
