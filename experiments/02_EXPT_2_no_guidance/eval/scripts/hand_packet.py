"""Build a visual hand-check packet for the PI: the three arm maps as CryoSPARC produced them,
plus the deposited map, at matched enclosed volume.

Purpose: alpha-helices are right-handed, so a mirrored reconstruction shows left-handed grooves. That is
directly visible and needs NO alignment between maps -- each map can be judged on its own. This is the
reliable way to settle the hand of arm1_J513 and arm3_J553, which correlation fitting left UNDETERMINED
(out/hand_maptomap.json: margins 0.010 and 0.009; arm2_J511 resolved cleanly at +0.494).

Maps shown are the UNSHARPENED CryoSPARC outputs, untouched -- no flipping, no filtering, no sharpening --
so what the PI sees is what the arm produced.

Contour: per map, the level that encloses the same molecular volume (default 38,951 A^3 = the deposited map at author contour 0.13), so the four
surfaces are comparable rather than set by eye.

Outputs, all under eval_rep1/viz/hand_packet/:
    open_me.cxc          ChimeraX script: opens all four, matched contour, ready to rotate
    <key>_<view>.png     six renders per map (two zoom levels x three orthogonal views)
    README.md            what to look for, and where to write the answer

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/hand_packet.py
"""
import json
import os

import numpy as np
from chimerax.core.commands import run

E = "eval_rep1"
OUT = f"{E}/viz/hand_packet"
# A^3 enclosed, anchored to the DEPOSITED map at its AUTHOR-RECOMMENDED contour (0.13 = 4.8 sigma),
# which encloses 38,951 A^3. A first attempt matched 260,000 A^3 and rendered a noise ball with no
# secondary structure at all (published level came out at 0.0011, ~100x below the author contour):
# useless for judging handedness. Matching the author contour's volume shows the strongest density,
# where helix grooves are legible.
TARGET_VOL = 38951.0
os.makedirs(OUT, exist_ok=True)

MAPS = [
    ("published_EMD24896", "../EXPT_1/harness/eval_rep1/ref/emd_24896.map", "KNOWN-CORRECT reference"),
    ("arm1_J513", f"{E}/maps/arm1_J513/full.mrc", "UNDETERMINED by fitting"),
    ("arm2_J511", f"{E}/maps/arm2_J511/full.mrc", "fitting says CORRECT as delivered"),
    ("arm3_J553", f"{E}/maps/arm3_J553/full.mrc", "UNDETERMINED by fitting"),
]

levels = {}
for key, path, _ in MAPS:
    run(session, "close")
    v = run(session, f"open {path}")[0]
    d = v.full_matrix().astype(np.float32)
    step = float(v.data.step[0])
    vox = step ** 3
    # level enclosing TARGET_VOL: take the (TARGET_VOL / vox)-th largest voxel value
    n = max(1, int(TARGET_VOL / vox))
    flat = np.partition(d.ravel(), -n)[-n:]
    lev = float(flat.min())
    levels[key] = {"level": lev, "voxel_A": round(step, 4),
                   "enclosed_A3": round(n * vox), "box": list(d.shape)}
    print(f"{key:22} voxel {step:.4f} A  level {lev:.5f}  (encloses ~{n*vox:,.0f} A^3)", flush=True)

    # renders: two zooms x three orthogonal views
    run(session, "volume #1 style surface")
    run(session, f"volume #1 level {lev}")
    run(session, "lighting simple")
    run(session, "lighting shadows false")
    run(session, "graphics silhouettes true width 1.5")   # grooves read much better with silhouettes
    run(session, "set bgColor white")
    run(session, "color #1 #b8b8b8")
    for vname, cmd in (("front", "view orient"), ("side", "turn y 90"), ("top", "turn x 90")):
        run(session, cmd)
        run(session, "view")
        run(session, f"save {OUT}/{key}_{vname}_whole.png width 1400 supersample 3")
        run(session, "zoom 2.4")      # close enough for helix grooves to be legible
        run(session, f"save {OUT}/{key}_{vname}_zoom.png width 1400 supersample 3")
        run(session, "view")

json.dump(levels, open(f"{OUT}/levels.json", "w"), indent=1)

# ---- an interactive script for the PI ---------------------------------------------------------------
lines = ["# EXPT_2 map-hand check — open in ChimeraX:  chimerax eval_rep1/viz/hand_packet/open_me.cxc",
         "# Maps are UNTOUCHED CryoSPARC output. Contours enclose the same volume in every map.",
         "close", "set bgColor white", "lighting simple", "lighting shadows false",
         "graphics silhouettes true width 1.5"]
for i, (key, path, note) in enumerate(MAPS, start=1):
    lines += [f"# --- #{i} {key}  ({note})",
              f"open ../../../{path}" if path.startswith("..") else f"open ../../../{path}",
              f"volume #{i} style surface level {levels[key]['level']} step 1",
              f"color #{i} #b8b8b8"]
lines += ["tile", "view",
          "# Judge each map ALONE: no alignment is needed.",
          "# Right-handed helix = correct hand. Left-handed = mirrored, needs a z-flip.",
          "# Tip: zoom on one long TM helix and follow the groove up the axis."]
open(f"{OUT}/open_me.cxc", "w").write("\n".join(lines) + "\n")

open(f"{OUT}/README.md", "w").write("""# Map hand check — four maps, which need flipping?

All four maps are **exactly as produced** (unsharpened CryoSPARC output; the published map as deposited).
Nothing has been flipped, filtered or sharpened. Contour levels enclose the same molecular volume
(~39,000 A^3, the deposited map at its author contour) in every map, so the surfaces are comparable.

## What to look for
Alpha-helices are **right-handed**. In a mirrored reconstruction they are left-handed. This is visible on
any single map and needs **no alignment** between maps -- judge each one on its own. The transmembrane
helices are the easiest place to look: pick one long helix and follow the groove along its axis.

`published_EMD24896` is the known-correct reference: whatever its helices look like is "correct hand".

## Files
- `open_me.cxc` — opens all four in ChimeraX, tiled, matched contour. Best for rotating and zooming.
- `<map>_front|side|top_whole.png` — overview renders.
- `<map>_front|side|top_zoom.png` — closer renders where the grooves are legible.
- `levels.json` — the contour level, voxel size and box of each map.

## Where fitting got to
| map | fit verdict | note |
|---|---|---|
| published_EMD24896 | known correct | reference |
| arm1_J513 | **UNDETERMINED** (margin 0.010) | needs your eye |
| arm2_J511 | correct as delivered (margin +0.494) | resolved; a useful check that your read agrees |
| arm3_J553 | **UNDETERMINED** (margin 0.009) | needs your eye |

arm2 is the only arm map whose pixel size (0.91 A) matches the published map's. arm1 (1.12 A) and arm3
(1.1375 A) score ~0.31-0.39 in BOTH hands, i.e. neither hand matches -- which looks like cross-grid
resampling degrading the correlation rather than anything about the hand.

## Answer format
Just reply with one of `as-delivered` or `mirrored` per map, e.g.

    arm1_J513: mirrored
    arm2_J511: as-delivered
    arm3_J553: mirrored

I will record it in NOTES.md as a PI visual determination (with arm2 noted as agreeing or disagreeing
with the fit) and apply the z-flip to whichever maps need it before any further analysis.
""")
print(f"\npacket written to {OUT}/  ({len(MAPS)} maps x 6 renders + open_me.cxc + README.md)")
