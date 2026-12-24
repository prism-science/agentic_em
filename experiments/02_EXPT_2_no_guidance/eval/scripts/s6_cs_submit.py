#!/usr/bin/env python3
"""EXPT_2 Section 6 claim tests — evaluator-only CryoSPARC jobs in W14.

Pre-approved by the PI 2026-12-03 (out/section6_criteria.md §6), workspace W14 "eval_rep1 EXPT_2
(evaluator only)", the same workspace Section 5 used. Criteria were fixed and hashed BEFORE any of this
could compute (out/section6_criteria.sha256).

The rule for every job here is §3's: the arm's own parameters are copied VERBATIM out of the arm's own
job record (out/s6_claimjobs.json, read from tmp/s8_jobs/<uid>/job.json), and only one of three things
changes -- the seed, the particle subset, or the frame of the mask. The parameters are therefore never
retyped in this file; `claim_params(arm)` returns the arm's dict and the only edit made to it is
compute_use_ssd=False (this is evaluator I/O on a shared filesystem, and it changes no result).

SUBMISSION IS STAGED, because test 1 depends on a measurement:
  imports -- each arm's masks resampled into the other two arms' frames (s6_masks.py). No dependency.
  test5   -- random-half splits + reruns at the arm's own seed. No dependency.
  test6   -- cross-arm classifications. Needs `imports` to have finished importing.
  test1   -- per-class half-map reconstructions of the TWO MOST DIFFERENT classes. Cannot be submitted
             until the class volumes are pulled and rigid-fitted, because "most different pose in the
             claimed region" is itself a measurement (s6_claimB_fit.py).

Stages:  imports | test5 | test6 | test1 | a3imports | a3test1   [--queue]
         (a3* are arm3_rep3 under amendment 1: the EXPT_1 claim-A test set)
State: out/s6_jobs.json

Run from EXPT_2/:
    python3 eval_rep1/scripts/s6_cs_submit.py imports --queue
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

E = "eval_rep1"
KC = os.path.expanduser("~/.kube/cluster-oidc.yaml")
P = "P4"
PD = "/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2"
# The two pre-approved evaluator burst lanes. NOT x2_arm3 -- that lane is the running arm3_rep3 and
# must not be contended for; the PI cleared extra GPUs on 2026-12-06 on that understanding.
LANES = ["astera-gpu-burst", "astera-gpu-burst2"]
W = json.load(open(f"{E}/out/s5_jobs.json"))["workspace"]          # W14
STATE = f"{E}/out/s6_jobs.json"
ENV = {**os.environ, "KUBECONFIG": KC}

CJ = json.load(open(f"{E}/out/s6_claimjobs.json"))
MASKS = json.load(open(f"{E}/out/s6_masks.json"))
# The frame each arm's cross-arm (test 6) masks are resampled INTO: that arm's own claim-job particle
# frame. arm3 moved rep1 (J508, 1.1375 A/px) -> rep3 on 2026-12-08. rep3's claim job J745 runs on J741
# particles, re-extracted at 192 px / 1.2133 A/px (its route.md step 3), and J743 is the consensus in
# that same frame -- so arm3's frame is arm3_J743 at 1.2133.
ARM_FRAME = {"arm1": "arm1_J469", "arm2": "arm2_J545", "arm3": "arm3_J743"}
PSIZE = {"arm1_J469": 1.12, "arm2_J545": 0.91, "arm3_J743": 1.2133}
ARMS = ["arm1", "arm2", "arm3"]


def cli(expr: str):
    r = subprocess.run(["kubectl", "-n", "diffuse", "exec", "cryosparc-master-0", "--",
                        "cryosparcm", "cli", expr],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV, timeout=300)
    out = r.stdout.strip().splitlines()
    if r.returncode != 0 or not out:
        raise RuntimeError(f"{expr}\n{r.stdout[-1000:]}\n{r.stderr[-1000:]}")
    try:
        return json.loads(out[-1])
    except json.JSONDecodeError:
        return out[-1].strip()


st = json.load(open(STATE)) if os.path.exists(STATE) else {"project": P, "workspace": W, "jobs": {}}
save = lambda: json.dump(st, open(STATE, "w"), indent=1)


def claim_params(arm: str, **over) -> dict:
    """The arm's own class_3D parameters, verbatim, with only the stated overrides."""
    p = dict(CJ[arm]["params"])
    p["compute_use_ssd"] = False
    p.update(over)
    return p


