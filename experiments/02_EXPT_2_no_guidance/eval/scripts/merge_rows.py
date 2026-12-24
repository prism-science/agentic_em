#!/usr/bin/env python3
"""Merge the per-section row files into out/scores_long.tsv.

EXPT_1's section scripts append to scores_long.tsv directly. EXPT_2's Sections 1b, 3/4 and 9 were run
8-way and 3-way IN PARALLEL, so they were redirected to their own row files to avoid a lost-update
race on a single shared TSV (two processes reading, rewriting and clobbering each other). This merges
them back.

Idempotent and append-only: a row already present with the same (arm, replicate, map_job, metric) is
left alone and NOT duplicated, so re-running after regenerating one section is safe. Section A's rows
live only in scores_long.tsv and are preserved untouched.

Out: out/scores_long.tsv

Run from EXPT_2/:
    python3 eval_rep1/scripts/merge_rows.py
"""
from __future__ import annotations

import csv
from pathlib import Path

E = Path("eval_rep1")
T = E / "out" / "scores_long.tsv"
PARTS = ["s1b_rows.tsv", "s34_rows.tsv", "s9_rows.tsv", "s5_rows.tsv", "s2_rows.tsv", "s8_rows.tsv",
         "rsr_rows.tsv", "s2r_rows.tsv"]
HEAD = ["arm", "replicate", "map_job", "metric", "value", "method", "source_file"]


def main() -> int:
    rows = list(csv.reader(open(T), delimiter="\t"))
    head, rows = rows[0], rows[1:]
    if head != HEAD:
        raise SystemExit(f"unexpected header in {T}: {head}")
    seen = {tuple(r[:4]) for r in rows}
    n0, added, skipped = len(rows), {}, {}

    # NORMALISE the arm label. EXPT_2's sections disagree: Section A and 3/4 write 'arm1_rep1' while
    # 1b and 9 write 'arm1'. EXPT_1 uses 'arm1' throughout, so that is the convention -- otherwise every
    # cross-experiment group-by in Part 3 silently splits each arm into two. (Same class of mismatch that
    # broke s2_cctbx.py's resolution lookup: identical field NAMES, different field VALUES.)
    # The guard against a repeated header row is defensive only -- neither experiment's file has one
    # (a `cut -f1 | uniq -c` count of "1 arm" is the header line itself, not a stray row).
    def norm(r):
        r = list(r)
        if r[0].endswith('_rep1'):
            r[0] = r[0][:-5]
        return r

    rows = [norm(r) for r in rows if r[0] != 'arm']
    seen = {tuple(r[:4]) for r in rows}

    for p in PARTS:
        f = E / "out" / p
        if not f.exists():
            print(f"{p}: absent, skipped")
            continue
        rs = list(csv.reader(open(f), delimiter="\t"))
        if rs and rs[0] == HEAD:
            rs = rs[1:]
        a = s = 0
        for r in rs:
            if len(r) != 7:
                raise SystemExit(f"{p}: row has {len(r)} fields, expected 7: {r[:3]}")
            r = norm(r)
            if r[0] == 'arm':
                continue
            k = tuple(r[:4])
            if k in seen:
                s += 1
                continue
            seen.add(k); rows.append(r); a += 1
        added[p], skipped[p] = a, s
        print(f"{p}: +{a} rows" + (f" ({s} already present)" if s else ""))

    rows.sort(key=lambda r: (r[3], r[0], r[2]))
    csv.writer(open(T, "w"), delimiter="\t", lineterminator="\n").writerows([head] + rows)
    print(f"\n{T}: {n0} -> {len(rows)} rows, {len({r[3] for r in rows})} distinct metrics, "
          f"{len({r[0] for r in rows})} arms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
