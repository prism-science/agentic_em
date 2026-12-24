#!/usr/bin/env python3
"""
Resumable, atomic, multi-stream transfer of Hfx. volcanii cryo-EM dataset
from source-server.example.org to PRISM /mnt/cryosparc-data/raw/Hfx_volcanii_240917_Krios/
via a running CPU-only PRISM pod (zero local disk staging, no credentials copied).
"""
import argparse
import base64
import json
import os
import queue
import shlex
import subprocess
import sys
import threading
import time
from collections import deque

KCFG = "<HOME>/.kube/cluster-oidc.yaml"
KUBECTL = "<HOME>/.local/bin/kubectl"
NS = "diffuse"
POD = "actl-ws-<user>-het1-transfer-548cb8f7fd-zc2q5"
SRC_HOST = "<source-host>"
SRC_BASE = "<LOCAL_EM_ARCHIVE>/240917_Krios"
DST_BASE = "/mnt/cryosparc-data/raw/Hfx_volcanii_240917_Krios"
LOG_DIR = "<AGENTIC_EM_ROOT>/EXPT_HET1/.transfer"

SENDER_CODE = r"""
import os, struct, sys

base = sys.argv[1]
buf_size = 4 * 1024 * 1024
manifest = sys.stdin.buffer.read().decode("utf-8").splitlines()
out = sys.stdout.buffer

for line in manifest:
    if not line:
        continue
    sz_s, rel = line.split("\t", 1)
    expected = int(sz_s)
    path = os.path.join(base, rel)
    actual = os.path.getsize(path)
    if actual != expected:
        sys.stderr.write(f"SIZE_CHANGE {rel}: {actual} != {expected}\n")
        sys.exit(2)
    rel_b = rel.encode("utf-8")
    out.write(struct.pack("<IQ", len(rel_b), actual))
    out.write(rel_b)
    sent = 0
    with open(path, "rb") as fp:
        while sent < actual:
            chunk = fp.read(buf_size)
            if not chunk:
                raise EOFError(f"Short read on {path}: {sent}/{actual}")
            out.write(chunk)
            sent += len(chunk)
out.write(struct.pack("<IQ", 0, 0))
out.flush()
"""

RECEIVER_CODE = r"""
import os, struct, sys

base = sys.argv[1]
buf_size = 4 * 1024 * 1024
inp = sys.stdin.buffer

def read_exact(n):
    chunks = []
    rem = n
    while rem > 0:
        c = inp.read(rem)
        if not c:
            raise EOFError(f"Unexpected EOF with {rem} bytes left")
        chunks.append(c)
        rem -= len(c)
    return b"".join(chunks)

while True:
    hdr = read_exact(12)
    name_len, fsize = struct.unpack("<IQ", hdr)
    if name_len == 0 and fsize == 0:
        break
    rel = read_exact(name_len).decode("utf-8")
    dst = os.path.join(base, rel)
    tmp = dst + ".part"
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    rem = fsize
    with open(tmp, "wb") as fp:
        while rem > 0:
            chunk = inp.read(min(buf_size, rem))
            if not chunk:
                raise EOFError(f"Unexpected EOF writing {rel}, {rem} bytes left")
            fp.write(chunk)
            rem -= len(chunk)
    actual = os.path.getsize(tmp)
    if actual != fsize:
        os.unlink(tmp)
        raise RuntimeError(f"Written size mismatch {rel}: {actual} != {fsize}")
    os.replace(tmp, dst)
    sys.stdout.write(f"OK\t{fsize}\t{rel}\n")
    sys.stdout.flush()
"""


def b64_py_cmd(code, *args):
    b64 = base64.b64encode(code.encode("utf-8")).decode("ascii")
    quoted_args = " ".join(shlex.quote(a) for a in args)
    return f"python3 -u -c 'import base64; exec(base64.b64decode(\"{b64}\"))' {quoted_args}"


def log(msg):
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    line = f"{ts} {msg}"
    print(line, flush=True)
    with open(os.path.join(LOG_DIR, "run.log"), "a") as fp:
        fp.write(line + "\n")


