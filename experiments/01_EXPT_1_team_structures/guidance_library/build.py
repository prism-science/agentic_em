#!/usr/bin/env python3
"""Render the canonical guidance library into experiment arms.

Every arm = the identical charter + a partition of the same unit list, rendered
with different grouping and scaffolding. Unit text is emitted verbatim, so arms
differ only in grouping, ordering within groups, headings, list formatting and
(for multi-file arms) an index of file names. The build fails if any arm drops
or duplicates a unit, or if the charter differs between arms.

Arms:
  manuscript  one file, Methods-style prose paragraphs per topic
  tutorial    one file, numbered walkthrough per topic
  by_topic    one doc per problem area (+ charter.md, index.md)
  by_tool     one doc per tool / job type (+ charter.md, index.md); seeds for
              tool-expert specialists. Tools without a doc are not forbidden —
              the charter lets the orchestrator create specialists for them.

Usage:
  python build.py
  python build.py --exclude-kinds observation,finding,literature --out build_no_answers
  python build.py --ids        # append [unit-id] tags (debugging only)
"""
import argparse, hashlib, json, re, shutil
from collections import OrderedDict
from pathlib import Path

import yaml

HERE = Path(__file__).parent
KINDS = {"context", "principle", "reference", "rationale", "diagnostic",
         "pitfall", "tool", "observation", "finding", "literature"}
IMPERATIVE = re.compile(r"^(Run|Use|Set|Make|Build|Extract|Import|Select|Fix|Correct|Test|Inspect|Pool|Compute)\b")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def load(exclude):
    data = yaml.safe_load((HERE / "units.yaml").read_text())
    topics, allu = data["topics"], data["units"]
    ids = [u["id"] for u in allu]
    dup = {i for i in ids if ids.count(i) > 1}
    assert not dup, f"duplicate unit ids: {dup}"
    for u in allu:
        for f in ("id", "topic", "tool", "kind", "text"):
            assert u.get(f), f"{u.get('id')}: missing {f}"
        assert u["topic"] in topics, f"{u['id']}: unknown topic {u['topic']}"
        assert u["kind"] in KINDS, f"{u['id']}: unknown kind {u['kind']}"
        first = " ".join(u["text"].split())
        assert not IMPERATIVE.match(first), f"{u['id']}: imperative voice: {first[:40]}"
    # canonical order: by topic, then file order within topic
    order = {t: i for i, t in enumerate(topics)}
    allu = sorted(allu, key=lambda u: order[u["topic"]])
    return topics, [u for u in allu if u["kind"] not in exclude]


def body(u, show_ids):
    t = " ".join(u["text"].split())
    return f"{t} [{u['id']}]" if show_ids else t


def group(units, key):
    g = OrderedDict()
    for u in units:
        g.setdefault(key(u), []).append(u)
    return g


def tool_title(t):
    return "General context and principles" if t == "_general" else t


# ── renderers: return {relpath: (markdown, [unit ids])}; charter added later ──

def render_manuscript(topics, units, ids, charter):
    out = [charter, "# Image processing of EMPIAR-10853: reference account\n"]
    used = []
    for tid, us in group(units, lambda u: u["topic"]).items():
        out.append(f"## {topics[tid]}\n")
        out.append(" ".join(body(u, ids) for u in us) + "\n")
        used += [u["id"] for u in us]
    return {"manuscript.md": ("\n".join(out), used)}


def render_tutorial(topics, units, ids, charter):
    out = [charter, "# Walkthrough: what is known about processing EMPIAR-10853\n"]
    used = []
    for n, (tid, us) in enumerate(group(units, lambda u: u["topic"]).items()):
        out.append(f"## Part {n}: {topics[tid]}\n")
        out += [f"{i}. {body(u, ids)}" for i, u in enumerate(us, 1)]
        out.append("")
        used += [u["id"] for u in us]
    return {"tutorial.md": ("\n".join(out), used)}


def _multi(groups, title_fn, name_fn, ids, charter, index_title):
    files = {"charter.md": (charter, [])}
    idx = [f"# {index_title}\n"]
    for key, us in groups.items():
        name = name_fn(key)
        md = [f"# {title_fn(key)}\n"] + [f"- {body(u, ids)}" for u in us]
        files[name] = ("\n".join(md) + "\n", [u["id"] for u in us])
        idx.append(f"- `{name}` — {title_fn(key)}")
    files["index.md"] = ("\n".join(idx) + "\n", [])
    return files


def render_by_topic(topics, units, ids, charter):
    return _multi(group(units, lambda u: u["topic"]),
                  lambda t: topics[t], lambda t: f"{t}_{slug(topics[t])}.md",
                  ids, charter, "Guidance by problem area")


def render_by_tool(topics, units, ids, charter):
    return _multi(group(units, lambda u: u["tool"]),
                  tool_title, lambda t: f"{slug(t) or 'general'}.md",
                  ids, charter, "Guidance by tool")


ARMS = OrderedDict([("manuscript", render_manuscript), ("tutorial", render_tutorial),
                    ("by_topic", render_by_topic), ("by_tool", render_by_tool)])


def words(s):
    return len(s.split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exclude-kinds", default="")
    ap.add_argument("--out", default="build")
    ap.add_argument("--ids", action="store_true")
    a = ap.parse_args()
    exclude = {k for k in a.exclude_kinds.split(",") if k}
    assert exclude <= KINDS, f"unknown kinds: {exclude - KINDS}"
    topics, units = load(exclude)
    charter = (HERE / "charter.md").read_text().strip() + "\n"
    want = sorted(u["id"] for u in units)
    unit_words, charter_words = sum(words(body(u, False)) for u in units), words(charter)

    out = HERE / a.out
    shutil.rmtree(out, ignore_errors=True)
    manifest = {"excluded_kinds": sorted(exclude), "n_units": len(units),
                "unit_words": unit_words, "charter_words": charter_words,
                "charter_sha256": hashlib.sha256(charter.encode()).hexdigest(),
                "arms": {}}

    for arm, fn in ARMS.items():
        files = fn(topics, units, a.ids, charter)
        got, total = [], 0
        for rel, (md, used) in files.items():
            p = out / arm / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(md)
            got += used
            total += words(md)
        assert sorted(got) == want, f"{arm}: unit coverage mismatch"
        flat = " ".join("\n".join(md for md, _ in files.values()).split())
        for u in units:
            c = flat.count(body(u, False))
            assert c == 1, f"{arm}: unit {u['id']} text appears {c}x"
        assert flat.count(" ".join(charter.split())) == 1, f"{arm}: charter not exactly once"
        scaffold = total - unit_words - charter_words
        manifest["arms"][arm] = {"files": {r: u for r, (_, u) in files.items()},
                                 "total_words": total, "scaffold_words": scaffold}
        print(f"{arm:11s} files={len(files):3d} words={total:6d} scaffold={scaffold:4d}  OK")

    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"{len(units)} units ({unit_words} words) + charter ({charter_words} words) -> {out}/")


if __name__ == "__main__":
    main()
