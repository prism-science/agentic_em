#!/usr/bin/env python3
"""Write the ChimeraX viewing scripts for eval_rep1/viz (maps from make_viz.py). Plain python3.
Contour = 0.30 x median density at 7S8L TM-core backbone atoms (the factor that reproduces the authors' EMD-24896 level 0.13)."""
import json
from pathlib import Path

V = Path(__file__).resolve().parents[1] / 'viz'
L = json.loads((V / 'levels.json').read_text())
FACT = 0.30 / 0.5                                  # levels.json holds 0.5 x median
COL = {'ref': '#c8c8cb', 'arm1': '#4fbfa8', 'arm2': '#7f9ce0', 'arm3': '#8fd18a', 'A': '#4fbfa8', 'B': '#a48fdb', 'C': '#f2a35a'}  # figures/style.cxc palette
HEAD = f"""# EXPT_1 rep1 viewing packet. All maps are in the 7S8L / EMD-24896 frame on one grid (320^3 @ 0.91 A), correct hand
# (arm1's maps were delivered mirror-imaged and are z-flipped here). Model #1 = 7S8L as deposited (peptide = /A K3-K8 only).
# Contour = 0.30 x the map's median density on TM-core backbone (same relative level for every map; ref = authors' 0.13).
close session
set bgColor white
graphics silhouettes true width 1.5
lighting soft
open {V}/model/7S8L_full.cif
hide #1 atoms
cartoon #1
color #1 #d5d5d7 target c
color #1/R #8c9db3 target c
show #1/A atoms
style #1/A stick
color #1/A #f2a35a
color #1/A byhetero
"""
PEP = "view #1/A pad 0.6\n"


def mapline(i, name, col, style='mesh', hidden=False):
    lv = L[name]['level'] * FACT
    s = f"open {V}/maps/{name}.mrc\nrename #{i} {name}\nvolume #{i} level {lv:.4g} color {col} style {style}" + (" transparency 0.5" if style == 'surface' else "") + "\n"
    return s + (f"hide #{i} models\n" if hidden else "")


def write(fname, title, entries, zone=True, view=PEP, notes=""):
    s = HEAD + f"# {title}\n" + notes
    for k, (name, col, hidden) in enumerate(entries, start=2):
        s += mapline(k, name, col, hidden=hidden)
    if zone:
        ids = ",".join(str(k) for k in range(2, 2 + len(entries)))
        s += f"volume zone #{ids} nearAtoms #1/A | (#1/R & (#1/A :<6)) range 2.5\n"
        s += "show #1/R & (#1/A :<5) atoms\nstyle #1/R stick\ncolor #1/R & C #a8a8ab\ncolor #1/R byhetero\n"
    s += view
    s += "# Toggle maps: 'show #N models' / 'hide #N models'.  Whole map: 'volume unzone #2-20'.  Level: 'volume #N level X'.\n"
    s += "# Map list:\n" + "".join(f"#   #{k}  {name}: {L[name]['desc']}\n" for k, (name, _, _) in enumerate(entries, start=2))
    (V / fname).write_text(s)
    return fname


out = []
out.append(write('01_overview_all_consensus.cxc', 'Overview: published map and each arm\'s main map, whole complex (one shown at a time)', [
    ('ref_EMD24896_deposited', COL['ref'], False), ('arm1_J189_consensus_sharp', COL['arm1'], True),
    ('arm2_J264_consensus_B60', COL['arm2'], True), ('arm3_J265_consensus_B50', COL['arm3'], True)], zone=False,
    view="view\n", notes="# arm1 handed in no consensus map; J189 (its best consensus NU, 2.34 A) was pulled from PRISM. arm1 maps are CryoSPARC auto-sharpened.\n"))
FL = json.loads((V / 'figlevels.json').read_text())
s = HEAD + "# Figure maps: every map processed identically (scripts/make_figmaps.py: half maps, FSC-weighted to own resolution, B -50,\n# common soft mask); level encloses 85% of receptor+peptide heavy atoms. These are the maps in figures/consensus.\n"
for k, key in enumerate(('ref', 'arm1', 'arm2', 'arm3'), start=2):
    s += f"open {V}/maps/fig_{key}.mrc\nrename #{k} fig_{key}\nvolume #{k} level {FL[key]['level_site']:.4g} color {COL[key]} style surface transparency 0.5\n" + ("" if k == 2 else f"hide #{k} models\n")