def ssh_cmd(remote_cmd, cipher=None):
    cmd = ["ssh", "-o", "BatchMode=yes", "-o", "ServerAliveInterval=30",
           "-o", "ServerAliveCountMax=6", "-T"]
    if cipher:
        cmd += ["-c", cipher]
    cmd += [SRC_HOST, remote_cmd]
    return cmd


def kexec_cmd(remote_args, interactive=False):
    cmd = [KUBECTL, "--kubeconfig", KCFG, "-n", NS, "exec"]
    if interactive:
        cmd.append("-i")
    cmd += [POD, "--"] + remote_args
    return cmd


def build_manifest():
    """Build exact manifest of movies, XMLs, gains, and docs on <source-host>."""
    py = f"""
import glob, os
base = {SRC_BASE!r}
entries = []
for p in sorted(glob.glob(os.path.join(base, "Images-Disc1/GridSquare*/Data/*_fractions.tiff"))):
    entries.append(("movie", os.path.getsize(p), os.path.relpath(p, base)))
for p in sorted(glob.glob(os.path.join(base, "Images-Disc1/GridSquare*/Data/*.xml"))):
    entries.append(("xml", os.path.getsize(p), os.path.relpath(p, base)))
for p in sorted(glob.glob(os.path.join(base, "GainsBackup2024-09-17/*"))):
    if os.path.isfile(p):
        entries.append(("gain", os.path.getsize(p), os.path.relpath(p, base)))
for fn in ["CollectionSummary_SouzaDP_240917_Krios_DPS3p2.docx", "EpuSession.dm"]:
    p = os.path.join(base, fn)
    if os.path.isfile(p):
        entries.append(("doc", os.path.getsize(p), fn))
gains = sorted(glob.glob(os.path.join(base, "Images-Disc1/GridSquare*/Data/*_gain.tiff")))
if gains:
    entries.append(("gain_tiff", os.path.getsize(gains[0]), os.path.relpath(gains[0], base)))
for kind, sz, rel in entries:
    print(f"{{kind}}\\t{{sz}}\\t{{rel}}")
"""
    out = subprocess.check_output(ssh_cmd(b64_py_cmd(py)), text=True)
    items = []
    for line in out.splitlines():
        if not line.strip():
            continue
        kind, sz_s, rel = line.split("\t", 2)
        dst_rel = "GainsBackup2024-09-17/EPU_hourly_gain_ref_5760x4092.tiff" if kind == "gain_tiff" else rel
        items.append((kind, int(sz_s), rel, dst_rel))
    return items


def get_remote_files():
    """Return {relpath: size} currently on PRISM destination (excluding .part)."""
    py = f"""
import os
base = {DST_BASE!r}
if os.path.isdir(base):
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d != ".transfer"]
        for f in files:
            if f.endswith(".part"):
                continue
            p = os.path.join(root, f)
            try:
                print(f"{{os.path.getsize(p)}}\\t{{os.path.relpath(p, base)}}")
            except OSError:
                pass
"""
    out = subprocess.check_output(kexec_cmd(["python3", "-c", py]), text=True)
    have = {}
    for line in out.splitlines():
        if not line.strip():
            continue
        sz_s, rel = line.split("\t", 1)
        have[rel] = int(sz_s)
    return have


def clean_remote_parts():
    subprocess.run(
        kexec_cmd(["bash", "-c", f"mkdir -p '{DST_BASE}/.transfer' && find '{DST_BASE}' -name '*.part' -delete"]),
        check=True
    )


