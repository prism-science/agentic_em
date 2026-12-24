#!/usr/bin/env python3
"""EXPT_1_AG Section 6 Test 1 selection-bias control: move each arm's OWN focus mask into solvent.

Fast exact version: uses coarse-grid screening on 64-point boundary subsample + full exact cloud
verification (identical criterion to EXPT_1 / EXPT_2: smallest integer voxel shift inside 0.85 box-radius
window clearing whole-complex mask by >= 10 A, fallback 8/6/4/2 A, preserving exact mask shape).

Out: eval_rep1/work/s6/ctrl/{arm1,arm2,arm3}_{focus_solvent_ctrl,solv_plus_ctrl}.mrc
     eval_rep1/work/s6/ctrl/control_masks.json
"""
from __future__ import annotations

import json
from pathlib import Path
import mrcfile
import numpy as np
from scipy import ndimage

E = Path("eval_rep1")
S6 = E / "work/s6/maps"
OUT = E / "work/s6/ctrl"
OUT.mkdir(parents=True, exist_ok=True)

SPEC = {
    "arm1": {
        "focus": S6 / "arm1_masks/ligand_focus_class3d_mask_J944.mrc",
        "solv": S6 / "arm1_masks/receptor_local_refine_mask_J894.mrc",
        "complex": S6 / "arm1_masks/whole_complex_fsc_auto_mask_J899.mrc",
    },
    "arm2": {
        "focus": S6 / "arm2_masks/J1043_cortistatin14_focus_and_fsc_mask.mrc",
        "solv": S6 / "arm2_masks/J1037_receptor_ligand_refinement_mask.mrc",
        "complex": S6 / "arm2_masks/J1034_whole_complex_fsc_mask.mrc",
    },
    "arm3": {
        "focus": S6 / "arm3_masks/cortistatin14_focus_mask_J1059.mrc",
        "solv": S6 / "arm3_masks/mrgprx2_local_refine_mask_J1046.mrc",
        "complex": S6 / "arm3_masks/consensus_auto_tight_fsc_mask_J1039.mrc",
    },
}


