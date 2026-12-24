"""Structured JSONL event logging (PLAN.md §7).

One file per event family per run: validation.jsonl, monitor.jsonl, oversight_calls.jsonl, service.jsonl.
Every record carries ts, run, arm, config hash and code version so post-hoc analysis can answer when/where/why/cost.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import threading
from pathlib import Path

FAMILIES = ("validation", "monitor", "oversight_calls", "service")
_PKG = Path(__file__).resolve().parent


def code_version() -> str:
    """sha256 over this package's and the hooks' source, so a log can be tied to exact code."""
    h = hashlib.sha256()
    files = sorted(_PKG.glob("*.py")) + sorted((_PKG.parent / "hooks").glob("ov-*"))
    for f in files:
        if f.is_file() and not f.is_symlink():
            h.update(f.name.encode())
            h.update(f.read_bytes())
    return h.hexdigest()[:16]


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


class EventLog:
    def __init__(self, log_dir: str | Path, run: str, arm: str, config_hash: str, version: str | None = None):
        self.dir = Path(log_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.base = {"run": run, "arm": arm, "config": config_hash, "code": version or code_version()}
        self._lock = threading.Lock()

    def emit(self, family: str, event: str, **fields) -> dict:
        if family not in FAMILIES:
            raise ValueError(f"unknown log family {family!r}")
        rec = {"ts": now_iso(), "family": family, "event": event, **self.base, **fields}
        line = json.dumps(rec, default=str, sort_keys=False)
        with self._lock, open(self.dir / f"{family}.jsonl", "a") as f:
            f.write(line + "\n")
        return rec

    def read(self, family: str) -> list[dict]:
        p = self.dir / f"{family}.jsonl"
        if not p.exists():
            return []
        return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


class NullLog(EventLog):
    """For tests that do not care about logs."""

    def __init__(self):
        self.records: list[dict] = []
        self.base = {"run": "test", "arm": "test", "config": "-", "code": "-"}
        self._lock = threading.Lock()

    def emit(self, family, event, **fields):
        rec = {"family": family, "event": event, **fields}
        self.records.append(rec)
        return rec

    def read(self, family):
        return [r for r in self.records if r["family"] == family]