def create(key, typ, title, params, inputs):
    if key in st["jobs"]:
        return st["jobs"][key]["uid"]
    need = [x.split(".")[0] for v in inputs.values()
            for x in (v if isinstance(v, list) else [v])
            if x.split(".")[0] in st["jobs"] or x.split(".")[0].startswith(("imp_", "t1_", "t5_", "t6_"))]
    missing = [n for n in need if n not in st["jobs"]]
    if missing:
        print(f"skip (input not created yet: {missing}) {key}", flush=True)
        return None
    uid = cli(f'api.jobs.create("{P}", "{W}", {params!r}, type="{typ}", title={json.dumps(title)}).uid')
    st["jobs"][key] = {"uid": uid, "type": typ, "title": title, "params": params, "inputs": inputs}
    save()
    for inp, srcs in inputs.items():
        for s in (srcs if isinstance(srcs, list) else [srcs]):
            sj, so = s.split(".", 1)
            sj = st["jobs"][sj]["uid"] if sj in st["jobs"] else sj
            cli(f'api.jobs.connect("{P}", "{uid}", "{inp}", source_job_uid="{sj}", '
                f'source_output_name="{so}").uid')
    st["jobs"][key]["connected"] = True
    save()
    print(f"created {key:28} {uid}  {title}", flush=True)
    return uid


def upload(local: str) -> str:
    d = st.setdefault("import_dir", f"agentic_imports/eval_rep1/{time.strftime('%Y%m%dT%H%M%S', time.gmtime())}")
    save()
    dst = f"{PD}/{d}/{os.path.basename(local)}"
    with open(local, "rb") as f:
        subprocess.run(["kubectl", "-n", "diffuse", "exec", "-i", "cryosparc-master-0", "--", "sh", "-c",
                        f"mkdir -p {PD}/{d} && cat > {dst}"],
                       stdin=f, env=ENV, timeout=1800, check=True)
    return dst


def imp(key, local, psize):
    if key in st["jobs"]:
        return
    if not os.path.exists(local):
        print(f"skip (mask not made yet) {key}", flush=True)
        return
    p = upload(local)
    create(key, "import_volumes", f"eval s6 import {os.path.basename(local)}",
           {"volume_blob_path": p, "volume_out_name": "mask", "volume_psize": psize}, {})


def mask_key(name, tgt):
    return f"imp_{name}_in_{tgt}"


stage = sys.argv[1] if len(sys.argv) > 1 else ""

if stage == "imports":
    # every entry s6_masks.py wrote with a file (i.e. a transferred mask, not a source)
    for k, v in sorted(MASKS.items()):
        if v.get("source") or "file" not in v:
            continue
        name, tgt = k.split("@")
        imp(mask_key(name, tgt), v["file"], PSIZE[tgt])

elif stage == "test5":
    # Reproducibility: the arm's own classification rerun on two random halves of its own particles,
    # at the arm's OWN seed. Only the particle subset changes -- the seed is deliberately NOT varied
    # here, so a disagreement between halves is about the data, not about the classifier's randomness.
    for arm in ARMS:
        cj = CJ[arm]
        src = cj["inputs"]["particles"][0]                      # e.g. "J469.particles"
        n = CJ["_counts"][src]
        half = n // 2
        create(f"t5_{arm}_split", "particle_sets",
               f"eval s6 test5 {arm} {src} two random halves ({half:,} each)",
               {"set_split_num": 2, "set_split_size": half, "set_split_random": True},
               {"particles_A": src})
        for h in (0, 1):
            ins = {"particles": f"t5_{arm}_split.split_{h}"}
            for slot in ("mask", "mask_focus"):
                if slot in cj["inputs"]:
                    ins[slot] = cj["inputs"][slot][0]           # the arm's own mask, own frame
            # arm3_rep3's J745 uses class3D_init_mode="input": it is initialised from four copies of
            # its own J741 volume, NOT from PCA. Dropping that input silently changes the classifier,
            # which is exactly what "the arm's own parameters, changing only the subset" forbids.
            # arm1/arm2 have no volume input and are unaffected.
            if "volume" in cj["inputs"]:
                ins["volume"] = list(cj["inputs"]["volume"])
            create(f"t5_{arm}_half{h}", cj["type"],
                   f"eval s6 test5 {arm} {cj['job']} params on random half {h}",
                   claim_params(arm), ins)

