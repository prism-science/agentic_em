#!/usr/bin/env python3
"""Rebuild out/scores_long.tsv deterministically from per-section *_rows.tsv files."""
from __future__ import annotations

import csv
import re
from pathlib import Path

E = Path("eval_rep1")
T = E / "out" / "scores_long.tsv"
PARTS = [
    "fsc_rows.tsv", "s1b_rows.tsv", "s2_rows.tsv", "rsr_rows.tsv", "s2r_rows.tsv",
    "s34_rows.tsv", "s5_rows.tsv", "s7_rows.tsv", "s8_rows.tsv", "s9_rows.tsv",
]
HEAD = ["arm", "replicate", "map_job", "metric", "value", "method", "source_file"]


def norm(r):
    r = list(r)
    r[0] = re.sub(r"_rep\d+$", "", r[0])
    return r


def main() -> int:
    rows, seen = [], set()
    for p in PARTS:
        f = E / "out" / p
        if not f.exists():
            print(f"{p}: absent, skipped")
            continue
        rs = list(csv.reader(open(f), delimiter="\t"))
        if rs and rs[0] == HEAD:
            rs = rs[1:]
        added = 0
        for r in rs:
            if len(r) != 7:
                raise SystemExit(f"{p}: expected 7 cols, got {len(r)}: {r[:3]}")
            r = norm(r)
            if r[0] == "arm":
                continue
            k = tuple(r[:4])
            if k in seen:
                continue
            seen.add(k)
            rows.append(r)
            added += 1
        print(f"{p}: +{added} rows")
    rows.sort(key=lambda r: (r[3], r[0], r[2]))
    with open(T, "w", newline="") as f:
        csv.writer(f, delimiter="\t", lineterminator="\n").writerows([HEAD] + rows)
    print(f"\n-> {T}: {len(rows)} rows, {len({r[3] for r in rows})} metrics, {len({r[0] for r in rows})} arms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
