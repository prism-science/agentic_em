"""De-identification alias layer (EXPT_2 only).

EXPT_2 withholds how these data were processed. An accession number is a clean
retrieval key into the model's own pretraining memory, so the dataset must be
unrecognisable *by lookup* even though it stays recognisable by inspection.

The underlying storage is NOT renamed: EXPT_2 reads the same CryoSPARC project
and the same raw directory as EXPT_1, so the starting material is identical
rather than merely equivalent (PI decision). De-identification therefore happens
at the surface the agent sees, in two directions:

  outbound (gateway -> agent)   real path/title  ->  neutral alias
  inbound  (agent -> gateway)   neutral alias    ->  real path/title

Both directions matter. Outbound alone would leak nothing but would break the
agent the moment it pasted a path back; inbound alone would leave the accession
on every `cs job` response.

Why this is needed, concretely - verified 2026-11-30 against the live project:

    cs job J1  ->  params_set.blob_paths   = /mnt/cryosparc-data/raw/EMPIAR-10853/20210311*.tif
                   params_set.gainref_path = /mnt/cryosparc-data/raw/EMPIAR-10853/CountRef_...mrc
    project title                          = 'AgenticEM_processing - EMPIAR 10853, v2'
    project dir                            = .../CS-agenticem-processing-empiar-10853-v2

Every one of those reaches the agent through ordinary, permitted calls.

Scope and honest limits
-----------------------
This maps *strings we know about*. It is a necessary layer, not a sufficient
one, and it is deliberately paired with two others:
  - the pod sandbox binds the data at the neutral path (so the real path is not
    merely hidden but absent from the agent's namespace);
  - an acceptance test greps the agent-visible surface for the banned tokens.
If a future CryoSPARC version returns the project directory in a field this
module does not walk, the grep test is what catches it. Keep that test.
"""
from __future__ import annotations

import re

# Real -> neutral. Order matters: longest/most specific first, so that a path
# that contains another mapped path is rewritten once, at its longest match.
ALIASES: list[tuple[str, str]] = [
    ("/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2", "/project"),
    ("/mnt/cryosparc-data/raw/EMPIAR-10853", "/data/movies"),
    ("AgenticEM_processing - EMPIAR 10853, v2", "X2_C14"),
]

# Tokens that must never reach the agent by any route. The acceptance test and
# render_runs.py both use this list; keep it as the single definition.
BANNED = [
    "EMPIAR", "10853", "EMD-24896", "24896", "7S8L",
    "Cao", "Nature", "ZINC", "ZINC-3573", "agenticem", "AgenticEM",
    "empiar-10853", "2.45",
]

_OUT = sorted(ALIASES, key=lambda kv: -len(kv[0]))
_IN = sorted(((v, k) for k, v in ALIASES), key=lambda kv: -len(kv[0]))


def outbound(text: str) -> str:
    """Rewrite real identifiers to neutral aliases on their way to the agent."""
    if not text:
        return text
    for real, alias in _OUT:
        text = text.replace(real, alias)
    return text


def inbound(text: str) -> str:
    """Rewrite neutral aliases back to real paths on their way to the server."""
    if not text:
        return text
    for alias, real in _IN:
        text = text.replace(alias, real)
    return text


def outbound_obj(obj):
    """Recursively rewrite every string in a JSON-shaped structure (outbound)."""
    if isinstance(obj, str):
        return outbound(obj)
    if isinstance(obj, dict):
        return {outbound_obj(k): outbound_obj(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return type(obj)(outbound_obj(v) for v in obj)
    return obj


def inbound_obj(obj):
    if isinstance(obj, str):
        return inbound(obj)
    if isinstance(obj, dict):
        return {inbound_obj(k): inbound_obj(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return type(obj)(inbound_obj(v) for v in obj)
    return obj


_BANNED_RE = re.compile("|".join(re.escape(b) for b in sorted(set(BANNED), key=len, reverse=True)), re.I)


def scan(text: str) -> list[str]:
    """Return the banned tokens present in text. Used by the acceptance tests and
    by the gateway's own outbound self-check."""
    return sorted({m.group(0) for m in _BANNED_RE.finditer(text or "")})