def transfer_small_files(small_items, have):
    """Transfer all non-movie files (XMLs, Gains, docs, 1 gain tiff) via tar."""
    missing = [it for it in small_items if have.get(it[3]) != it[1]]
    if not missing:
        log(f"Small files: all {len(small_items)} already present and verified.")
        return

    normal = [it for it in missing if it[0] != "gain_tiff"]
    gain_tiff = [it for it in missing if it[0] == "gain_tiff"]

    if normal:
        tot_b = sum(it[1] for it in normal)
        log(f"Transferring {len(normal)} small files ({tot_b/1e6:.1f} MB) via tar stream...")
        file_list = "\n".join(it[2] for it in normal) + "\n"
        t0 = time.time()
        p_in = subprocess.Popen(
            ssh_cmd(f"tar -C {shlex.quote(SRC_BASE)} -cf - -T -", cipher="aes128-gcm@openssh.com"),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE
        )
        p_out = subprocess.Popen(
            kexec_cmd(["tar", "--no-same-owner", "--no-same-permissions", "-C", DST_BASE, "-xf", "-"], interactive=True),
            stdin=p_in.stdout
        )
        p_in.stdout.close()
        def feed_tar():
            p_in.stdin.write(file_list.encode("utf-8"))
            p_in.stdin.close()
        ft = threading.Thread(target=feed_tar, daemon=True)
        ft.start()
        rc_out = p_out.wait()
        rc_in = p_in.wait()
        ft.join(timeout=5)
        if rc_in != 0 or rc_out != 0:
            raise RuntimeError(f"Small files tar transfer failed: in={rc_in} out={rc_out}")
        dt = time.time() - t0
        log(f"Small files tar done in {dt:.1f}s ({(tot_b/1e6)/max(dt,0.1):.1f} MB/s)")

    for _, sz, src_rel, dst_rel in gain_tiff:
        log(f"Transferring canonical hourly gain TIFF -> {dst_rel} ({sz/1e6:.1f} MB)...")
        src = f"{SRC_BASE}/{src_rel}"
        dst = f"{DST_BASE}/{dst_rel}"
        p_in = subprocess.Popen(
            ssh_cmd(f"cat {shlex.quote(src)}", cipher="aes128-gcm@openssh.com"),
            stdout=subprocess.PIPE
        )
        p_out = subprocess.Popen(
            kexec_cmd(["bash", "-c", f"mkdir -p {shlex.quote(os.path.dirname(dst))} && cat > {shlex.quote(dst + '.part')} && mv {shlex.quote(dst + '.part')} {shlex.quote(dst)}"], interactive=True),
            stdin=p_in.stdout
        )
        p_in.stdout.close()
        if p_out.wait() != 0 or p_in.wait() != 0:
            raise RuntimeError("Failed transferring canonical hourly gain TIFF")


def write_status(state):
    tmp = os.path.join(LOG_DIR, "status.json.tmp")
    dst = os.path.join(LOG_DIR, "status.json")
    with open(tmp, "w") as fp:
        json.dump(state, fp, indent=2)
    os.replace(tmp, dst)


