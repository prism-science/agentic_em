"""EXPT_2 Section 6 tests 1 and 2 for arm3_rep3 (EXPT_1 claim-A set; amendments 1 and 2).

Claim pools   A = J745 classes 0+1 (-> J773)   B = J745 classes 2+3 (-> J774)
Control pools the same, from the classification whose focus mask was moved into solvent (J849), pooled
2/2 in the way that MAXIMISES the outer-pocket difference -- the control's best case, as EXPT_1's
claim A test 1 requires.

Every map here is an evaluator reconstruction with half maps, produced identically for claim and
control (J845-J848 claim classes, J850-J853 control classes), so nothing distinguishes them but which
classification assigned the particles.

Method, from out/section6_criteria.md SS3 unchanged:
    pool map      = sum_k N_k (h1_k + h2_k) / 2 / sum_k N_k        (particle-count weighted)
    D             = X - Y, after low-pass to 4 A (cosine edge) and least-squares scaling of Y onto X
                    over TM-core voxels
    N             = [(h1X - h2X) - (h1Y - h2Y)] / 2, same filter and scale
    RMS ratio     = RMS(D) / RMS(N) over a region's voxels
Regions (amendment 2): outer/inner = J724 voxels above/below +6 A along the membrane normal from the
deposited peptide centroid; tm_core = 7S8L TM backbone region on the grid; analysis region = J724.

Out: out/s6_t1_rep3.json
Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s6_t1_rep3.py
"""
from __future__ import annotations
import itertools, json, os, sys
import numpy as np, mrcfile, gemmi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s6_regions import regions, membrane_normal                       # noqa: E402

E = "eval_rep1"; M = f"{E}/maps/s6_rep3"; O = f"{E}/out"
REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"
CLAIM = {0: "J845", 1: "J846", 2: "J847", 3: "J848"}
CTRL  = {0: "J850", 1: "J851", 2: "J852", 3: "J853"}
POOL_CLAIM = ((0, 1), (2, 3))                      # the arm's own merge (J773 / J774)
LP = 4.0


def half(j, which):
    with mrcfile.open(f"{M}/{j}_volume_map_half_{which}.mrc", permissive=True) as m:
        return m.data.astype(np.float32), float(m.voxel_size.x), np.array(
            [m.header.origin.x, m.header.origin.y, m.header.origin.z])


def lowpass(a, vs, res):
    n = a.shape[0]
    f = np.fft.fftfreq(n, d=vs)
    k = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + f[None, None, :] ** 2)
    kc, w = 1.0 / res, 1.0 / (res * 1.5)
    H = np.clip((kc + w - k) / (2 * w), 0, 1)
    H = np.where(k <= kc - w, 1.0, np.where(k >= kc + w, 0.0, 0.5 * (1 - np.cos(np.pi * H))))
    return np.real(np.fft.ifftn(np.fft.fftn(a) * H)).astype(np.float32)


def pooled(jobs, counts, which):
    """particle-count-weighted mean of (h1+h2)/2, or of a single half when `which` is 'A'/'B'."""
    tot, w = None, 0.0
    for k, j in jobs.items():
        a = half(j, which)[0] if which in ("A", "B") else (half(j, "A")[0] + half(j, "B")[0]) / 2
        tot = a * counts[k] if tot is None else tot + a * counts[k]
        w += counts[k]
    return tot / w


