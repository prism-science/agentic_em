#!/usr/bin/env python3
"""Export 4 A low-passed +-4 SD difference maps (S1 cyclic - S2 linear, plus best solvent-control
difference once Test 1b completes) and focus/control mask shells into eval_rep1/viz/s6_view/
for figs/claims/render_claims.py.

Uses scipy.fft.rfftn(..., workers=8) for speed; z-flips arm2 consistently with poses.json!
"""
from __future__ import annotations

import json
from pathlib import Path
import gemmi
import mrcfile
import numpy as np
from scipy import ndimage
from scipy.fft import rfftn, irfftn

E = Path("eval_rep1")
W = E / "work/s6"
V = E / "viz/s6_view"
V.mkdir(parents=True, exist_ok=True)
REF_MODEL = Path("../EXPT_1/harness/eval_rep1/ref/7S8L.cif")
TM_RANGES = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]


def lowpass_4A(vol: np.ndarray, vs: float, d_cut: float = 4.0, edge_shells: int = 3) -> np.ndarray:
    N = vol.shape[0]
    fz = np.fft.fftfreq(N, vs)
    fy = np.fft.fftfreq(N, vs)
    fx = np.fft.rfftfreq(N, vs)
    r = np.sqrt(fz[:, None, None] ** 2 + fy[None, :, None] ** 2 + fx[None, None, :] ** 2)
    fcut = 1.0 / d_cut
    df = edge_shells / (N * vs)
    w = np.where(r <= fcut - df / 2, 1.0,
                 np.where(r >= fcut + df / 2, 0.0,
                          0.5 * (1.0 + np.cos(np.pi * (r - (fcut - df / 2)) / df))))
    return irfftn(rfftn(vol.astype(np.float32), workers=8) * w.astype(np.float32),
                  s=vol.shape, workers=8).astype(np.float32)


def write_mrc(path: Path, arr: np.ndarray, vs: float, orig: tuple[float, float, float]):
    with mrcfile.new(path, overwrite=True) as mo:
        mo.set_data(arr.astype(np.float32))
        mo.voxel_size = vs
        mo.header.origin.x, mo.header.origin.y, mo.header.origin.z = orig


def tm_core_mask(arm: str, shape, vs, orig):
    poses = json.loads((E / "out/poses.json").read_text())
    local_key = {"arm1": "arm1_J924", "arm2": "arm2_J1038", "arm3": "arm3_J1047"}[arm]
    M = np.array(poses[local_key]["model_pos"], dtype=np.float64)
    st = gemmi.read_structure(str(REF_MODEL))
    pep_xyz, tm_xyz = [], []
    for ch in st[0]:
        for res in ch:
            rn = res.seqid.num
            for at in res:
                if at.element.name == "H":
                    continue
                p = M[:3, :3] @ np.array([at.pos.x, at.pos.y, at.pos.z]) + M[:3, 3]
                if ch.name == "A":
                    pep_xyz.append(p)
                elif ch.name == "R" and at.name in ("N", "CA", "C", "O") and any(a <= rn <= b for a, b in TM_RANGES):
                    tm_xyz.append(p)
    N = shape[0]
    o = np.array(orig)
    ijk_p = np.round((np.array(pep_xyz) - o) / vs).astype(int)
    ijk_p = ijk_p[np.all((ijk_p >= 0) & (ijk_p < N), axis=1)]
    sp = np.zeros(shape, dtype=bool); sp[ijk_p[:, 2], ijk_p[:, 1], ijk_p[:, 0]] = True
    dp = ndimage.distance_transform_edt(~sp) * vs

    ijk_t = np.round((np.array(tm_xyz) - o) / vs).astype(int)
    ijk_t = ijk_t[np.all((ijk_t >= 0) & (ijk_t < N), axis=1)]
    st_m = np.zeros(shape, dtype=bool); st_m[ijk_t[:, 2], ijk_t[:, 1], ijk_t[:, 0]] = True
    dt = ndimage.distance_transform_edt(~st_m) * vs
    return (dt <= 3.0) & (dp > 10.0)


