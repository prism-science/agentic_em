"""Per-run persistent oversight state: one JSON file, atomic writes (tmp + fsync + os.replace).

Survives service restarts (e.g. after an account-gate freeze), so revision counters and the intervention lifecycle are
never reset mid-run (loop safety).
"""
from __future__ import annotations

import copy
import json
import os
import threading
from pathlib import Path


def _empty() -> dict:
    return {
        "briefs": {},             # tool_use_id -> {subagent_type, description, prompt, ts, agent_id?}
        "agent_tool": {},         # agent_id -> tool_use_id
        "revisions": {},          # agent_id -> number of revise decisions sent
        "attempts": {},           # agent_id -> number of validations run
        "finalized": {},          # agent_id -> final outcome
        "lead_notes": {},         # tool_use_id -> [text] (validator notes for the lead's next Agent result)
        "counts": {"validations": 0, "escalations": 0, "jev_failures": 0},
        "monitor": {
            "active_s": 0.0, "last_cp_active_s": 0.0, "frozen": False, "last_t": None,
            "checkpoints": 0, "final_checkpoints": 0, "lead_tool_calls": 0, "llm_session": None,
            "history": [],        # short summaries of past checkpoints (the monitor's own memory)
        },
        "interventions": [],      # see monitor.py
        "reference": None,        # {sha256, files}
    }


class RunState:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        if self.path.exists():
            self.data = json.loads(self.path.read_text())
            base = _empty()
            for k, v in base.items():          # forward-compatible: add missing keys
                self.data.setdefault(k, v)
            for k, v in base["monitor"].items():
                self.data["monitor"].setdefault(k, v)
        else:
            self.data = _empty()
            self.save()

    def save(self):
        with self.lock:
            tmp = self.path.with_suffix(self.path.suffix + ".tmp")
            with open(tmp, "w") as f:
                json.dump(self.data, f, indent=1, default=str)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)

    def snapshot(self) -> dict:
        with self.lock:
            return copy.deepcopy(self.data)
