"""Shared fakes. Everything here is synthetic (toy reports and streams written for the tests); no run data is used."""
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from oversight import config as C          # noqa: E402
from oversight.jev import JEVClient        # noqa: E402
from oversight.log import EventLog         # noqa: E402
from oversight.state import RunState       # noqa: E402

FAKE_KEY = "tsk-TEST-SECRET-0123456789"


class FakeClock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, s):
        self.t += s


class FakeJEV:
    """Transport: answers noul questions from a dict (key -> p) and the choice 'verdict' from self.verdict.
    Can be told to fail with a list of statuses / exceptions first."""

    def __init__(self, probs=None, verdict="accept", fail=()):
        self.probs = dict(probs or {})
        self.verdict = verdict
        self.fail = list(fail)
        self.requests = []

    def __call__(self, url, headers, body, timeout):
        req = json.loads(body)
        self.requests.append({"url": url, "headers": headers, "body": req})
        if self.fail:
            f = self.fail.pop(0)
            if isinstance(f, Exception):
                raise f
            return f, json.dumps({"detail": "synthetic failure"}).encode()
        ans = {}
        for k, q in req["questions"].items():
            if q["type"] == "noul":
                ans[k] = {"type": "noul", "noul": self.probs.get(k, 0.9 if not k.startswith(("assum", "devia",
                          "expansion", "circular", "premature", "lost", "waste")) else 0.1)}
            else:
                ch = list(q["criteria"])
                ans[k] = {"type": "choice", "choice": self.verdict, "confidence": 0.8,
                          "probabilities": {c: (0.8 if c == self.verdict else 0.2 / (len(ch) - 1)) for c in ch}}
        return 200, json.dumps({"model": req["model"], "answers": ans,
                                "usage": {"input_tokens": len(body) // 4, "output_tokens": 10}}).encode()


class FakeRunner:
    def __init__(self, replies=None):
        self.replies = list(replies or [])
        self.prompts = []

    def __call__(self, prompt, session_id=None, purpose=""):
        self.prompts.append({"prompt": prompt, "session_id": session_id, "purpose": purpose})
        r = self.replies.pop(0) if self.replies else {"verdict": "no_drift", "summary": "ok"}
        if isinstance(r, Exception):
            raise r
        return {"text": json.dumps(r) if isinstance(r, dict) else r, "session_id": "sess-1", "input_tokens": 100,
                "output_tokens": 20, "cost_usd": 0.01, "latency_s": 0.1}


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def log(tmp_path):
    return EventLog(tmp_path / "logs", "toy_run", "arm2v", "cfghash", "codever")


@pytest.fixture
def state(tmp_path):
    return RunState(tmp_path / "state" / "toy_run.json")


def make_jev(fake, log=None, **cfg):
    jc = C.JEVCfg(**cfg)
    sleeps = []
    c = JEVClient(jc, key=FAKE_KEY, transport=fake, sleep=sleeps.append, log=log)
    c.sleeps = sleeps
    return c


# ── synthetic toy transcript (Claude Code transcript JSONL shape) ──
def toy_transcript(brief="Run 2D classification on the toy particle stack J5 and report classes.",
                   outputs=("Queued J7 (class_2D) from J5", "J7 status: completed; 50 classes")):
    lines = [{"type": "user", "message": {"role": "user", "content": brief}}]
    for i, out in enumerate(outputs):
        tid = f"toolu_{i}"
        lines.append({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": tid, "name": "Bash", "input": {"command": f"cs step {i}"}}]}})
        lines.append({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tid, "content": out}]}})
    lines.append({"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "text", "text": "J7 completed with 50 classes."}]}})
    return [json.dumps(l) for l in lines]
