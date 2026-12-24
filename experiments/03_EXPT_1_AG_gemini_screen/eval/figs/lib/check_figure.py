"""check_figure.py: audit a figure PDF against the house style. Runs in any Python with pymupdf
(e.g. ChimeraX's Python after `pip install pymupdf` at the ChimeraX command line).

    <PYTHON_WITH_PYMUPDF> <SKILLS>/scientific-figures-illustrator/scripts/check_figure.py <PROJECT>/figures/Fig1/Fig1.pdf
        [--min-dpi 1190] [--white] [--allow-font Symbol]

Checks: page width 90/180 mm, height <= 200 mm; Myriad Pro only (house font from 2026-11-27; --allow-font NAME
permits another font, e.g. for a symbol Myriad renders differently, and may be repeated); no text < 6 pt; strokes <= 1 pt; every raster
>= --min-dpi at its placed size (default 1190: JHD's addendum2 rule of >= 1200 dpi; use --min-dpi 590 only for
figures built before 2026-11-23); no filled shape covering the page (transparent artboard).
White-outline twin (<name>_white.pdf, or --white): flags any dark neutral text or stroke (should be white).
"""
import sys, collections
import pymupdf as fitz

args = sys.argv[1:]
_skip = {args[i + 1] for i, a in enumerate(args) if a in ("--allow-font", "--min-dpi") and i + 1 < len(args)}
path = [a for a in args if not a.startswith("--") and a not in _skip][0]
min_dpi = 1190.0
if "--min-dpi" in args: min_dpi = float(args[args.index("--min-dpi") + 1])
white = "--white" in args or path.lower().endswith("_white.pdf")

ALLOWED_FONTS = ("MyriadPro", "Myriad Pro", "MyriadPro-Regular", "MyriadPro-Bold", "MyriadPro-It", "MyriadPro-BoldIt")
for _i, _a in enumerate(args):
    if _a == "--allow-font" and _i + 1 < len(args): ALLOWED_FONTS += (args[_i + 1],)
doc = fitz.open(path)
page = doc[0]
w_mm, h_mm = page.rect.width / 72 * 25.4, page.rect.height / 72 * 25.4
problems = []
print("page: %.1f x %.1f mm%s" % (w_mm, h_mm, "  [white-outline twin]" if white else ""))
if not (abs(w_mm - 90) < 0.6 or abs(w_mm - 180) < 0.6): problems.append("width %.1f mm is not 90 or 180" % w_mm)
if h_mm > 200.5: problems.append("height %.1f mm exceeds 200" % h_mm)


def dark_neutral(rgb):
    r, g, b = rgb
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return lum < 0.45 and (max(rgb) - min(rgb)) <= 40 / 255.0


sizes = collections.Counter(); bad_fonts = collections.Counter(); small = []; dark_text = []
for b in page.get_text("dict")["blocks"]:
    for l in b.get("lines", []):
        for s in l["spans"]:
            if not s["text"].strip(): continue
            f = s["font"].split("+")[-1]; sz = round(s["size"], 1)
            sizes[(f, sz)] += len(s["text"])
            if not any(f.startswith(a) for a in ALLOWED_FONTS): bad_fonts[f] += len(s["text"])
            if sz < 5.95: small.append((s["text"][:20], sz))
            c = s.get("color", 0); rgb = (((c >> 16) & 255) / 255.0, ((c >> 8) & 255) / 255.0, (c & 255) / 255.0)
            if white and dark_neutral(rgb): dark_text.append(s["text"][:16])
print("text (font, size): chars ->", sizes.most_common(12))
if bad_fonts: problems.append("non-Myriad fonts: %s" % dict(bad_fonts))
if small: problems.append("text under 6 pt: %s" % small[:8])
if dark_text: problems.append("white twin has dark text: %s" % dark_text[:10])
widths = collections.Counter(); dark_strokes = 0; page_fill = False
pa = page.rect.width * page.rect.height
for d in page.get_drawings():
    w = d.get("width")
    if w: widths[round(w, 2)] += 1
    if white and d.get("color") and w and dark_neutral(d["color"]): dark_strokes += 1
    if d.get("fill") and d["rect"].width * d["rect"].height > 0.9 * pa: page_fill = True
print("stroke widths (pt): ->", widths.most_common(10))
thick = [w for w in widths if w > 1.05]
if thick: problems.append("strokes over 1 pt: %s" % thick)
if dark_strokes: problems.append("white twin has %d dark strokes" % dark_strokes)
if page_fill: problems.append("a filled shape covers the page (artboard should be transparent)")
imgs = page.get_image_info(xrefs=True)
for im in imgs:
    bw_in = (im["bbox"][2] - im["bbox"][0]) / 72.0
    if bw_in > 0 and im.get("width"):
        dpi = im["width"] / bw_in
        print("raster %dx%d px placed %.1f mm wide -> %.0f dpi" % (im["width"], im["height"], bw_in * 25.4, dpi))
        if dpi < min_dpi: problems.append("raster below %.0f dpi (%.0f)" % (min_dpi, dpi))
print("RESULT:", "PASS" if not problems else "FAIL")
for p in problems: print("  -", p)
