# EXPT_1 figure style = Davis-lab skill (scientific-figures-illustrator; copy of its figstyle.py / check_figure.py here).
# PI 2026-12-02: all figures in this style, with short plain labels. Use: exec(open(f'{E}/figs/lib/sfi.py').read())
# Local differences from the skill (no Illustrator / Myriad Pro on this workstation):
#   - pages are assembled in matplotlib at final size (vector text and lines; rasters embedded unresampled);
#   - PDF/PNG text uses Liberation Sans (Arial metrics) as a stand-in; the SVG keeps font-family "Myriad Pro" so it
#     renders in the house font when opened in Illustrator.
# Outputs per figure: <base>.pdf/.svg/_preview.png (600 dpi, transparent) and the white-outline twin <base>_white.*.
import os, re
import numpy as np
# sfi.py is exec'd INTO the caller's namespace, so an unconditional assignment here overwrites the
# figure script's own E. It was pointing at EXPT_1's tree, which would have silently drawn EXPT_2's
# figures from EXPT_1's data. Only set a default when the caller has not already chosen one.
if 'E' not in globals():
    E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
exec(open(f'{E}/figs/lib/figstyle.py', encoding='utf-8').read())
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in ('LiberationSans-Regular', 'LiberationSans-Bold', 'LiberationSans-Italic'):
    font_manager.fontManager.addfont(f'/usr/share/fonts/truetype/liberation/{f}.ttf')
_apply = apply_style
def apply_style():
    global FONT
    _apply(font_dirs=['/usr/share/fonts/opentype/myriad'])   # no Myriad here: figstyle warns and falls back
    FONT = 'Liberation Sans'
    matplotlib.rcParams.update({'font.sans-serif': ['Liberation Sans'], 'mathtext.default': 'regular',
                                'lines.solid_capstyle': 'round', 'lines.solid_joinstyle': 'round'})

INK = PALETTE['ink']
# EXPT_2 palette (PI 2026-12-04): parula-inspired, CMYK primaries, yellows replaced by orange.
# Deliberately DIFFERENT from EXPT_1's teal/ochre/purple so EXPT_2 figures are recognisable at a glance.
#   indigo -> magenta -> orange runs monotonically in lightness (L* ~ 27 / 48 / 63), so the three arms stay
#   distinguishable in greyscale print and under deuteranopia/protanopia as well as in colour.
# Published = grey (context), as in EXPT_1.
#
# COMPARISON FIGURES (EXPT_1 vs EXPT_2, eval_rep1/compare/): the PI's 2026-12-04 decision inverts EXPT_1's
# encoding -- the PALETTE carries the experiment (EXPT_1 = EXPT_1_ARM below, EXPT_2 = ARM), and the arm is held
# constant by panel order and position, not by hue. State this in every comparison key.
#   arm3 is vermillion, not the obvious parula orange (#EF7215): that sits 0.7 L* and 5 deg hue from EXPT_1's
#   ochre arm2 (#D67F29) and the two were indistinguishable side by side in a comparison panel. Vermillion
#   clears it by 7.9 L* / 15 deg. published grey is light (#ADADAD), not mid: a mid grey (#6E6E6E) had
#   EXACTLY the same L* as the magenta arm2 and the two merged in greyscale print.
ARM = {'arm1': '#3B6078', 'arm2': '#9C3357', 'arm3': '#E6480E', 'published': '#ADADAD'}
ARM_WHITE = {'arm1': '#6D96B0', 'arm2': '#C9708F', 'arm3': '#EE9270', 'published': '#D4D4D4'}   # lighter, for dark slides
# EXPT_1's palette, kept verbatim for the comparison figures only (source: EXPT_1 figs/lib/sfi.py, PI 2026-12-02).
EXPT1_ARM = {'arm1': '#4EB8BF', 'arm2': '#D67F29', 'arm3': '#9966AA', 'published': '#808080'}
EXPT1_ARM_WHITE = {'arm1': '#88D4D9', 'arm2': '#E8A867', 'arm3': '#C9AAD6', 'published': '#BFBFBF'}
NAME = {'arm1': 'arm 1', 'arm2': 'arm 2', 'arm3': 'arm 3', 'published': 'published'}
# Structure colours (ChimeraX): receptor sage, peptide maroon (the subject), G protein and scFv16 greys (context).
CHAIN = {'R': '#B3DDC6', 'A': '#8A2156', 'B': '#D0D0D0', 'C': '#BDBDBD', 'D': '#A8A8A8', 'E': '#E3E3E3'}

