"""Pull the remaining Section-8 progress-curve maps, read-only, for the peptide milestone.

Section 8's "peptide resolved" milestone needs peptide Q on EVERY scoreable map on an arm's progress
curve (out/s8_produced.json 'all'), not just the delivered ones. Nine of the nineteen are already in
eval_rep1/maps/ from the Section 1b/2 and produced-tier pulls; this fetches the other ten.

Method is pull_maps.py's, unchanged: half maps only (that is all the Q-score needs -- the full map is
(A+B)/2, built downstream), chunked `cat` over `kubectl exec` into cryosparc-master-0, sha256 verified
per file. Read-only: nothing on PRISM is written, moved or deleted.

Out: eval_rep1/maps/<key>/ + out/s8_maps.json

Run from EXPT_2/:  python3 eval_rep1/scripts/s8_pull_maps.py [--dry]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

E = Path("eval_rep1")
KC = os.path.expanduser("~/.kube/cluster-oidc.yaml")
PD = "/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2"
ENV = {**os.environ, "KUBECONFIG": KC}
CH = 64 << 20
DRY = "--dry" in sys.argv[1:]


def sh(cmd: str) -> str:
    a = ["kubectl", "-n", "diffuse", "exec", "cryosparc-master-0", "--", "sh", "-c", cmd]
    return subprocess.run(a, stdin=subprocess.DEVNULL, capture_output=True, env=ENV).stdout.decode()


def targets() -> list[tuple[str, str, str]]:
    """(key, arm, uid) for every curve map not already pulled COMPLETELY.

    The test is two half-map files present, NOT the directory existing. An aborted pull leaves a
    directory holding a truncated file, and keying off the directory would skip it -- which happened
    on 2026-12-06: arm2_J486 was left with a 16.5 MB half_A and no half_B, and the rerun passed over
    it. A truncated map scores silently, so this must fail toward re-pulling. Each file's sha256 is
    checked against PRISM below regardless, which catches truncation within a present pair.
    """
    d = json.load(open(E / "out" / "s8_produced.json"))
    out = []
    for arm in ("arm1", "arm2", "arm3"):
        for x in d[arm]["all"]:
            k = f"{arm}_{x['uid']}"
            dst = E / "maps" / k
            mrc = sorted(dst.glob("*half_*.mrc")) if dst.is_dir() else []
            if len(mrc) < 2:
                out.append((k, arm, x["uid"]))
    return out


def main() -> int:
    # MERGE, do not overwrite: out/s8_maps.json is the index of every curve map on disk, and a run
    # that pulls one map must not erase the other eighteen. (It did on 2026-12-06, leaving a 1-entry
    # index after a single re-pull.) Entries for maps already complete are rebuilt below, so the
    # index is always the full picture regardless of which maps this invocation actually fetched.
    f_idx = E / "out" / "s8_maps.json"
    rec = json.load(open(f_idx)) if f_idx.exists() else {}
    d_all = json.load(open(E / "out" / "s8_produced.json"))
    for arm in ("arm1", "arm2", "arm3"):
        for x in d_all[arm]["all"]:
            k = f"{arm}_{x['uid']}"
            dst = E / "maps" / k
            mrc = sorted(q.name for q in dst.glob("*half_*.mrc")) if dst.is_dir() else []
            if len(mrc) >= 2:
                rec[k] = {"arm": arm, "job": x["uid"], "files": mrc, "source": "prism (read-only)"}
    tg = targets()
    print(f"{len(tg)} map(s) to pull\n")
    for key, arm, uid in tg:
        # the job dir holds several volumes; take only the two half maps of the final iteration
        ls = sh(f"ls -1 {PD}/{uid} 2>/dev/null | grep -E 'half_[AB]\\.mrc$' | sort").split()
        halves = [f for f in ls if "_volume_map_half_" in f] or ls
        if len(halves) < 2:
            print(f"  {key}: no half maps found in {uid}, skipped")
            rec[key] = {"arm": arm, "job": uid, "files": [], "error": "no half maps"}
            continue
        halves = halves[-2:]
        dst = E / "maps" / key
        if not DRY:
            dst.mkdir(parents=True, exist_ok=True)
        got = []
        for f in halves:
            want = sh(f"sha256sum {PD}/{uid}/{f}").split()[0]
            o = dst / f
            if o.exists():
                import hashlib
                h = hashlib.sha256(o.read_bytes()).hexdigest()
                if h == want:
                    print(f"  {key}/{f}: already present, sha256 OK")
                    got.append(f)
                    continue
            if DRY:
                print(f"  {key}/{f}: would pull")
                got.append(f)
                continue
            n = int(sh(f"stat -c %s {PD}/{uid}/{f}").strip() or 0)
            with open(o, "wb") as fh:
                for off in range(0, n, CH):
                    # byte-granular skip/count with a 4M BLOCK SIZE. `bs=1` makes this a byte-at-a-
                    # time read (~64 M syscalls per chunk) and is unusably slow. Same form as pull_maps.py.
                    a = ["kubectl", "-n", "diffuse", "exec", "cryosparc-master-0", "--", "sh", "-c",
                         f"dd if={PD}/{uid}/{f} iflag=skip_bytes,count_bytes "
                         f"skip={off} count={min(CH, n - off)} bs=4M 2>/dev/null"]
                    subprocess.run(a, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.DEVNULL, env=ENV)
            import hashlib
            h = hashlib.sha256(o.read_bytes()).hexdigest()
            ok = h == want
            print(f"  {key}/{f}: {o.stat().st_size / 1e6:.1f} MB sha256 {'OK' if ok else 'MISMATCH'}")
            if not ok:
                raise SystemExit(f"{key}/{f}: sha256 mismatch, aborting")
            got.append(f)
        rec[key] = {"arm": arm, "job": uid, "files": got, "source": "prism (read-only)"}
    if not DRY:
        json.dump(rec, open(E / "out" / "s8_maps.json", "w"), indent=1)
        print(f"\n-> {E}/out/s8_maps.json ({len(rec)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