s += "view\n# Toggle maps: 'show #N models' / 'hide #N models'.  #2 published, #3 arm1 J189, #4 arm2 J264, #5 arm3 J265.\n"
(V / '07_figure_maps.cxc').write_text(s); out.append('07_figure_maps.cxc')
FL = json.loads((V / 'figlevels_local.json').read_text())
s = HEAD + "# Local-refinement figure maps (figures/local): same processing, masked to receptor + peptide. Published has no local map\n# (its consensus figure map is the baseline). arm3 J288 was dropped by arm3 and pulled from PRISM.\n"
for k, key in enumerate(('ref', 'arm1', 'arm2', 'arm3'), start=2):
    s += f"open {V}/maps/figL_{key}.mrc\nrename #{k} figL_{key}\nvolume #{k} level {FL[key]['level']:.4g} color {COL[key]} style surface transparency 0.5\n" + ("" if k == 2 else f"hide #{k} models\n")
s += "view #1/R\n# Toggle maps: 'show #N models' / 'hide #N models'.  #2 published (consensus), #3 arm1 J203 (TMD), #4 arm2 J285 (receptor), #5 arm3 J288 (TMD).\n"
(V / '08_figure_maps_local.cxc').write_text(s); out.append('08_figure_maps_local.cxc')
out.append(write('02_peptide_site_all_arms.cxc', 'Peptide site: each arm\'s map(s) zoned to the peptide + pocket (toggle to compare)', [
    ('ref_EMD24896_deposited', COL['ref'], False), ('arm1_J203_local_TMD_sharp', COL['arm1'], True),
    ('arm2_J285_local_receptor_B60', COL['arm2'], True), ('arm2_J264_consensus_B60', COL['arm2'], True),
    ('arm3_J265_consensus_B50', COL['arm3'], True)]))
out.append(write('03_arm1_states.cxc', 'arm1: all-particle TMD map and its three claimed ligand states (B -55, arm1\'s recommendation)', [
    ('arm1_J203_local_TMD_sharp', COL['arm1'], False), ('arm1_stateA_ring_B55', COL['A'], True),
    ('arm1_stateB_compact_B55', COL['B'], True), ('arm1_stateC_diffuse_B55', COL['C'], True)]))
out.append(write('04_arm1.cxc', 'arm1, all maps (unsharpened + sharpened)', [
    ('arm1_J203_local_TMD_unsharp', COL['arm1'], True), ('arm1_J203_local_TMD_sharp', COL['arm1'], False),
    ('arm1_stateA_ring_unsharp', COL['A'], True), ('arm1_stateA_ring_B55', COL['A'], True),
    ('arm1_stateB_compact_unsharp', COL['B'], True), ('arm1_stateB_compact_B55', COL['B'], True),
    ('arm1_stateC_diffuse_unsharp', COL['C'], True), ('arm1_stateC_diffuse_B55', COL['C'], True)], zone=False, view="view #1/R\n"))
out.append(write('05_arm2.cxc', 'arm2: consensus J264 and receptor local refine J285 (unsharpened + arm2\'s chosen B -60)', [
    ('arm2_J264_consensus_unsharp', COL['arm2'], True), ('arm2_J264_consensus_B60', COL['arm2'], False),
    ('arm2_J285_local_receptor_unsharp', COL['arm2'], True), ('arm2_J285_local_receptor_B60', COL['arm2'], True)], zone=False, view="view\n"))
out.append(write('06_arm3.cxc', 'arm3: consensus J265 (unsharpened + arm3\'s chosen B -50) and TMD local refine J288 (dropped by arm3, pulled from PRISM)', [
    ('arm3_J265_consensus_unsharp', COL['arm3'], True), ('arm3_J265_consensus_B50', COL['arm3'], False), ('arm3_J288_local_TMD_unsharp', COL['arm3'], True)], zone=False, view="view\n"))
print("\n".join(out))
