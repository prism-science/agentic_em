#!/usr/bin/env python3
"""EXPT_1_AG Section 6 — Test 4 (Confounders), within-arm diagnostic ARI, and Test 6 (Cross-arm
particle ARI, 4x4 contingency tables, and full 4x4 state difference-map CC in common 7S8L frame).

Uses:
  - eval_rep1/work/s6/c3d_{J945,J951,J1044,J1045,J1100,J1062}.npz
  - eval_rep1/work/s6/exp_{J5,J6}.npz
  - eval_rep1/work/s6/state_uids_*.npy
  - eval_rep1/work/s6/maps/* (and poses.json, z-flipping arm2 to right-hand!)
Out:
  - eval_rep1/out/s6_confounders.json
  - eval_rep1/out/s6_crossarm.json

Run from EXPT_1_AG/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s6_confounders_and_crossarm.py
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.stats import chi2_contingency


def adjusted_rand_score(labels_true: np.ndarray, labels_pred: np.ndarray) -> float:
    """Exact Hubert-Arabie Adjusted Rand Index in pure NumPy."""
    _, i1 = np.unique(labels_true, return_inverse=True)
    _, i2 = np.unique(labels_pred, return_inverse=True)
    n1, n2 = int(i1.max()) + 1, int(i2.max()) + 1
    tab = np.zeros((n1, n2), dtype=np.int64)
    np.add.at(tab, (i1, i2), 1)
    n = int(tab.sum())
    if n < 2:
        return 0.0
    c2 = lambda x: x * (x - 1) / 2.0
    sum_comb = float(c2(tab).sum())
    a = float(c2(tab.sum(axis=1)).sum())
    b = float(c2(tab.sum(axis=0)).sum())
    tot = float(c2(n))
    exp = a * b / tot if tot > 0 else 0.0
    den = 0.5 * (a + b) - exp
    return float((sum_comb - exp) / den) if abs(den) > 1e-12 else 0.0

E = Path("eval_rep1")
W = E / "work/s6"
OUT = E / "out"

# Pre-compute 48 equal-area Fibonacci direction bins on S^2
def fib_sphere(n: int = 48) -> np.ndarray:
    ga = np.pi * (3.0 - np.sqrt(5.0))
    i = np.arange(n, dtype=np.float64)
    y = 1.0 - (i / (n - 1)) * 2.0
    r = np.sqrt(np.maximum(0.0, 1.0 - y * y))
    th = ga * i
    return np.stack([np.cos(th) * r, y, np.sin(th) * r], axis=1)


FIB48 = fib_sphere(48)


def rodrigues_col3(pose: np.ndarray) -> np.ndarray:
    """View direction = 3rd column of R(pose) from axis-angle pose vectors (N, 3)."""
    th = np.linalg.norm(pose, axis=1)
    u = np.divide(pose, np.where(th[:, None] > 1e-8, th[:, None], 1.0))
    c, s = np.cos(th), np.sin(th)
    ux, uy, uz = u[:, 0], u[:, 1], u[:, 2]
    # 3rd column of R = I + sin(th)[u]_x + (1-cos(th))[u]_x^2
    c1 = ux * uz * (1 - c) + uy * s
    c2 = uy * uz * (1 - c) - ux * s
    c3 = c + uz * uz * (1 - c)
    v = np.stack([c1, c2, c3], axis=1)
    v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
    return v


def cramers_v(x: np.ndarray, y: np.ndarray) -> dict:
    ok = (x >= 0) & (y >= 0)
    x, y = x[ok], y[ok]
    ux, ix = np.unique(x, return_inverse=True)
    uy, iy = np.unique(y, return_inverse=True)
    tab = np.zeros((len(ux), len(uy)), dtype=np.int64)
    np.add.at(tab, (ix, iy), 1)
    # Drop empty rows/cols
    tab = tab[tab.sum(1) > 0][:, tab.sum(0) > 0]
    if tab.shape[0] < 2 or tab.shape[1] < 2:
        return {"cramers_v": 0.0, "n": int(len(x)), "shape": list(tab.shape)}
    chi2, p, _, _ = chi2_contingency(tab)
    n = tab.sum()
    v = float(np.sqrt(chi2 / (n * (min(tab.shape) - 1))))
    return {"cramers_v": round(v, 5), "chi2": round(float(chi2), 2), "n": int(n), "shape": list(tab.shape)}


def deciles(arr: np.ndarray) -> np.ndarray:
    out = np.full(len(arr), -1, dtype=np.int16)
    ok = np.isfinite(arr)
    if ok.sum() < 10:
        return out
    qs = np.percentile(arr[ok], np.linspace(0, 100, 11))
    qs[0] -= 1e-6; qs[-1] += 1e-6
    out[ok] = np.clip(np.searchsorted(qs[1:-1], arr[ok], side="right"), 0, 9)
    return out


def state_labels_for_arm(arm: str, puid: np.ndarray) -> tuple[np.ndarray, dict]:
    """Map particle UIDs to delivered state index {0:S1, 1:S2, 2:S3, 3:S4, -1:unassigned}."""
    idx = json.loads((W / "state_uids_index.json").read_text())[arm]
    lbl = np.full(len(puid), -1, dtype=np.int16)
    order = ["S1", "S2", "S3", "S4"]
    # Build lookup via sort
    ord_p = np.argsort(puid)
    sp = puid[ord_p]
    counts = {}
    for si, sk in enumerate(order):
        su = np.load(idx[sk]["file"])
        pos = np.searchsorted(sp, su)
        inb = pos < len(sp)
        pos_ok = pos[inb]
        hit = sp[pos_ok] == su[inb]
        lbl[ord_p[pos_ok[hit]]] = si
        counts[sk] = int(hit.sum())
    return lbl, counts


def norm_mic_name(p: str) -> str:
    b = os.path.basename(str(p))
    for suf in ("_patch_aligned_doseweighted.mrc", "_patch_aligned.mrc", "_rigid_aligned.mrc", ".mrc", ".tif", ".eer"):
        if b.endswith(suf):
            b = b[:-len(suf)]
    # Strip CryoSPARC numeric prefix e.g. 01234567890123456789_FoilHole_...
    parts = b.split("_", 1)
    if len(parts) == 2 and parts[0].isdigit() and len(parts[0]) >= 10:
        b = parts[1]
    return b


def match_arms(d1, d2, tol_A: float = 37.5) -> tuple[np.ndarray, np.ndarray]:
    """Mutual nearest neighbors within tol_A on the same micrograph (matching Section 5 s5_jaccard.py)."""
    def build_mic_map(d):
        u = d["u"]
        upath = d["upath"]
        u2name = {int(ui): norm_mic_name(p) for ui, p in zip(u, upath)}
        m_uid = d["mic_uid"]
        # Map each particle to normalized mic name
        by_mic: dict[str, list[int]] = {}
        # Vectorized via unique index
        su = np.argsort(u)
        pos = np.searchsorted(u[su], m_uid)
        mic_idx = su[pos]
        names = [norm_mic_name(p) for p in upath]
        # Group particle indices by mic_idx
        order = np.argsort(mic_idx, kind="mergesort")
        sm = mic_idx[order]
        cuts = np.flatnonzero(np.diff(sm)) + 1
        starts = np.concatenate([[0], cuts])
        ends = np.concatenate([cuts, [len(sm)]])
        res = {}
        for s, e in zip(starts, ends):
            nm = names[sm[s]]
            res[nm] = order[s:e]
        return res

    m1 = build_mic_map(d1)
    m2 = build_mic_map(d2)
    x1, y1, p1 = d1["x"].astype(np.float64), d1["y"].astype(np.float64), d1["psize"].astype(np.float64)
    x2, y2, p2 = d2["x"].astype(np.float64), d2["y"].astype(np.float64), d2["psize"].astype(np.float64)
    common = sorted(set(m1) & set(m2))
    idx1_all, idx2_all = [], []
    for nm in common:
        i1 = m1[nm]
        i2 = m2[nm]
        c1 = np.stack([x1[i1] * p1[i1], y1[i1] * p1[i1]], axis=1)
        c2 = np.stack([x2[i2] * p2[i2], y2[i2] * p2[i2]], axis=1)
        t2 = cKDTree(c2)
        dist12, nn12 = t2.query(c1, k=1, distance_upper_bound=tol_A)
        valid1 = np.isfinite(dist12)
        if not valid1.any():
            continue
        t1 = cKDTree(c1)
        dist21, nn21 = t1.query(c2, k=1, distance_upper_bound=tol_A)
        cand1 = np.flatnonzero(valid1)
        cand2 = nn12[cand1]
        mutual = nn21[cand2] == cand1
        if mutual.any():
            idx1_all.append(i1[cand1[mutual]])
            idx2_all.append(i2[cand2[mutual]])
    if not idx1_all:
        return np.array([], dtype=int), np.array([], dtype=int)
    return np.concatenate(idx1_all), np.concatenate(idx2_all)


def main() -> int:
    # Load micrograph ice thickness & ctf_fit from J5/J6
    ice_map, ctffit_map = {}, {}
    for ej in ("J5", "J6"):
        ex = np.load(W / f"exp_{ej}.npz")
        for u, ic, cf in zip(ex["uid"], ex["ice"], ex["ctf_fit"]):
            ice_map[int(u)] = float(ic)
            ctffit_map[int(u)] = float(cf)

    PRIMARY = {"arm1": "J945", "arm2": "J1044", "arm3": "J1100"}
    SECONDARY = {"arm1": "J951", "arm2": "J1045", "arm3": "J1062"}

    # ---- Test 4: Confounders ----
    conf = {}
    cached_data = {}
    cached_state = {}
    for arm, cj in PRIMARY.items():
        d = np.load(W / f"c3d_{cj}.npz")
        cached_data[arm] = d
        puid = d["puid"]
        cls = d["cls"]
        st, st_counts = state_labels_for_arm(arm, puid)
        cached_state[arm] = st

        # Map each particle's mic_uid to ice & ctf_fit
        m_uid = d["mic_uid"]
        u_m, inv_m = np.unique(m_uid, return_inverse=True)
        ice_u = np.array([ice_map.get(int(u), np.nan) for u in u_m], dtype=np.float32)
        cf_u = np.array([ctffit_map.get(int(u), np.nan) for u in u_m], dtype=np.float32)
        ice_p = ice_u[inv_m]
        cf_p = cf_u[inv_m]

        # 48 Fibonacci view bins
        v = rodrigues_col3(d["pose"].astype(np.float64))
        vbin = np.argmax(v @ FIB48.T, axis=1).astype(np.int16)

        props = {
            "exp_group": d["exp_group"].astype(np.int32),
            "defocus_decile": deciles(d["df_A"]),
            "ctf_fit_decile": deciles(cf_p),
            "ice_thickness_decile": deciles(ice_p),
            "view_48bin": vbin,
        }
        res_state = {k: cramers_v(st, arr) for k, arr in props.items()}
        res_rawk = {k: cramers_v(cls, arr) for k, arr in props.items()}
        max_v_state = max(x["cramers_v"] for x in res_state.values())
        max_v_rawk = max(x["cramers_v"] for x in res_rawk.values())

        # Verify state->class exact mapping
        s2c = {}
        for si, sk in enumerate(("S1", "S2", "S3", "S4")):
            m = st == si
            u_c, cnt_c = np.unique(cls[m], return_counts=True)
            s2c[sk] = {int(c): int(n) for c, n in zip(u_c, cnt_c) if n > 100}

        conf[f"{arm}_{cj}"] = {
            "arm": arm,
            "job": cj,
            "n_total": int(len(puid)),
            "state_counts": st_counts,
            "state_to_classes": s2c,
            "state_level": res_state,
            "raw_k_level": res_rawk,
            "max_cramers_v_state": max_v_state,
            "max_cramers_v_rawk": max_v_rawk,
            "test4_pass": bool(max_v_state < 0.10),
        }
        print(f"TEST4 {arm} ({cj}): max_V_state={max_v_state:.5f} max_V_rawK={max_v_rawk:.5f} PASS={max_v_state < 0.10}")
        for k, vv in res_state.items():
            print(f"   {k:22s}: state V={vv['cramers_v']:.5f}  rawK V={res_rawk[k]['cramers_v']:.5f}")
        print(f"   state->classes: {s2c}", flush=True)

    # ---- Within-arm diagnostic ARI (secondary runs: J945 vs J951, J1044 vs J1045, J1100 vs J1062) ----
    within_diag = {}
    for arm, cj1 in PRIMARY.items():
        cj2 = SECONDARY[arm]
        d1 = cached_data[arm]
        d2 = np.load(W / f"c3d_{cj2}.npz")
        # Match by particle UID directly!
        p1, p2 = d1["puid"], d2["puid"]
        o2 = np.argsort(p2); sp2 = p2[o2]
        pos = np.searchsorted(sp2, p1)
        inb = pos < len(sp2)
        pos_ok = pos[inb]
        hit = sp2[pos_ok] == p1[inb]
        i1 = np.flatnonzero(inb)[hit]
        i2 = o2[pos_ok[hit]]
        ari_raw = float(adjusted_rand_score(d1["cls"][i1], d2["cls"][i2]))
        # State vs raw K of secondary
        st1 = cached_state[arm][i1]
        ok_st = st1 >= 0
        ari_st_raw = float(adjusted_rand_score(st1[ok_st], d2["cls"][i2[ok_st]]))
        # Optimal many-to-one mapping of secondary classes -> primary states (upper bound)
        c2 = d2["cls"][i2[ok_st]]
        s1 = st1[ok_st]
        best_map = {}
        for k in np.unique(c2):
            m = c2 == k
            vals, cnts = np.unique(s1[m], return_counts=True)
            best_map[int(k)] = int(vals[np.argmax(cnts)])
        mapped2 = np.array([best_map[int(k)] for k in c2], dtype=np.int16)
        ari_st_opt = float(adjusted_rand_score(s1, mapped2))
        within_diag[arm] = {
            "primary": cj1,
            "secondary": cj2,
            "n_shared_uid": int(len(i1)),
            "ari_raw_k": round(ari_raw, 5),
            "ari_state_vs_sec_rawk": round(ari_st_raw, 5),
            "ari_state_oracle_upper_bound": round(ari_st_opt, 5),
        }
        print(f"WITHIN_DIAG {arm} ({cj1} vs {cj2}): n={len(i1):,} rawK_ARI={ari_raw:.5f} state_oracle_ARI={ari_st_opt:.5f}", flush=True)

    # ---- Test 6b: Cross-arm particle ARI & 4x4 state contingency tables ----
    cross = {"within_arm_diagnostic": within_diag, "pairs": {}}
    pairs = [("arm1", "arm2"), ("arm1", "arm3"), ("arm2", "arm3")]
    for a1, a2 in pairs:
        i1, i2 = match_arms(cached_data[a1], cached_data[a2], tol_A=37.5)
        st1 = cached_state[a1][i1]
        st2 = cached_state[a2][i2]
        ok = (st1 >= 0) & (st2 >= 0)
        s1, s2 = st1[ok], st2[ok]
        ari_state = float(adjusted_rand_score(s1, s2))
        ari_raw = float(adjusted_rand_score(cached_data[a1]["cls"][i1], cached_data[a2]["cls"][i2]))
        # 4x4 contingency table & observed/expected enrichment ratio
        tab = np.zeros((4, 4), dtype=np.int64)
        np.add.at(tab, (s1, s2), 1)
        tot = max(int(tab.sum()), 1)
        exp = np.outer(tab.sum(1), tab.sum(0)) / tot
        enrich = np.divide(tab, np.maximum(exp, 1e-9))
        # Binary S1 vs S2 subtable
        m12 = (s1 < 2) & (s2 < 2)
        ari_s1s2 = float(adjusted_rand_score(s1[m12], s2[m12])) if m12.sum() > 10 else 0.0
        cross["pairs"][f"{a1}_vs_{a2}"] = {
            "n_matched_particles": int(len(i1)),
            "n_both_in_S1_S4": int(ok.sum()),
            "ari_state_4way": round(ari_state, 5),
            "ari_s1_vs_s2_only": round(ari_s1s2, 5),
            "ari_raw_k": round(ari_raw, 5),
            "cramers_v_4x4": cramers_v(s1, s2)["cramers_v"],
            "contingency_4x4": tab.tolist(),
            "enrichment_4x4": np.round(enrich, 4).tolist(),
            "test6b_pass_ari_ge_010": bool(ari_state >= 0.10),
        }
        print(f"CROSS_ARM {a1} vs {a2}: n_match={len(i1):,} (in S1-S4: {ok.sum():,}) "
              f"ARI_4way={ari_state:.5f} ARI_S1S2={ari_s1s2:.5f} rawK_ARI={ari_raw:.5f} "
              f"V={cross['pairs'][f'{a1}_vs_{a2}']['cramers_v_4x4']:.5f}")
        print(f"   enrichment (rows={a1} S1..S4, cols={a2} S1..S4):\n{np.round(enrich, 3)}", flush=True)

    (OUT / "s6_confounders.json").write_text(json.dumps(conf, indent=1))
    (OUT / "s6_crossarm.json").write_text(json.dumps(cross, indent=1))
    print("WROTE s6_confounders.json & s6_crossarm.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