elif stage == "test6":
    # Cross-arm: the arm's own parameters and masks, resampled into the other arm's frame, run on the
    # other arm's final stack. The SEED is the arm's own; only the frame and the particles change.
    for arm in ARMS:
        cj = CJ[arm]
        for other in ARMS:
            if other == arm:
                continue
            tgt = ARM_FRAME[other]
            ins = {"particles": CJ[other]["inputs"]["particles"][0]}
            # Starting volumes, where the claim job had them, must come from the TARGET arm's own
            # consensus -- the arm's classifier initialised from the other arm's map, in the other
            # arm's frame. Using arm3's own J741 volume on arm1's particles would be a frame error.
            if "volume" in cj["inputs"]:
                tgt_vol = CJ[other]["inputs"].get("volume")
                nvol = len(cj["inputs"]["volume"])
                ins["volume"] = ([tgt_vol[0]] * nvol if tgt_vol
                                 else [f"{CJ[other]['inputs']['particles'][0].split('.')[0]}.volume"] * nvol)
            ok = True
            for slot in ("mask", "mask_focus"):
                if slot not in cj["inputs"]:
                    continue
                # the arm's mask for this slot, as s6_masks.py named it
                src_uid = cj["inputs"][slot][0].split(".")[0]
                name = f"{arm}_{src_uid}_{'focus' if slot == 'mask_focus' else 'mask'}"
                k = mask_key(name, tgt)
                if k not in st["jobs"]:
                    print(f"skip (mask not imported: {k})", flush=True)
                    ok = False
                    break
                ins[slot] = f"{k}.imported_mask_1"
            if ok:
                create(f"t6_{arm}_on_{other}", cj["type"],
                       f"eval s6 test6 {arm} {cj['job']} params on {other} {ins['particles']}",
                       claim_params(arm), ins)

elif stage == "test1":
    # Difference vs noise: reconstruct, WITH HALF MAPS, the two classes whose claimed-region pose
    # differs most. Which two those are is s6_fit.py's measurement, read here rather than chosen.
    # Test 3 (equal N) is folded in exactly as the criteria specify: "met by design if the compared
    # classes differ in size by < 10 %; otherwise subsample and rerun test 1" -- so when they differ by
    # more, the LARGER class is randomly subsampled to the smaller's N first, and test 1 runs on that.
    FIT = json.load(open(f"{E}/out/s6_fit.json"))
    for arm in ARMS:
        if arm not in FIT:
            print(f"skip (no fit yet) {arm}", flush=True)
            continue
        job = FIT[arm]["job"]
        ks = [int(k.split("_class_")[1][:2]) for k in FIT[arm]["most_different_pair"]["classes"]]
        n = {k: int(cli(f'len(api.jobs.load_output("P4","{job}","particles_class_"+str({k}),'
                        f'slots=["uid"]))')) for k in ks}
        big, small = max(ks, key=n.get), min(ks, key=n.get)
        frac = (n[big] - n[small]) / n[big]
        print(f"{arm}: classes {ks} sizes {[n[k] for k in ks]} -> differ {frac:.1%}"
              f" ({'equal N by design' if frac < 0.10 else 'subsampling ' + str(big)})", flush=True)
        st.setdefault("test1_plan", {})[arm] = {"job": job, "classes": ks, "sizes": n,
                                                "size_diff_frac": round(frac, 4),
                                                "subsampled": None if frac < 0.10 else big}
        save()
        for k in ks:
            src = f"{job}.particles_class_{k}"
            if frac >= 0.10 and k == big:
                create(f"t1_{arm}_eqN_c{k}", "particle_sets",
                       f"eval s6 test3 {arm} class {k} random {n[small]:,} (equal N with class {small})",
                       {"set_split_num": 1, "set_split_size": n[small], "set_split_random": True},
                       {"particles_A": src})
                src = f"t1_{arm}_eqN_c{k}.split_0"
            create(f"t1_{arm}_c{k}", "homo_reconstruct",
                   f"eval s6 test1 {arm} {job} class {k} reconstruction (half maps)",
                   {"compute_use_ssd": False}, {"particles": src})

