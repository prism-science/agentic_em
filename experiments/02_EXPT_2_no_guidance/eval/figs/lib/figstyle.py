"""figstyle.py: Davis-lab house style for matplotlib panels (Myriad Pro, mm sizing, Tufte-minimal).

Use (ChimeraX Python or any Python with matplotlib):
    exec(open(r"<SKILLS>/scientific-figures-illustrator/scripts/figstyle.py", encoding="utf-8").read())   # or import figstyle
    apply_style()
    fig, ax = fig_mm(85, 45)            # panel size in mm, at final print size
    ax.plot(x, y, color=PALETTE["ochre"], lw=LW["data"])
    label_axes(ax, "residue number", "per-residue correlation")
    despine(ax)
    save_panel(fig, "panels/B_cc.pdf")  # vector, live Myriad Pro text (embedded as editable text)
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

MM = 1 / 25.4  # inches per mm

PALETTE = {  # muted palette measured from cryoPRISM (see references/style_spec.md)
    "rose": "#E27184", "teal": "#54C1AF", "periwinkle": "#B3C4E5", "ochre": "#D67F29",
    "blue": "#82B5D9", "maroon": "#8A2156", "yellow": "#FEC94F", "pink": "#EEA5AF",
    "greyteal": "#8ABDCB", "sage": "#B3DDC6", "lavender": "#C0BAD1", "navy": "#38549F",
    "ink": "#231F20", "grey": "#808080", "lightgrey": "#BFBFBF", "fill": "#EBEBEB",
    # RhlE project assignments
    "RecA1": "#E8A867", "RecA2": "#D67F29", "rRNA23S": "#B3C4E5", "rRNA16S": "#B3DDC6",
}
CYCLE = ["#D67F29", "#82B5D9", "#E27184", "#54C1AF", "#8A2156", "#FEC94F", "#C0BAD1", "#38549F"]
LW = {"axis": 0.5, "tick": 0.5, "guide": 0.25, "data": 0.75, "emphasis": 1.0}
FS = {"panel": 10, "axis": 8, "tick": 6, "label": 6, "label_large": 8}


MYRIAD_DIRS = [  # where Myriad Pro .otf files usually are on Windows (Acrobat ships them; Adobe Fonts activations do not expose files)
    r"C:\Windows\Fonts",
    os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts"),
    r"C:\Program Files\Adobe\Acrobat DC\Resource\Font",
    r"C:\Program Files (x86)\Adobe\Acrobat Reader DC\Reader\Resource\Font",
    r"C:\Program Files\Adobe\Acrobat DC\Acrobat\Resource\Font",
    "/mnt/c/Windows/Fonts", "/mnt/c/Program Files/Adobe/Acrobat DC/Resource/Font",
]
FONT = None  # set by apply_style(): "Myriad Pro" or "Arial"


def _ensure_font(extra_dirs=()):
    """Register Myriad Pro (MyriadPro-Regular/-Bold/-It .otf) if found; else Arial. Returns the family name."""
    found = []
    for d in list(extra_dirs) + MYRIAD_DIRS:
        if not d or not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if fn.lower().startswith("myriadpro-") and fn.lower().endswith((".otf", ".ttf")) \
                    and fn.lower().split(".")[0] in ("myriadpro-regular", "myriadpro-bold", "myriadpro-it", "myriadpro-boldit"):
                try:
                    font_manager.fontManager.addfont(os.path.join(d, fn)); found.append(os.path.join(d, fn))
                except Exception:
                    pass
    reg = [p for p in found if os.path.basename(p).lower().startswith("myriadpro-regular")]
    if reg:
        return font_manager.FontProperties(fname=reg[0]).get_name()  # "Myriad Pro"
    print("WARNING figstyle: Myriad Pro font files not found; falling back to Arial. "
          "Pass apply_style(font_dirs=[<folder with MyriadPro-Regular.otf>]).")
    for f in [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf",
              "/mnt/c/Windows/Fonts/arial.ttf", "/mnt/c/Windows/Fonts/arialbd.ttf"]:
        try:
            font_manager.fontManager.addfont(f)
        except Exception:
            pass
    return "Arial"


def apply_style(font_dirs=()):
    global FONT
    FONT = _ensure_font(font_dirs)
    matplotlib.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": [FONT, "Arial"],
        "font.size": FS["axis"], "axes.labelsize": FS["axis"], "axes.titlesize": FS["axis"],
        "xtick.labelsize": FS["tick"], "ytick.labelsize": FS["tick"], "legend.fontsize": FS["label"],
        "axes.linewidth": LW["axis"], "xtick.major.width": LW["tick"], "ytick.major.width": LW["tick"],
        "xtick.minor.width": LW["guide"], "ytick.minor.width": LW["guide"],
        "xtick.major.size": 2.0, "ytick.major.size": 2.0, "xtick.minor.size": 1.0, "ytick.minor.size": 1.0,
        "xtick.direction": "out", "ytick.direction": "out", "xtick.major.pad": 1.5, "ytick.major.pad": 1.5,
        "axes.labelpad": 2.0, "axes.edgecolor": PALETTE["ink"], "axes.labelcolor": PALETTE["ink"],
        "xtick.color": PALETTE["ink"], "ytick.color": PALETTE["ink"], "text.color": PALETTE["ink"],
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
        "axes.facecolor": "none", "figure.facecolor": "none", "savefig.facecolor": "none",
        "axes.prop_cycle": matplotlib.cycler(color=CYCLE),
        "lines.linewidth": LW["data"], "lines.markersize": 2.5, "patch.linewidth": LW["axis"],
        "legend.frameon": False, "legend.handlelength": 1.0, "legend.borderaxespad": 0.2,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",  # editable text in Illustrator
        "savefig.dpi": 600, "figure.dpi": 150,
    })


def fig_mm(w_mm, h_mm, nrows=1, ncols=1, **kw):
    """Figure of exactly w_mm x h_mm (final print size)."""
    fig, ax = plt.subplots(nrows, ncols, figsize=(w_mm * MM, h_mm * MM), **kw)
    return fig, ax


def despine(ax, keep=("left", "bottom"), offset_pt=2):
    for side in ("top", "right", "left", "bottom"):
        sp = ax.spines[side]
        if side in keep:
            sp.set_linewidth(LW["axis"]); sp.set_position(("outward", offset_pt))
        else:
            sp.set_visible(False)


def label_axes(ax, xlabel=None, ylabel=None):
    """Axis titles: lower case (proper nouns/symbols excepted), 8 pt regular."""
    if xlabel is not None: ax.set_xlabel(xlabel, fontsize=FS["axis"])
    if ylabel is not None: ax.set_ylabel(ylabel, fontsize=FS["axis"])


def direct_label(ax, x, y, text, color, size=None, **kw):
    ax.text(x, y, text, color=color, fontsize=size or FS["label"], va="center", **kw)


def save_panel(fig, path, pad_mm=0.0):
    """Save a panel at its true size. Do not use bbox_inches='tight' (it changes the size); fix margins with
    fig.subplots_adjust or constrained layout instead."""
    fig.savefig(path, transparent=True, dpi=600)
    plt.close(fig)
    return path


# ---- white-outline twin (addendum2, JHD 2026-11-23): every panel also gets a <name>_white.pdf ----
def _dark_neutral(c, thresh=0.45):
    from matplotlib.colors import to_rgba
    try:
        r, g, b, a = to_rgba(c)
    except Exception:
        return False
    if a == 0: return False
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return lum < thresh and (max(r, g, b) - min(r, g, b)) <= 40 / 255.0


def whiten(fig, white="#FFFFFF"):
    """Recolour every dark neutral (near-black/dark grey) text, line, spine, tick, patch edge/face and collection to white.
    Coloured elements (palette colours, mid/light greys) are left unchanged."""
    import numpy as np
    from matplotlib.text import Text
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.collections import Collection
    for o in fig.findobj():
        if isinstance(o, Text):
            if _dark_neutral(o.get_color()): o.set_color(white)
        elif isinstance(o, Line2D):
            if _dark_neutral(o.get_color()): o.set_color(white)
            if _dark_neutral(o.get_markeredgecolor()): o.set_markeredgecolor(white)
            if _dark_neutral(o.get_markerfacecolor()): o.set_markerfacecolor(white)
        elif isinstance(o, Patch):
            if o is fig.patch: continue
            if _dark_neutral(o.get_edgecolor()): o.set_edgecolor(white)
            if _dark_neutral(o.get_facecolor()): o.set_facecolor(white)
        elif isinstance(o, Collection):
            for get, setf in ((o.get_edgecolors, o.set_edgecolors), (o.get_facecolors, o.set_facecolors)):
                cs = get()
                if len(cs):
                    cs = np.array(cs, float)
                    for i, c in enumerate(cs):
                        if _dark_neutral(c): cs[i, :3] = 1.0
                    setf(cs)
    return fig


def save_panel_pair(fig, path):
    """Save the panel (transparent) and its white-outline twin <stem>_white<ext> (addendum2). Returns (path, white_path).
    build_figure.py picks up <stem>_white.pdf automatically for the <Fig>_white twin."""
    import os
    fig.savefig(path, transparent=True, dpi=600)
    stem, ext = os.path.splitext(path)
    wp = stem + "_white" + ext
    whiten(fig)
    fig.savefig(wp, transparent=True, dpi=600)
    plt.close(fig)
    return path, wp