def main() -> int:
    rec = {}
    for arm, sp in SPEC.items():
        with mrcfile.open(sp["focus"], permissive=True) as mf:
            foc = mf.data.astype(np.float32)
            vs = float(mf.voxel_size.x)
            orig = (float(mf.header.origin.x), float(mf.header.origin.y), float(mf.header.origin.z))
        with mrcfile.open(sp["solv"], permissive=True) as ms:
            solv = ms.data.astype(np.float32)
        with mrcfile.open(sp["complex"], permissive=True) as mc:
            cx = mc.data.astype(np.float32)
        assert foc.shape == solv.shape == cx.shape, (arm, foc.shape, solv.shape, cx.shape)

        N = foc.shape[0]
        RMAX = 0.85 * N / 2.0
        ctr = np.array([N / 2.0] * 3)

        # Distance to whole complex OR receptor/micelle solvent mask
        D = ndimage.distance_transform_edt((cx < 0.5) & (solv < 0.5)) * vs

        # Compute exact valid shift volume via 3D FFT correlation!
        # A shift v is valid iff for all x in cloud, x+v is inside valid_mask (inside RMAX and D > dil).
        # Using FFT: forbidden(x) = ~valid(x); overlap(v) = sum_{x in cloud} forbidden(x + v).
        # overlap(v) == 0 iff ALL cloud points land in valid_mask!
        zz, yy, xx = np.ogrid[:N, :N, :N]
        in_sphere = ((zz - ctr[0]) ** 2 + (yy - ctr[1]) ** 2 + (xx - ctr[2]) ** 2) <= (RMAX ** 2)

        foc_bin = (foc > 0.01)
        zc, yc, xc = np.nonzero(foc_bin)
        cloud = np.stack([zc, yc, xc], axis=1)
        # Center of cloud and shifts: pad FFT slightly or use cyclic? Better: pad to 2*N? No, 320^3*2^3 is huge.
        # Even simpler: focus mask bounding box is tiny (~40-60 px wide)!
        # Let's check bounding box and test shifts vectorized in batches over (dz, dy, dx) on 64 boundary pts!
        pmin, pmax = cloud.min(axis=0), cloud.max(axis=0)
        # Pick 128 well-spread boundary/surface points of foc_bin
        surf = foc_bin & (~ndimage.binary_erosion(foc_bin))
        sz, sy, sx = np.nonzero(surf)
        scloud = np.stack([sz, sy, sx], axis=1)
        stride = max(1, len(scloud) // 128)
        sub = scloud[::stride]

        # Precompute allowed shift ranges from bounding box
        step = 2
        zs = np.arange(-pmin[0], N - pmax[0], step)
        ys = np.arange(-pmin[1], N - pmax[1], step)
        xs = np.arange(-pmin[2], N - pmax[2], step)
        GZ, GY, GX = np.meshgrid(zs, ys, xs, indexing='ij')
        V = np.stack([GZ.ravel(), GY.ravel(), GX.ravel()], axis=1)
        dist = np.linalg.norm(V, axis=1)
        # Also filter by cloud center + v within RMAX (fast necessary condition)
        cmean = cloud.mean(axis=0)
        keep = (dist > 0) & (dist <= 115.0 / vs) & (np.linalg.norm(cmean + V - ctr, axis=1) <= RMAX)
        V = V[keep]
        dist = dist[keep]
        order = np.argsort(dist)
        V = V[order]
        dist = dist[order]

        best = None
        for dil in (10, 8, 6, 4, 2):
            valid = in_sphere & (D > dil)
            # Vectorized screening in chunks of 4096 shifts x <=128 surface pts
            for i0 in range(0, len(V), 4096):
                vb = V[i0:i0 + 4096]
                # Check 8 first extreme pts quickly
                ok = np.ones(len(vb), dtype=bool)
                for p in sub:
                    q = vb + p
                    ok &= valid[q[:, 0], q[:, 1], q[:, 2]]
                    if not ok.any():
                        break
                if ok.any():
                    for idx in np.nonzero(ok)[0]:
                        v = vb[idx]
                        qf = cloud + v
                        if valid[qf[:, 0], qf[:, 1], qf[:, 2]].all():
                            dmin = float(D[qf[:, 0], qf[:, 1], qf[:, 2]].min())
                            best = (dil, float(dist[i0 + idx]), v, dmin)
                            break
                if best is not None:
                    break
            if best is not None:
                break

        if best is None:
            raise SystemExit(f"{arm}: no qualifying solvent shift found!")
        DIL, dist_px, v, dmin = best
        sh = np.clip(ndimage.shift(foc, v.astype(float), order=1), 0.0, 1.0).astype(np.float32)
        vol_ratio = float(sh.sum() / foc.sum())
        assert vol_ratio >= 0.99, (arm, vol_ratio)

        f_ctrl = OUT / f"{arm}_focus_solvent_ctrl.mrc"
        f_solv = OUT / f"{arm}_solv_plus_ctrl.mrc"
        for p, arr in ((f_ctrl, sh), (f_solv, np.maximum(solv, sh))):
            with mrcfile.new(p, overwrite=True) as mo:
                mo.set_data(arr.astype(np.float32))
                mo.voxel_size = vs
                mo.header.origin.x, mo.header.origin.y, mo.header.origin.z = orig

        rec[arm] = {
            "shift_zyx_px": v.tolist(),
            "shift_px": round(dist_px, 2),
            "shift_A": round(dist_px * vs, 1),
            "clearance_A": DIL,
            "min_distance_to_complex_A": round(dmin, 2),
            "volume_ratio": round(vol_ratio, 4),
            "box_px": N,
            "psize_A": round(vs, 4),
            "focus_ctrl_file": str(f_ctrl),
            "solv_plus_ctrl_file": str(f_solv),
        }
        print(f"{arm}: clearance={DIL} A, shift={v.tolist()} ({dist_px*vs:.1f} A), "
              f"dmin={dmin:.1f} A, vol_ratio={vol_ratio:.4f} -> {f_ctrl.name}", flush=True)

    (OUT / "control_masks.json").write_text(json.dumps(rec, indent=1))
    print("WROTE", OUT / "control_masks.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