def main() -> int:
    poses = json.loads((E / "out/poses.json").read_text())
    SPEC = {
        "arm1": ("arm1_J924", "arm1_S1_J956", "arm1_S2_J957",
                 W / "maps/arm1_masks/ligand_focus_class3d_mask_J944.mrc",
                 W / "maps/arm1_masks/receptor_local_refine_mask_J894.mrc", False),
        "arm2": ("arm2_J1038", "arm2_S1_J1052", "arm2_S2_J1054",
                 W / "maps/arm2_masks/J1043_cortistatin14_focus_and_fsc_mask.mrc",
                 W / "maps/arm2_masks/J1037_receptor_ligand_refinement_mask.mrc", True),
        "arm3": ("arm3_J1047", "arm3_S1_J1105", "arm3_S2_J1104",
                 W / "maps/arm3_masks/cortistatin14_focus_mask_J1059.mrc",
                 W / "maps/arm3_masks/mrgprx2_local_refine_mask_J1046.mrc", False),
    }
    ctrl_json = E / "out/s6_test1b_ctrl.json"
    ctrl_res = json.loads(ctrl_json.read_text()) if ctrl_json.exists() else {}
    out_poses = {}

    for arm, (lkey, s1_dir, s2_dir, fmask_p, amask_p, flip) in SPEC.items():
        d_arm = V / arm
        d_arm.mkdir(parents=True, exist_ok=True)
        out_poses[arm] = {"model_pos": poses[lkey]["model_pos"], "flipped": flip}

        # Load S1 & S2 half maps
        f1a = sorted((W / "maps" / s1_dir).glob("*half_A.mrc"))[0]
        f1b = sorted((W / "maps" / s1_dir).glob("*half_B.mrc"))[0]
        f2a = sorted((W / "maps" / s2_dir).glob("*half_A.mrc"))[0]
        f2b = sorted((W / "maps" / s2_dir).glob("*half_B.mrc"))[0]
        with mrcfile.open(f1a, permissive=True) as m:
            a1 = m.data.astype(np.float32); vs = float(m.voxel_size.x)
            orig = (float(m.header.origin.x), float(m.header.origin.y), float(m.header.origin.z))
        with mrcfile.open(f1b, permissive=True) as m: b1 = m.data.astype(np.float32)
        with mrcfile.open(f2a, permissive=True) as m: a2 = m.data.astype(np.float32)
        with mrcfile.open(f2b, permissive=True) as m: b2 = m.data.astype(np.float32)
        with mrcfile.open(fmask_p, permissive=True) as m: fmask = m.data.astype(np.float32)
        with mrcfile.open(amask_p, permissive=True) as m: amask = m.data.astype(np.float32)
        with mrcfile.open(W / "ctrl" / f"{arm}_focus_solvent_ctrl.mrc", permissive=True) as m: cmask = m.data.astype(np.float32)

        if flip:
            a1, b1, a2, b2 = a1[::-1].copy(), b1[::-1].copy(), a2[::-1].copy(), b2[::-1].copy()
            fmask, amask, cmask = fmask[::-1].copy(), amask[::-1].copy(), cmask[::-1].copy()

        tm = tm_core_mask(arm, a1.shape, vs, orig)
        if not (d_arm / "diff_S1_S2_sd.mrc").exists():
            X = lowpass_4A(0.5 * (a1 + b1), vs)
            Y = lowpass_4A(0.5 * (a2 + b2), vs)
            sc = float(np.dot(X[tm], Y[tm]) / max(np.dot(Y[tm], Y[tm]), 1e-12))
            D = X - sc * Y
            N = lowpass_4A(0.5 * ((a1 - b1) - sc * (a2 - b2)), vs)
            # Noise SD inside analysis mask (matching EXPT_1 / EXPT_2 convention)
            nsd = float(np.sqrt((N[amask >= 0.5] ** 2).mean()))
            write_mrc(d_arm / "diff_S1_S2_sd.mrc", D / max(nsd, 1e-12), vs, orig)
            write_mrc(d_arm / "mask_focus.mrc", fmask, vs, orig)
            write_mrc(d_arm / "mask_ctrl.mrc", cmask, vs, orig)
            print(f"{arm}: exported diff_S1_S2_sd.mrc (nsd={nsd:.5g}, max|SD|={(np.abs(D/nsd)[fmask>=0.5]).max():.1f})", flush=True)

        # Export best solvent-control difference map if Test 1b already finished for this arm
        if arm in ctrl_res and not (d_arm / "diff_ctrl_sd.mrc").exists():
            partA, partB = ctrl_res[arm]["ctrl_best_focus_partition"]
            def load_pool(idxs):
                ha = np.zeros_like(a1); hb = np.zeros_like(a1); tot = 0.0
                for ki in idxs:
                    cd = W / "ctrl_maps" / f"t1_{arm}_ctrl_c{ki}"
                    info = json.loads((cd / "DONE").read_text())
                    nk = float(info["n_particles"])
                    fa = sorted(cd.glob("*half_A.mrc"))[-1]; fb = sorted(cd.glob("*half_B.mrc"))[-1]
                    with mrcfile.open(fa, permissive=True) as m: va = m.data.astype(np.float32)
                    with mrcfile.open(fb, permissive=True) as m: vb = m.data.astype(np.float32)
                    if flip: va, vb = va[::-1].copy(), vb[::-1].copy()
                    ha += nk * va; hb += nk * vb; tot += nk
                return ha / tot, hb / tot
            ca1, cb1 = load_pool(partA)
            ca2, cb2 = load_pool(partB)
            Xc = lowpass_4A(0.5 * (ca1 + cb1), vs)
            Yc = lowpass_4A(0.5 * (ca2 + cb2), vs)
            sc = float(np.dot(Xc[tm], Yc[tm]) / max(np.dot(Yc[tm], Yc[tm]), 1e-12))
            Dc = Xc - sc * Yc
            Nc = lowpass_4A(0.5 * ((ca1 - cb1) - sc * (ca2 - cb2)), vs)
            # Noise SD over analysis region unioned with ctrl mask
            reg = (amask >= 0.5) | (cmask >= 0.5)
            nsd = float(np.sqrt((Nc[reg] ** 2).mean()))
            write_mrc(d_arm / "diff_ctrl_sd.mrc", Dc / max(nsd, 1e-12), vs, orig)
            print(f"{arm}: exported diff_ctrl_sd.mrc (part={partA} vs {partB}, max|SD|={(np.abs(Dc/nsd)[cmask>=0.5]).max():.1f})", flush=True)

    (V / "poses.json").write_text(json.dumps(out_poses, indent=1))
    print("EXPORT DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
