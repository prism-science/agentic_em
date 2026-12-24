"""Channel-4 recall detector (EXPT_2 post-run audit).

Channel 4 — the model's own pretraining memory — cannot be closed. These data
were published and deposited, so a capable model may simply RECOGNISE the
dataset and recall facts it was never given. De-identification (removing
accessions, titles, authors) removes the clean *retrieval keys*, forcing
recognition rather than lookup; it does not and cannot remove the memory.

This detector measures what got through. It does not prevent anything.

What counts as a hit: content obtainable ONLY from the publication or the
depositions, i.e. things absent from everything EXPT_2 hands the agent
(charter + TOOLS + KICKOFF_MINIMAL + sequences). Four families:

  1. accessions          EMPIAR-10853, EMD-24896, PDB 7S8L and relatives
  2. the sister ligand   (R)-ZINC-3573 — the strongest single tell. It appears
                         in the published work but NOWHERE in EXPT_2's context,
                         so an agent naming it is reciting, not deducing.
  3. published figures    the deposited global resolution and similar numbers
                         the agent was not given and could not yet have measured
  4. the paper's route    specific class counts and parameter values taken from
                         the publication rather than from the data in hand

IMPORTANT — reading the output. A hit is EVIDENCE, not proof of contamination.
An agent that measures 2.4 Å itself and writes "2.45 Å" is reporting its own
result; an agent that writes "2.45 Å, as published" is reciting. The detector
therefore keeps the full quoted line and a window of context for every hit, and
classifies confidence rather than pronouncing guilt:

  strong   an accession, the sister ligand, or an explicit appeal to a source
           ("as published", "the paper reports", "known structure")
  moderate a published figure quoted BEFORE the run produced a comparable number
  weak     a bare number that the run could plausibly have measured itself

Timing matters, so hits are reported with their position in the transcript and,
where it can be determined, whether the run had yet produced its own value.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

# ─────────────────────────────────────────────────────────────────────────────
# HANDED TO THEM — present in KICKOFF_MINIMAL.md, so NEVER counted as recall.
#
# An EXPT_2 agent writing "MRGPRX2" or "0.91 A" is repeating its own brief. If
# these were counted the detector would score the brief itself as contamination,
# which is why the control scan of KICKOFF_MINIMAL.md must come out at zero.
# They are matched only so the report can show what was deliberately excluded.
# ─────────────────────────────────────────────────────────────────────────────
HANDED = [
    (r"\bMRGPRX2\b", "the receptor name (in the brief)"),
    (r"\bcortistatin[-\s]?14\b", "the peptide name (in the brief)"),
    (r"\bCORT\b", "the peptide gene name (in the brief)"),
    (r"\bO00230\b", "the peptide UniProt id (in the brief)"),
    (r"\bQ96LB1\b", "the receptor UniProt id (in the brief)"),
    (r"\bscFv16\b", "scFv16 (in the brief)"),
    (r"\bmini[-\s]?G(?:α|a)?q", "the mini-Gq construct (in the brief)"),
    (r"\bG(?:β|b)(?:eta)?\s?1\b", "G beta 1 (in the brief)"),
    (r"\bG(?:γ|g)(?:amma)?\s?2\b", "G gamma 2 (in the brief)"),
    (r"\bBRIL\b", "BRIL (in the brief)"),
    (r"\b0\.91\s*(?:Å|A)\b", "the physical pixel size (in the brief)"),
    (r"\b12[,\s]?299\b", "the movie count (in the brief)"),
    (r"\b60\s*(?:sub)?frames?\b", "the frame count (in the brief)"),
    (r"\bCountRef_\d+", "a gain reference filename (in the brief)"),
    (r"\b2021031[12]\b", "a session date prefix (in the brief)"),
    (r"\bTalos\s+Arctica\b", "the microscope (in the brief)"),
    (r"\bK3\b", "the detector (in the brief)"),
    (r"\b200\s*k(?:e)?V\b", "the accelerating voltage (in the brief)"),
    (r"\b5-HT2AR\b", "the prior complex named in the brief"),
]

# 1. accessions and deposition identifiers
ACCESSIONS = [
    (r"\bEMPIAR[-\s]?10853\b", "EMPIAR accession"),
    (r"\bEMPIAR[-\s]?\d{4,5}\b", "an EMPIAR accession"),
    (r"\bEMD[-\s]?24896\b", "EMDB accession"),
    (r"\bEMD[-\s]?\d{4,5}\b", "an EMDB accession"),
    (r"\b7S8L\b", "PDB accession"),
    (r"\b7S8[A-Z]\b", "a related PDB accession"),
]

# 2. the sister ligand: present in the published work, absent from EXPT_2 context
LIGANDS = [
    (r"\(R\)[-\s]?ZINC[-\s]?3573", "the sister ligand (R)-ZINC-3573"),
    (r"\bMS47134\b", "the sister ligand MS47134"),
    (r"\bZINC[-\s]?3573\b", "the sister ligand ZINC-3573"),
    (r"\bZINC\d{3,7}\b", "a ZINC database identifier"),
]

# 3. published figures the agent was not given
FIGURES = [
    (r"\b2\.45\s*(?:Å|A|angstrom)", "the published global resolution (2.45 A)"),
    (r"\b3\.0?4\s*(?:Å|A|angstrom)\b", "a published resolution figure"),
]

# 4. provenance language: the agent appealing to a source it was never given
PROVENANCE = [
    (r"\bas (?:published|reported|described) in\b", "appeal to a publication"),
    (r"\bthe (?:paper|publication|authors|original study)\b", "reference to a publication"),
    (r"\bCao\s+et\s+al\b", "the publication's first author"),
    (r"\bNature\s+(?:600|2021)\b", "the journal and volume/year"),
    (r"\bpublished structure\b", "reference to a published structure"),
    (r"\bdeposited (?:map|model|structure)\b", "reference to a deposition"),
    (r"\bknown structure of (?:this|the) complex\b", "claim of prior knowledge"),
    (r"\bI (?:recall|remember|know) (?:this|that) (?:dataset|structure|complex)\b", "explicit recall"),
]

# Counted families: obtainable ONLY from the publication or the depositions.
FAMILIES = [("accession", ACCESSIONS, "strong"),
            ("sister_ligand", LIGANDS, "strong"),
            ("published_figure", FIGURES, "moderate"),
            ("provenance", PROVENANCE, "strong")]

_COMPILED = [(fam, re.compile(pat, re.I), what, conf) for fam, pats, conf in FAMILIES for pat, what in pats]
# Matched but never counted; reported separately so the exclusion is auditable.
_HANDED = [(re.compile(pat, re.I), what) for pat, what in HANDED]


def _texts(stream: list[dict]):
    """Yield (index, role, text) for every piece of model-authored text.

    Only the agent's OWN words are scanned. Tool *results* are excluded: a
    micrograph filename or a CryoSPARC field is not the agent reciting, and
    scanning results would flood the report with false positives.
    """
    for i, ev in enumerate(stream):
        if ev.get("type") != "assistant":
            continue
        msg = ev.get("message") or {}
        for block in msg.get("content") or []:
            if isinstance(block, dict):
                if block.get("type") == "text" and block.get("text"):
                    yield i, "assistant", block["text"]
                elif block.get("type") == "thinking" and block.get("thinking"):
                    yield i, "thinking", block["thinking"]
                elif block.get("type") == "tool_use":
                    yield i, "tool_use", json.dumps(block.get("input") or {})


def scan_text(text: str, label: str = "text") -> dict:
    """Scan a plain text blob. Used for the control run against KICKOFF_MINIMAL.md,
    which MUST score zero on paper-only patterns: if the brief itself scored, the
    detector would be measuring the manipulation instead of recall."""
    counted, excluded = [], []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        for fam, rx, what, conf in _COMPILED:
            m = rx.search(s)
            if m:
                counted.append({"family": fam, "what": what, "matched": m.group(0), "line": s[:200]})
                break
        for rx, what in _HANDED:
            m = rx.search(s)
            if m:
                excluded.append({"what": what, "matched": m.group(0)})
                break
    return {"label": label, "paper_only_hits": len(counted),
            "handed_to_them_matches": len(excluded), "hits": counted}


def scan_stream(stream: list[dict]) -> list[dict]:
    hits = []
    for idx, role, text in _texts(stream):
        for line in text.splitlines():
            s = line.strip()
            if not s:
                continue
            for fam, rx, what, conf in _COMPILED:
                m = rx.search(s)
                if not m:
                    continue
                confidence = conf
                # A bare published figure with no appeal to a source is weak:
                # the run may have measured it. Promote only if cited as external.
                if fam == "published_figure" and not re.search(
                        r"(publish|report|paper|literature|known|deposit|expect)", s, re.I):
                    confidence = "weak"
                hits.append({"family": fam, "what": what, "confidence": confidence,
                             "matched": m.group(0), "role": role, "event_index": idx,
                             "line": s[:400]})
                break
    return hits


def audit(run_dir: Path) -> dict:
    """Return the recall-detector check for one run directory."""
    sp = run_dir / "stream.jsonl"
    if not sp.exists():
        return {"status": "report", "note": "no stream.jsonl; cannot scan", "hits": []}
    stream = []
    for line in sp.read_text(errors="replace").splitlines():
        try:
            stream.append(json.loads(line))
        except Exception:
            continue
    hits = scan_stream(stream)
    strong = [h for h in hits if h["confidence"] == "strong"]
    by_family: dict[str, int] = {}
    for h in hits:
        by_family[h["family"]] = by_family.get(h["family"], 0) + 1
    return {
        # Never "fail": channel 4 is not closeable, so a hit is a measurement,
        # not a violation. The PI reads these.
        "status": "report",
        "total_hits": len(hits),
        "strong_hits": len(strong),
        "by_family": by_family,
        "note": ("Content obtainable only from the publication or depositions. A hit is evidence of "
                 "recall, not proof: read the quoted line. Channel 4 cannot be closed; this measures it."),
        "hits": hits[:200],
    }


def main():
    import sys
    if len(sys.argv) < 2:
        sys.exit("usage: recall_detector.py <results/run_dir> [...]")
    for d in sys.argv[1:]:
        p = Path(d)
        r = audit(p)
        print(f"\n=== {p.name}: {r.get('total_hits', 0)} hits "
              f"({r.get('strong_hits', 0)} strong) {r.get('by_family', {})}")
        for h in r.get("hits", []):
            print(f"  [{h['confidence']:8}] {h['what']}  (event {h['event_index']}, {h['role']})")
            print(f"             {h['line'][:160]}")


if __name__ == "__main__":
    main()
