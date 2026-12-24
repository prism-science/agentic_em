"""EXPT_2 Section 6 — ONE definition of every region in out/section6_criteria.md §3.

Section 6 has several consumers (rigid fits, map differences, confounders, figures), some running under
ChimeraX and some under cctbx. Each defining its own selections is how two scripts end up disagreeing
about what "the ECL region" means, so they all import this instead. Nothing here reads a map: a region
is a boolean mask over 7S8L heavy atoms, and the caller projects it onto whatever grid it has.

    regions(chain_ids, res_numbers, atom_names, xyz) -> {name: bool array}

The criteria's text, and how each line is made operational:

  site                within 6 A of peptide heavy atoms                        -- as written
  pocket              site + receptor residues within 5 A of the peptide       -- as written
  tm_core             within 3 A of TM-helix backbone AND > 10 A from peptide  -- as written
  intracellular (arm1) receptor atoms within 8 A of the G-protein interface    -- G protein = B,C,D,E
  ecl (arm2)          extracellular loop atoms (+ the vestibule volume above   -- ATOM part only; the
                      them)                                                       vestibule is a volume
                                                                                  and is added by the
                                                                                  map scripts, not here
  lower_receptor(arm3_rep1) receptor atoms within 10 A of the Ga5 helix        -- Ga5 = chain B 227-246
  outer_pocket (arm3_rep3) within 6 A of peptide atoms more than +6 A along    -- membrane normal from
                      the membrane normal from the peptide centroid, plus         the TM backbone's
                      ECL atoms within 5 A of those                               principal axis
  inner_pocket (arm3_rep3) within 6 A of the REMAINING peptide atoms

TWO THINGS WERE DERIVED RATHER THAN ASSUMED, because getting either wrong silently relocates a region:

  * The Ga5 helix. Chain B atoms within 8 A of the receptor fall in four blocks -- 24, 28-34, 76-81, 104
    and 227-246. The last is the only contiguous C-terminal run, which is the a5 helix that inserts into
    the receptor core; the others are the Gaq N-terminal helix and loops packing against the membrane
    face. Ga5 is therefore B:227-246.
  * Which receptor loops are extracellular. Taken from the structure, not from convention: with the
    membrane normal defined as (peptide centroid - G-protein centroid), the signed projection of each
    loop is N-term 28-29 +24.3 A, 96-102 +16.3, 168-176 +15.8, 246-255 +21.9 (extracellular) against
    58-63 -21.2, 134-143 -24.7, 212-218 -16.6, 281-285 -14.3 (intracellular). The peptide itself sits at
    +16.5 and the G protein at -48.6. This agrees with the conventional ECL1/ECL2/ECL3 assignment, which
    is the point of checking it.

TM helix residue ranges are EXPT_1's, unchanged, so the two experiments' TM core is the same region.
"""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
ECL = [(28, 29), (96, 102), (168, 176), (246, 255)]      # extracellular: N-term, ECL1, ECL2, ECL3
GA5 = (227, 246)                                          # Ga5 helix, chain B
BACKBONE = ("N", "CA", "C", "O")
GPROT = ("B", "C", "D", "E")

# arm3 moved rep1 -> rep3 on 2026-12-08. rep1 claimed a lower-receptor flex away from the pocket;
# rep3 claims a difference in how ORDERED the outer peptide / ECL region is between two particle
# sub-populations. Different claim, different region -- see out/section6_criteria_arm3rep3.md SS5.
# "lower_receptor" stays defined: it is still the right region for rep1, and Part 3 reads it.
ARM_REGION = {"arm1": "intracellular", "arm2": "ecl", "arm3": "outer_pocket"}
# The body each arm's claimed motion is measured RELATIVE TO, in the arm's own words (§1):
#   arm1 "helix motions concentrated at the intracellular end"      -> relative to the receptor TM core
#   arm2 "lid / ECL motion over the extracellular vestibule"        -> relative to the receptor TM core
#   arm3 "flex of the lower receptor relative to the G protein"     -> relative to the G protein
# arm3's is EXPT_1 claim B's reference exactly. The criteria fix the REGION but not the reference body,
# so the fit scripts also report a common tm_core reference for every arm as a sensitivity.
#   arm3_rep3 "outer peptide/ECL more ordered in one sub-state" -> relative to the receptor TM core
#            (NOT the G protein: rep3's claim is about the pocket, and the TM core is the rigid body
#             the pocket sits on. rep1's gprotein reference belonged to rep1's lower-receptor claim.)
ARM_REFERENCE = {"arm1": "tm_core", "arm2": "tm_core", "arm3": "tm_core"}


