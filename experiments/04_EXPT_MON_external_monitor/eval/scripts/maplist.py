"""Shared map list loader for EXPT_MON + EXPT_MON_wExplicitAdds evaluation."""
import json
from pathlib import Path

E = "<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1"
REF7S8L = "<AGENTIC_EM_ROOT>/EXPT_1_AG/reference/7S8L.cif"
MODEL = "<AGENTIC_EM_ROOT>/EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif"

_full = json.load(open(f"{E}/out/fullmaps.json"))
_poses = json.load(open(f"{E}/out/poses.json"))

MAPS = [
    ("ref_consensus", "consensus", "published", "EMD-24896",
     f"{E}/maps/published/h1.mrc", f"{E}/maps/published/h2.mrc", False, None),
    ("ref_local", "local", "published", "EMD-24896",
     f"{E}/maps/published/h1.mrc", f"{E}/maps/published/h2.mrc", False, None),
]

for _k in sorted(_full, key=lambda k: (0 if _full[k]["set"] == "consensus" else 1, k)):
    if _k not in _poses:
        continue
    _v = _full[_k]
    _p = _poses[_k]
    MAPS.append((
        _k, _v["set"], _v["arm"], _v["job"],
        _v["h1"], _v["h2"], bool(_p["flip"]), _p["model_pos"],
    ))
