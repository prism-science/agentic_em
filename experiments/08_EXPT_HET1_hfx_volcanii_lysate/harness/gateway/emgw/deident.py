"""De-identification alias layer for EXPT_HET1 (`no_context` runs).

CryoSPARC project P6 (`AgenticEM - Dataset 2`, `/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-dataset-2`)
and raw hardlink directory (`/mnt/cryosparc-data/raw/dataset_2`) are ALREADY neutral and free of
organism, author, paper, or sample-type strings. This layer provides defense-in-depth aliasing
(`/project`, `/data/movies`, `DATASET_2`) and outbound leak scanning for all `no_context` runs,
blocking paper/author/factor/species-hint tokens from ever reaching the agent, monitor, or validators.
"""
from __future__ import annotations

import re

ALIASES: list[tuple[str, str]] = [
    ("/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-dataset-2", "/project"),
    ("/mnt/cryosparc-data/raw/dataset_2", "/data/movies"),
    ("/mnt/cryosparc-data/raw/Hfx_volcanii_240917_Krios", "/data/movies"),
    ("AgenticEM - Dataset 2", "DATASET_2"),
]

# Tokens that must NEVER appear in rendered no_context run dirs, de-identified gateway output,
# or no_context monitor/validator snapshots and steering notes.
# Note: EPU movie filenames legitimately contain acquisition date "20240917"; use negative lookbehind
# (?<!20)240917 in regex so the session directory date "240917" is flagged without false-positiving
# on standard EPU timestamps.
BANNED = [
    "Souza", "Diorge", "diorge", "DPS3", "aBL3",
    "cryoPRISM", "May et al", "EMD-76336", "EMD-76337", "76336", "76337",
    "12DM", "EMPIAR-13232", "EMPIAR-13235", "EMD-72030", "9PYC",
    "s44318-026-00918-6", "pnas.2521210123", "2026.02.22.707292",
    "AMPKγ-HPF", "AMPKgamma-HPF",
    "full_context", "guidance_library",
    "Hfx_volcanii_240917_Krios", "CS-agenticem-dataset-2", "AgenticEM - Dataset 2",
]

# Additional species/factor-hint tokens forbidden in rendered no_context prompt templates (checked by render_runs.py).
# Not included in live runtime BANNED because a no_context agent can legitimately discover ribosomes, thermosome,
# HVO_2384 (from the unbiased whole proteome FASTA), or hibernation states directly from the data!
TEMPLATE_ONLY_BANNED = [
    "70S", "50S", "30S", "disome", "thermosome", "proteasome", "ribosomal_proteins",
    "HVO_2384", "hibernat",
]

_OUT = sorted(ALIASES, key=lambda kv: -len(kv[0]))
_IN = sorted(((v, k) for k, v in ALIASES if "Hfx_volcanii" not in k), key=lambda kv: -len(kv[0]))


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


_BANNED_PARTS = [re.escape(b) for b in sorted(set(BANNED), key=len, reverse=True)] + [r"(?<!20)240917"]
_BANNED_RE = re.compile("|".join(_BANNED_PARTS), re.I)
_TPL_PARTS = _BANNED_PARTS + [re.escape(b) for b in sorted(set(TEMPLATE_ONLY_BANNED), key=len, reverse=True)]
_TPL_BANNED_RE = re.compile("|".join(_TPL_PARTS), re.I)


def scan(text: str) -> list[str]:
    """Return runtime-banned tokens present in text (safe for live agent/monitor/validator output)."""
    return sorted({m.group(0) for m in _BANNED_RE.finditer(text or "")})


def scan_template(text: str) -> list[str]:
    """Return all banned + species-hint tokens present in static no_context templates."""
    return sorted({m.group(0) for m in _TPL_BANNED_RE.finditer(text or "")})