def regions(chain_ids, res_numbers, atom_names, xyz) -> dict:
    ch = np.asarray(chain_ids)
    rn = np.asarray(res_numbers, dtype=int)
    nm = np.asarray(atom_names)
    xyz = np.asarray(xyz, dtype=float)

    R, A = ch == "R", ch == "A"
    G = np.isin(ch, GPROT)
    in_ranges = lambda rs: np.any([(rn >= a) & (rn <= b) for a, b in rs], 0)

    def within(sel_from, sel_to, d):
        """bool over ALL atoms: true where sel_from and the atom is within d of any sel_to atom."""
        out = np.zeros(len(ch), bool)
        if not sel_from.any() or not sel_to.any():
            return out
        out[sel_from] = cKDTree(xyz[sel_to]).query(xyz[sel_from])[0] <= d
        return out

    istm = R & in_ranges(TM)
    site = within(np.ones(len(ch), bool), A, 6.0)
    # "pocket = site + receptor RESIDUES within 5 A of the peptide": whole residues, so this adds the
    # far atoms of a contacting side chain that `site` cuts off. Taking it as atoms-within-5A instead
    # makes pocket a SUBSET of site and the two regions identical -- which is how it read before this
    # was checked against the atom counts.
    near5 = within(R, A, 5.0)
    rid = np.array([f"{c}:{n}" for c, n in zip(ch, rn)])
    pocket = site | np.isin(rid, np.unique(rid[near5]))
    tm_core = within(np.ones(len(ch), bool), istm & np.isin(nm, BACKBONE), 3.0) & \
        ~within(np.ones(len(ch), bool), A, 10.0)
    ga5 = (ch == "B") & (rn >= GA5[0]) & (rn <= GA5[1])

    # arm3_rep3's outer/inner pocket are VOLUME regions, not atom selections -- amendment 2
    # (out/section6_criteria_arm3rep3_am2.md). 7S8L models cortistatin-14 only as residues 3-8, which
    # span -6.9 to +6.6 A along the membrane normal, so an atom-based "> +6 A" region holds 13 atoms
    # and cannot carry an RMS ratio. The operative region is built on the grid by the map scripts from
    # the arm's own focus mask J724, exactly as arm2's vestibule is. What belongs HERE is only the
    # frame those volumes are split in, which is model-derived and so identical for every map:
    # membrane_normal() below. The atom-based attempt is deliberately NOT returned -- a region that
    # looks usable but holds 13 atoms is a trap.

    return {
        "site": site,
        "pocket": pocket,
        "tm_core": tm_core,
        "intracellular": within(R, G, 8.0),
        "ecl": R & in_ranges(ECL),
        "lower_receptor": within(R, ga5, 10.0),
        "gprotein": G,
        "receptor": R,
        "peptide": A,
        "ga5": ga5,
        "tm_helices": istm,
    }


def summary(reg: dict) -> str:
    return "  ".join(f"{k}={int(v.sum())}" for k, v in reg.items())


def membrane_normal(chain_ids, res_numbers, atom_names, xyz):
    """(origin, n) for the pocket split: n = principal axis of the TM-helix backbone, signed so the
    peptide lies on its positive side; origin = the deposited peptide centroid. Model-derived only,
    so it is the same for every map. See out/section6_criteria_arm3rep3_am2.md."""
    ch = np.asarray(chain_ids); rn = np.asarray(res_numbers, dtype=int)
    nm = np.asarray(atom_names); xyz = np.asarray(xyz, dtype=float)
    istm = (ch == "R") & np.any([(rn >= a) & (rn <= b) for a, b in TM], 0)
    tmbb = istm & np.isin(nm, BACKBONE)
    A = ch == "A"
    P = xyz[tmbb] - xyz[tmbb].mean(0)
    n = np.linalg.svd(P, full_matrices=False)[2][0]
    if np.dot(xyz[A].mean(0) - xyz[tmbb].mean(0), n) < 0:
        n = -n
    return xyz[A].mean(0), n
