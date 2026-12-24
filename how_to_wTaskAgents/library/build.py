#!/usr/bin/env python3
"""Render units.yaml into the reference docs that go into a run directory.

    python3 build.py                      -> build/by_topic/ and build/by_tool/
    python3 build.py --exclude-kinds observation,finding
    python3 build.py --ids                 append [unit-id] tags, for editing

Two renderings of the same units, because they serve different readers:

  by_topic/   one doc per processing area (P05_particle_picking.md, ...).
              This is what you inline into a task specialist's agent file --
              a specialist that owns picking wants everything about picking,
              whatever tool it is done with.
  by_tool/    one doc per tool or job type (template_picker.md, relion.md,
              ...). Useful as a lookup, and as the seed for a specialist
              organised around one tool rather than one area.

Both are emitted from the identical unit list, so they cannot disagree: the
build fails if either drops a unit, duplicates one, or alters its text.

Copy the files you want into <run>/guidance/ and point CLAUDE.md at them.
"""
import argparse
import hashlib
import json
import re
import shutil
from collections import OrderedDict
from pathlib import Path

import yaml

HERE = Path(__file__).parent
KINDS = {"context", "principle", "reference", "rationale", "diagnostic",
         "pitfall", "tool", "observation", "finding", "literature"}
# Guard rule 1: the library is reference knowledge, not a procedure. A unit in
# the imperative reads as an order and the agent stops reasoning about it.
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
        assert not IMPERATIVE.match(first), (
            f"{u['id']}: imperative voice -- rewrite as description: {first[:60]}")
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
                  ids, charter, "Reference notes by processing area")


def render_by_tool(topics, units, ids, charter):
    return _multi(group(units, lambda u: u["tool"]),
                  tool_title, lambda t: f"{slug(t) or 'general'}.md",
                  ids, charter, "Reference notes by tool")


FORMS = OrderedDict([("by_topic", render_by_topic), ("by_tool", render_by_tool)])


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
                "forms": {}}

    for form, fn in FORMS.items():
        files = fn(topics, units, a.ids, charter)
        got, total = [], 0
        for rel, (md, used) in files.items():
            p = out / form / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(md)
            got += used
            total += words(md)
        assert sorted(got) == want, f"{form}: unit coverage mismatch"
        flat = " ".join("\n".join(md for md, _ in files.values()).split())
        for u in units:
            c = flat.count(body(u, False))
            assert c == 1, f"{form}: unit {u['id']} text appears {c}x"
        scaffold = total - unit_words - charter_words
        manifest["forms"][form] = {"files": {r: u for r, (_, u) in files.items()},
                                   "total_words": total, "scaffold_words": scaffold}
        print(f"{form:9s} files={len(files):3d} words={total:6d} scaffold={scaffold:4d}  OK")

    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"{len(units)} units ({unit_words} words) + charter ({charter_words} words) -> {out}/")


if __name__ == "__main__":
    main()