def panel_letter(fig, x_mm, y_mm, letter, H_mm):
    """Bold capital 10 pt letter; (x_mm, y_mm) = top-left in page mm (origin top-left)."""
    fig.text(x_mm / fig.get_figwidth() / 25.4, 1 - y_mm / H_mm, letter, fontsize=FS['panel'], fontweight='bold',
             ha='left', va='top', color=INK)

def ax_mm(fig, x, y, w, h, H, **kw):
    """Axes at page mm (origin top-left), W from the figure."""
    W = fig.get_figwidth() * 25.4
    return fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H], **kw)

def text_mm(fig, x, y, s, H, size=None, **kw):
    W = fig.get_figwidth() * 25.4
    kw.setdefault('color', INK)
    return fig.text(x / W, 1 - y / H, s, fontsize=size or FS['label'], **kw)

def image_mm(fig, png, x, y, w, h, H):
    """Place a PNG panel at page mm, embedded at native resolution (interpolation 'none' => not resampled in PDF)."""
    img = plt.imread(png); a = ax_mm(fig, x, y, w, h, H); a.imshow(img, interpolation='none', aspect='auto'); a.axis('off')
    return a

def _svg_font(path):
    s = open(path).read()
    s = re.sub(r"font-family:\s*'?[^;'\"]*'?\s*;?", "font-family: 'Myriad Pro', 'MyriadPro-Regular', sans-serif; ", s)
    s = re.sub(r'font-family="[^"]*"', 'font-family="Myriad Pro, MyriadPro-Regular, sans-serif"', s)
    open(path, 'w').write(s)

def save_fig(fig, base, white_map=None):
    """base (no extension) -> .pdf, .svg, _preview.png and the _white twin (dark neutrals -> white; palette colours in
    white_map {old_hex: new_hex} replaced by lighter tints so they read on dark slides)."""
    os.makedirs(os.path.dirname(base), exist_ok=True)
    for sfx, prep in (('', None), ('_white', 'w')):
        if prep:
            whiten(fig)
            if white_map: _recolour(fig, white_map)
        fig.savefig(base + sfx + '.pdf', transparent=True)
        fig.savefig(base + sfx + '.svg', transparent=True); _svg_font(base + sfx + '.svg')
        fig.savefig(base + sfx + '_preview.png', transparent=True, dpi=600)
    plt.close(fig)

def _recolour(fig, cmap):
    from matplotlib.colors import to_hex, to_rgba
    from matplotlib.text import Text
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.collections import Collection
    cm = {k.lower(): v for k, v in cmap.items()}
    def sw(c):
        try: h = to_hex(c).lower()
        except Exception: return None
        return cm.get(h)
    for o in fig.findobj():
        if isinstance(o, Text):
            n = sw(o.get_color()); n and o.set_color(n)
        elif isinstance(o, Line2D):
            for g, s in ((o.get_color, o.set_color), (o.get_markerfacecolor, o.set_markerfacecolor), (o.get_markeredgecolor, o.set_markeredgecolor)):
                n = sw(g()); n and s(n)
        elif isinstance(o, Patch):
            for g, s in ((o.get_facecolor, o.set_facecolor), (o.get_edgecolor, o.set_edgecolor)):
                n = sw(g()); n and s(n)
        elif isinstance(o, Collection):
            for g, s in ((o.get_facecolors, o.set_facecolors), (o.get_edgecolors, o.set_edgecolors)):
                cs = np.array(g(), float)
                if len(cs):
                    for i, c in enumerate(cs):
                        n = sw(c)
                        if n: cs[i, :3] = to_rgba(n)[:3]
                    s(cs)

WHITE_MAP = {ARM[k]: ARM_WHITE[k] for k in ARM}

# PI 2026-12-03: x and y axes meet at the origin in every plot -> spines not offset (the skill's figstyle offsets by 2 pt).
_despine_skill = despine
def despine(ax, keep=("left", "bottom"), offset_pt=0):
    _despine_skill(ax, keep=keep, offset_pt=offset_pt)
