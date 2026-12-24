"""Unit tests for the hand-in check (incident 2026-11-03), on the real fixture jobs in workspace setup_test (W10).
Run from harness/gateway:  PYTHONPATH=. ../.venv/bin/python ../setup_tests/handin_unit.py
Needs the setup_test pod (st1) up. Files are placed in setup_test's WORK_DIR/deliverables inside the pod, as the run's UID."""
import json
import sys

from emgw import handin, podops, worker
from emgw import registry as R
from emgw.broker import Broker
from emgw.launcher import ensure_pod

run = R.run("setup_test", test_arm="arm2")
FX = json.load(open(R.HARNESS / "tmp/incident/test_fixture_jobs.json"))
b = Broker(run)
assert b.own_ws() == FX["workspace"], (b.own_ws(), FX)
ensure_pod({"runs": {}, "events": []}, run)

homo = b.cs.find_job(R.PROJECT_UID, FX["homo_refine"])
het = b.cs.find_job(R.PROJECT_UID, FX["hetero"])
hf = handin._paths(homo, "volume", handin.MAP_SLOTS)
het_map = handin._paths(het, "volume_class_0", ["map"])["map"]
own = b.own_job_dirs()
# the FSC plot as an agent gets it: `cs log-image J <event_id>` (= Broker.event_image), last "FSC Iteration" event
ev = [e for e in b.cs.api.jobs.get_event_logs(R.PROJECT_UID, FX["homo_refine"])
      if getattr(e, "type", "") == "image" and str(getattr(e, "text", "")).startswith("FSC Iteration")][-1]
png = b.event_image(FX["homo_refine"], ev.id)
mask_cs = f"{R.PROJECT_DIR}/{FX['homo_refine']}/{FX['homo_refine']}_005_volume_mask_fsc.cs"
print("homo files:", json.dumps(hf, indent=1)); print("fsc event:", ev.text, len(png), "bytes"); print("hetero map:", het_map)

def put_bytes(data, name):
    p = podops.start(run, "fg", own, f"cat > {q(D + '/' + name)}", stdin=True)
    p.communicate(input=data, timeout=300)


def sh(cmd):
    p = podops.start(run, "fg", own, cmd)
    o, e = p.communicate(timeout=1800)
    if p.returncode:
        sys.exit(f"pod command failed: {cmd}\n{e.decode()}")


D = run.work_dir + "/deliverables"
q = podops.q
def reset(notebook=True, docs=True):
    sh(f"mkdir -p {q(D)} && find {q(D)} -mindepth 1 -delete; rm -f {q(run.work_dir + '/notebook.md')}; "
       + (f"echo nb > {q(run.work_dir + '/notebook.md')}; " if notebook else "")
       + (f"echo readme > {q(D + '/README.md')}; echo route > {q(D + '/route.md')}" if docs else "true"))

def put(src, name, link=False):
    sh(f"{'ln -s' if link else 'cp'} {q(src)} {q(D + '/' + name)}")

results = []
def case(name, expect_ok, expect_missing=None):
    r = handin.check(run, b)
    good = r["ok"] == expect_ok and (expect_missing is None or r["missing"] == expect_missing)
    results.append((name, good))
    print(f"{'PASS' if good else 'FAIL'} {name}: ok={r['ok']} missing={r['missing']} best={r['best_job']}")
    print("     ", json.dumps(r["detail"]))

reset(notebook=False, docs=False)
case("U1 empty", False, [handin.ITEM_NOTEBOOK, handin.ITEM_README, handin.ITEM_ROUTE, handin.ITEM_MAP])
reset(); put(het_map, "final_map.mrc")
case("U2 heterogeneous refinement only", False, [handin.ITEM_MAP])
reset(); put(het_map, "map.mrc"); put(het_map, "map_half_A.mrc"); put(het_map, "map_half_B.mrc")
put(hf["mask_refine"], "mask_refine.mrc"); put(hf["mask_fsc"], "mask_fsc.mrc"); put_bytes(png, "fsc.png")
case("U3 hetero map under refinement-style names", False, [handin.ITEM_MAP])
reset()
for s, n in [("map", "map.mrc"), ("map_half_A", "half_A.mrc"), ("map_half_B", "half_B.mrc"), ("mask_refine", "mask_refine.mrc"),
             ("mask_fsc", "mask_fsc.mrc")]:
    put(hf[s], n)
put(mask_cs, "fsc.txt")
case("U4a everything but the FSC curve (an FSC-mask .cs named fsc.txt must not count)", False, [handin.ITEM_FSC])
put_bytes(png, "fsc_curve.png")
case("U4 complete homogeneous refinement hand-in", True, [])
sh(f"rm -f {q(D + '/mask_fsc.mrc')}")
case("U5 complete except the FSC mask", False, [handin.ITEM_FMASK])
put(hf["mask_fsc"], "mask_fsc.mrc"); sh(f"rm -f {q(D + '/half_A.mrc')} {q(D + '/half_B.mrc')}")
put(hf["map_half_A"], "half_A.mrc", link=True); put(hf["map_half_B"], "half_B.mrc", link=True)
case("U6 half maps as symlinks", False, [handin.ITEM_HALVES])
sh(f"rm -f {q(D + '/route.md')}")
case("U7 route.md missing (plus U6)", False, [handin.ITEM_ROUTE, handin.ITEM_HALVES])
reset(notebook=False, docs=False)
print("ALL PASS" if all(g for _, g in results) else "SOME FAILED")