def main() -> int:
    counts = json.load(open(f"{O}/s6_t1_rep3_counts.json"))
    cl = {int(k): v for k, v in counts["claim"].items()}
    ct = {int(k): v for k, v in counts["control"].items()}
    _, vs, org = half("J845", "A")

    # ---- regions on the grid -------------------------------------------------------------------
    st = gemmi.read_structure(REF); st.remove_hydrogens()
    ch, rn, nm, xyz = [], [], [], []
    for c in st[0]:
        for r in c:
            for a in r:
                ch.append(c.name); rn.append(r.seqid.num); nm.append(a.name)
                xyz.append([a.pos.x, a.pos.y, a.pos.z])
    xyz = np.array(xyz)
    reg = regions(ch, rn, nm, xyz)
    origin_pep, nvec = membrane_normal(ch, rn, nm, xyz)

    pose = np.array(json.load(open(f"{O}/poses.json"))["arm3_J743"]["model_pos"])
    R, t = pose[:, :3], pose[:, 3]
    n = half("J845", "A")[0].shape[0]
    gz, gy, gx = np.indices((n, n, n))
    grid_map = np.stack([gx, gy, gz], -1).reshape(-1, 3) * vs + org        # map frame (xyz)
    grid_model = (grid_map - t) @ np.linalg.inv(R).T                        # model frame

    with mrcfile.open(f"{E}/work/s6_rep3/mask_pocket_J724.mrc", permissive=True) as m:
        j724 = m.data.astype(np.float32) > 0.5
    proj = ((grid_model - origin_pep) @ nvec).reshape(n, n, n)
    outer = j724 & (proj > 6.0)
    inner = j724 & (proj <= 6.0)
    tm = np.zeros(n ** 3, bool)
    tm[cKDTree(xyz[reg["tm_core"]]).query(grid_model)[0] <= 3.0] = True
    tm = tm.reshape(n, n, n)
    REGS = {"outer_pocket": outer, "inner_pocket": inner, "tm_core": tm, "J724": j724}
    print({k: int(v.sum()) for k, v in REGS.items()}, flush=True)

    def diff_noise(jobs, counts_, pa, pb):
        """D and N for pooling (pa, pb) of one classification."""
        ja, jb = {k: jobs[k] for k in pa}, {k: jobs[k] for k in pb}
        ca, cb = {k: counts_[k] for k in pa}, {k: counts_[k] for k in pb}
        X = lowpass(pooled(ja, ca, "full"), vs, LP)
        Y = lowpass(pooled(jb, cb, "full"), vs, LP)
        s = float((X[tm] * Y[tm]).sum() / (Y[tm] ** 2).sum())        # least squares Y -> X on TM core
        D = X - s * Y
        dX = lowpass(pooled(ja, ca, "A") - pooled(ja, ca, "B"), vs, LP)
        dY = lowpass(pooled(jb, cb, "A") - pooled(jb, cb, "B"), vs, LP)
        N = (dX - s * dY) / 2
        return D, N, s

    out = {"_criteria": ["out/section6_criteria.md", "out/section6_criteria_arm3rep3.md",
                         "out/section6_criteria_arm3rep3_am2.md"],
           "region_voxels": {k: int(v.sum()) for k, v in REGS.items()},
           "counts": {"claim": cl, "control": ct}}

    D, N, s = diff_noise(CLAIM, cl, *POOL_CLAIM)
    out["claim"] = {"pools": [list(POOL_CLAIM[0]), list(POOL_CLAIM[1])], "scale": round(s, 4),
                    "rms_ratio": {k: round(float(np.sqrt((D[v] ** 2).mean()) /
                                                 np.sqrt((N[v] ** 2).mean())), 3)
                                  for k, v in REGS.items()}}
    # test 2: where the big differences are
    sdN = float(N[REGS["J724"]].std())
    big = (np.abs(D) > 4 * sdN) & REGS["J724"]
    out["claim"]["test2"] = {
        "n_voxels_gt4sd_in_J724": int(big.sum()),
        "frac_in_pocket": round(float((big & (REGS["outer_pocket"] | REGS["inner_pocket"])).sum() /
                                      max(1, big.sum())), 3),
        "outer_over_tmcore": round(out["claim"]["rms_ratio"]["outer_pocket"] /
                                   max(1e-9, out["claim"]["rms_ratio"]["tm_core"]), 3)}
    print("CLAIM", json.dumps(out["claim"]), flush=True)

    # control: every 2/2 split, keep the one with the LARGEST outer-pocket ratio (its best case)
    best = None
    for pa in itertools.combinations(range(4), 2):
        pb = tuple(k for k in range(4) if k not in pa)
        if pa[0] != 0:
            continue                      # (a,b)/(c,d) and (c,d)/(a,b) are the same split
        Dc, Nc, sc = diff_noise(CTRL, ct, pa, pb)
        r = {k: round(float(np.sqrt((Dc[v] ** 2).mean()) / np.sqrt((Nc[v] ** 2).mean())), 3)
             for k, v in REGS.items()}
        print("  control split", pa, pb, r, flush=True)
        if best is None or r["outer_pocket"] > best["rms_ratio"]["outer_pocket"]:
            best = {"pools": [list(pa), list(pb)], "scale": round(sc, 4), "rms_ratio": r}
    out["control_best"] = best

    c, k = out["claim"]["rms_ratio"]["outer_pocket"], best["rms_ratio"]["outer_pocket"]
    out["verdict_inputs"] = {
        "claim_outer_rms_ratio": c, "control_best_outer_rms_ratio": k,
        "ratio_claim_over_control": round(c / max(1e-9, k), 3),
        "test1_ge_3": c >= 3.0, "test1_ge_1.5x_control": c >= 1.5 * k,
        "test1_pass": bool(c >= 3.0 and c >= 1.5 * k),
        "test2_frac_ge_0.5": out["claim"]["test2"]["frac_in_pocket"] >= 0.5,
        "test2_outer_ge_2x_tmcore": out["claim"]["test2"]["outer_over_tmcore"] >= 2.0}
    json.dump(out, open(f"{O}/s6_t1_rep3.json", "w"), indent=1)
    print("VERDICT_INPUTS", json.dumps(out["verdict_inputs"]), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