def run_movie_pass(pass_num, missing_movies, total_movies, total_movie_bytes, already_count, already_bytes, workers, batch_size):
    # Interleave across GridSquares so workers hit different directories evenly
    by_gs = {}
    for it in missing_movies:
        gs = it[2].split("/")[1] if "/" in it[2] else ""
        by_gs.setdefault(gs, []).append(it)
    interleaved = []
    gs_lists = list(by_gs.values())
    idx = 0
    while True:
        added = False
        for lst in gs_lists:
            if idx < len(lst):
                interleaved.append(lst[idx])
                added = True
        if not added:
            break
        idx += 1

    # Queue batches of `batch_size` files (~20 files = ~5.8 GB per stream)
    q = queue.Queue()
    for i in range(0, len(interleaved), batch_size):
        q.put(interleaved[i:i + batch_size])

    n_workers = min(workers, q.qsize())
    lock = threading.Lock()
    done_count = already_count
    done_bytes = already_bytes
    pass_bytes = 0
    pass_count = 0
    t_start = time.time()
    recent = deque()
    errors = []
    stop_monitor = threading.Event()

    def monitor():
        while not stop_monitor.wait(15):
            now = time.time()
            with lock:
                while recent and now - recent[0][0] > 60:
                    recent.popleft()
                win_bytes = sum(b for _, b in recent)
                win_dt = max(now - recent[0][0], 1.0) if len(recent) >= 2 else max(now - t_start, 1.0)
                roll_mb_s = (win_bytes / 1e6) / win_dt if win_bytes else 0.0
                avg_mb_s = (pass_bytes / 1e6) / max(now - t_start, 1.0)
                rem_bytes = total_movie_bytes - done_bytes
                rate = (win_bytes / win_dt) if win_bytes > 500e6 else (pass_bytes / max(now - t_start, 1.0))
                eta_h = (rem_bytes / rate) / 3600 if rate > 0 else -1
                pct = 100.0 * done_bytes / total_movie_bytes if total_movie_bytes else 100.0
                state = {
                    "state": "RUNNING",
                    "pass": pass_num,
                    "workers": n_workers,
                    "batches_remaining": q.qsize(),
                    "movies_done": done_count,
                    "movies_total": total_movies,
                    "tb_done": round(done_bytes / 1e12, 4),
                    "tb_total": round(total_movie_bytes / 1e12, 4),
                    "pct": round(pct, 2),
                    "rolling_mb_s": round(roll_mb_s, 1),
                    "avg_mb_s": round(avg_mb_s, 1),
                    "eta_hours": round(eta_h, 2) if eta_h >= 0 else None,
                    "batch_errors": len(errors),
                    "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            write_status(state)
            log(f"progress pass={pass_num}: {done_count}/{total_movies} movies ({pct:.1f}%, {done_bytes/1e12:.3f}/{total_movie_bytes/1e12:.3f} TB) | roll={roll_mb_s:.1f} MB/s avg={avg_mb_s:.1f} MB/s | ETA={eta_h:.2f} h | batches_left={q.qsize()} errs={len(errors)}")

    mon_t = threading.Thread(target=monitor, daemon=True)
    mon_t.start()

    sender_remote = b64_py_cmd(SENDER_CODE, SRC_BASE)

    def run_batch(wid, batch):
        nonlocal done_count, done_bytes, pass_bytes, pass_count
        payload = "\n".join(f"{sz}\t{src_rel}" for _, sz, src_rel, _ in batch) + "\n"
        sender_cmd = ssh_cmd(sender_remote, cipher="aes128-gcm@openssh.com")
        recv_cmd = kexec_cmd(["python3", "-u", "-c", RECEIVER_CODE, DST_BASE], interactive=True)

        p_in = subprocess.Popen(sender_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        p_out = subprocess.Popen(recv_cmd, stdin=p_in.stdout, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        p_in.stdout.close()

        def feed():
            try:
                p_in.stdin.write(payload.encode("utf-8"))
                p_in.stdin.close()
            except BrokenPipeError:
                pass
        feeder = threading.Thread(target=feed, daemon=True)
        feeder.start()

        for line in p_out.stdout:
            line = line.strip()
            if line.startswith("OK\t"):
                _, sz_s, _ = line.split("\t", 2)
                sz = int(sz_s)
                now = time.time()
                with lock:
                    done_count += 1
                    done_bytes += sz
                    pass_bytes += sz
                    pass_count += 1
                    recent.append((now, sz))

        out_err = p_out.stderr.read()
        rc_out = p_out.wait()
        in_err = p_in.stderr.read().decode("utf-8", errors="replace")
        rc_in = p_in.wait()
        feeder.join(timeout=5)
        if rc_in != 0 or rc_out != 0:
            msg = f"worker {wid} batch ({len(batch)} files): rc_in={rc_in} rc_out={rc_out} in_err={in_err.strip()[:160]} out_err={out_err.strip()[:160]}"
            with lock:
                errors.append(msg)
            log("WARN " + msg)
            time.sleep(5)

    def worker_fn(wid):
        time.sleep(wid * 0.25)
        while True:
            try:
                batch = q.get_nowait()
            except queue.Empty:
                return
            try:
                run_batch(wid, batch)
            except Exception as ex:
                msg = f"worker {wid} exception: {ex}"
                with lock:
                    errors.append(msg)
                log("WARN " + msg)
                time.sleep(5)
            finally:
                q.task_done()

    threads = [threading.Thread(target=worker_fn, args=(i,)) for i in range(n_workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    stop_monitor.set()
    mon_t.join(timeout=5)
    dt = time.time() - t_start
    log(f"pass {pass_num} ended in {dt/60:.1f} min: +{pass_count} movies (+{pass_bytes/1e9:.1f} GB, avg {(pass_bytes/1e6)/max(dt,1):.1f} MB/s), batch_errors={len(errors)}")


def main():
    os.environ["PATH"] = "<HOME>/.local/bin:" + os.environ.get("PATH", "/usr/bin:/bin")
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--batch-size", type=int, default=20)
    ap.add_argument("--passes", type=int, default=6)
    args = ap.parse_args()

    os.makedirs(LOG_DIR, exist_ok=True)
    log(f"=== Starting Hfx. volcanii transfer (workers={args.workers}, batch_size={args.batch_size}, passes={args.passes}) ===")
    log(f"Source: {SRC_HOST}:{SRC_BASE}")
    log(f"Dest:   {POD}:{DST_BASE}")

    items = build_manifest()
    manifest_path = os.path.join(LOG_DIR, "manifest.tsv")
    with open(manifest_path, "w") as fp:
        for kind, sz, src_rel, dst_rel in items:
            fp.write(f"{kind}\t{sz}\t{src_rel}\t{dst_rel}\n")

    movies = [it for it in items if it[0] == "movie"]
    small = [it for it in items if it[0] != "movie"]
    total_movie_bytes = sum(it[1] for it in movies)
    log(f"Manifest built: {len(movies)} movies ({total_movie_bytes/1e12:.3f} TB) + {len(small)} metadata/XML/gain files ({sum(it[1] for it in small)/1e6:.1f} MB)")

    clean_remote_parts()
    have = get_remote_files()
    log(f"Pre-existing verified files on PRISM: {len(have)}")

    transfer_small_files(small, have)

    for p in range(1, args.passes + 1):
        clean_remote_parts()
        have = get_remote_files()
        missing_small = [it for it in small if have.get(it[3]) != it[1]]
        if missing_small:
            transfer_small_files(small, have)
            have = get_remote_files()

        missing_movies = [it for it in movies if have.get(it[3]) != it[1]]
        already_count = len(movies) - len(missing_movies)
        already_bytes = sum(it[1] for it in movies if have.get(it[3]) == it[1])
        if not missing_movies:
            break
        log(f"pass {p} start: {len(missing_movies)} movies remaining ({(total_movie_bytes - already_bytes)/1e12:.3f} TB)")
        run_movie_pass(p, missing_movies, len(movies), total_movie_bytes, already_count, already_bytes, args.workers, args.batch_size)
        time.sleep(5)

    # Final exact verification
    clean_remote_parts()
    have = get_remote_files()
    missing_all = [it for it in items if have.get(it[3]) != it[1]]
    movies_ok = sum(1 for it in movies if have.get(it[3]) == it[1])
    small_ok = sum(1 for it in small if have.get(it[3]) == it[1])

    p_m = subprocess.Popen(
        kexec_cmd(["bash", "-c", f"cat > {shlex.quote(DST_BASE + '/.transfer/manifest.tsv')}"], interactive=True),
        stdin=subprocess.PIPE
    )
    with open(manifest_path, "rb") as fp:
        p_m.stdin.write(fp.read())
    p_m.stdin.close()
    p_m.wait()

    if not missing_all:
        write_status({
            "state": "COMPLETE",
            "movies_done": movies_ok,
            "movies_total": len(movies),
            "small_done": small_ok,
            "small_total": len(small),
            "tb_total": round(total_movie_bytes / 1e12, 4),
            "completed_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        log(f"COMPLETE: all {movies_ok}/{len(movies)} movies and {small_ok}/{len(small)} metadata/XML/gain files verified by exact byte size!")
        sys.exit(0)
    else:
        write_status({
            "state": "INCOMPLETE",
            "movies_done": movies_ok,
            "movies_total": len(movies),
            "small_done": small_ok,
            "small_total": len(small),
            "missing_count": len(missing_all),
            "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        log(f"INCOMPLETE: {len(missing_all)} files still missing/mismatched ({movies_ok}/{len(movies)} movies, {small_ok}/{len(small)} small). Re-run to resume.")
        sys.exit(1)


if __name__ == "__main__":
    main()