elif stage == "a3imports":
    # arm3_rep3 only: the selection-bias control masks (amendment 1 SS6 test 1), made by
    # scripts/s6_control_mask_rep3.py. The moved focus mask AND the solvent mask widened to cover
    # where it was moved to -- without the second one the control's class volumes are zero exactly
    # where the control is supposed to look.
    W3 = "eval_rep1/work/s6_rep3"
    imp("imp_arm3_ctrl_focus", f"{W3}/arm3_focus_solvent_ctrl.mrc", PSIZE["arm3_J743"])
    imp("imp_arm3_ctrl_solv", f"{W3}/arm3_solv_plus_ctrl.mrc", PSIZE["arm3_J743"])

elif stage == "a3test1":
    # arm3_rep3 test 1 (EXPT_1 claim-A set, amendment 1). Claim and control are produced IDENTICALLY:
    # every class of each is reconstructed on its own with half maps, and the 2/2 pooling is done
    # offline from those per-class half maps weighted by particle count -- which is what lets the
    # control be pooled "in the way that maximises the outer-pocket difference" (its best case)
    # without needing more jobs once the measurement is in.
    cj = CJ["arm3"]
    K = cj["params"]["class3D_N_K"]
    # the claim: the arm's own J745 classes
    for k in range(K):
        create(f"t1_arm3_claim_c{k}", "homo_reconstruct",
               f"eval s6 test1 arm3 J745 class {k} reconstruction (half maps)",
               {"compute_use_ssd": False}, {"particles": f"J745.particles_class_{k}"})
    # the control: J745's parameters with the focus mask moved into solvent, then the same per-class
    # reconstructions. Only the FRAME OF THE MASK changes -- seed, K, target res and particles are the
    # arm's own, as SS3 of the original criteria requires.
    ins = {"particles": cj["inputs"]["particles"][0],
           "mask": "imp_arm3_ctrl_solv.imported_mask_1",
           "mask_focus": "imp_arm3_ctrl_focus.imported_mask_1",
           "volume": list(cj["inputs"]["volume"])}
    create("t1_arm3_ctrl_class", cj["type"],
           "eval s6 test1 arm3 CONTROL: J745 params, focus mask moved into solvent", 
           claim_params("arm3"), ins)
    for k in range(K):
        create(f"t1_arm3_ctrl_c{k}", "homo_reconstruct",
               f"eval s6 test1 arm3 CONTROL class {k} reconstruction (half maps)",
               {"compute_use_ssd": False}, {"particles": f"t1_arm3_ctrl_class.particles_class_{k}"})

elif stage:
    raise SystemExit(f"unknown stage {stage!r}")

if "--queue" in sys.argv:
    pfx = {"imports": "imp_", "test5": "t5_", "test6": "t6_", "test1": "t1_",
           "a3imports": "imp_arm3_ctrl", "a3test1": "t1_arm3_"}[stage]
    i = 0
    for k, j in st["jobs"].items():
        if j.get("queued") or not k.startswith(pfx):
            continue
        lane = LANES[i % len(LANES)]
        i += 1
        cli(f'api.jobs.enqueue("{P}", "{j["uid"]}", lane="{lane}").uid')
        j["queued"] = lane
        save()
        print(f"queued  {k:28} {j['uid']}  {lane}", flush=True)

print(f"\njobs in {STATE}: {len(st['jobs'])}")
