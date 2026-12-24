#!/usr/bin/env python3
"""Cross-arm particle overlap (Jaccard) across e1_arm2m, e2_arm2m, and e2x final consensus stacks."""
import json
import re
from itertools import combinations
import numpy as np
from scipy.spatial import cKDTree

E = "<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1"


def stem(p):
    s = p.split("/")[-1]
    s = re.sub(r"^\d{3,}_", "", s)
    return re.sub(r"(_patch_aligned.*|_denoised.*|_doseweighted.*)?\.mrc$", "", s)


L = {}
for arm in ("e1_arm2m", "e2_arm2m", "e2x"):
    z = np.load(f"{E}/work/s5/loc_{arm}.npz")
    ps = z["psize"].astype(float)
    sh = z["shape"].astype(float)
    if not np.all(ps > 0):
        ps = np.full(len(ps), 0.91)
    xA, yA = z["x"] * ps, z["y"] * ps
    m = {u: stem(str(p)) for u, p in zip(z["u"], z["upath"])}
    mic = np.array([m[u] for u in z["mic_uid"]])
    L[arm] = dict(mic=mic, xA=xA, yA=yA, n=len(mic),
                  shape=np.unique(sh, axis=0).tolist(), psize=np.unique(z["psize"]).tolist())
    print(arm, L[arm]["n"], "mics", len(set(mic)), "example", mic[0], flush=True)


def match(a, b, r):
    A, B = L[a], L[b]
    n = 0
    ia, ib = {}, {}
    for i, k in enumerate(A["mic"]):
        ia.setdefault(k, []).append(i)
    for i, k in enumerate(B["mic"]):
        ib.setdefault(k, []).append(i)
    for k in ia.keys() & ib.keys():
        pa = np.c_[A["xA"][ia[k]], A["yA"][ia[k]]]
        pb = np.c_[B["xA"][ib[k]], B["yA"][ib[k]]]
        da, ja = cKDTree(pb).query(pa, distance_upper_bound=r)
        db, jb = cKDTree(pa).query(pb, distance_upper_bound=r)
        ok = np.isfinite(da)
        n += int(np.sum(ok & (jb[np.minimum(ja, len(pb) - 1)] == np.arange(len(pa)))))
    return n


out = {"r_match_A": 37.5, "pairs": {}}
for a, b in combinations(L, 2):
    rr = {}
    for r in (20.0, 37.5, 60.0):
        m = match(a, b, r)
        rr[str(r)] = {"matched": m, "jaccard": m / (L[a]["n"] + L[b]["n"] - m)}
    out["pairs"][f"{a}-{b}"] = {"n_a": L[a]["n"], "n_b": L[b]["n"], **rr}
    print(a, b, {k: round(v["jaccard"], 3) for k, v in rr.items()}, flush=True)

json.dump(out, open(f"{E}/out/s5_jaccard.json", "w"), indent=1)
print(f"WROTE {E}/out/s5_jaccard.json")
