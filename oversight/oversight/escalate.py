"""LLM reasoning calls used by the validator (escalation) and the monitor (stage 2).

The runner is injectable. The default runs a separate headless Claude Code session on the host (same pinned model as
the arms, same account per PI decision Q3), with no tools, in an empty working directory, so it cannot read anything
but the prompt it is given. Flags marked LIVE-VERIFY in RUNNING.md must be checked on the pinned Claude Code version.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path
from typing import Callable, Protocol

from .config import LLMCfg


class LLMError(Exception):
    pass


class Runner(Protocol):
    def __call__(self, prompt: str, session_id: str | None = None, purpose: str = "") -> dict: ...
    # returns {"text", "session_id", "input_tokens", "output_tokens", "cost_usd", "latency_s"}


class ClaudeRunner:
    def __init__(self, cfg: LLMCfg, workdir: str | Path, log=None, run: Callable = subprocess.run):
        self.cfg, self.workdir, self.log, self._run = cfg, Path(workdir), log, run
        self.workdir.mkdir(parents=True, exist_ok=True)

    def argv(self, session_id: str | None) -> list[str]:
        a = [self.cfg.claude_bin, "-p", "--model", self.cfg.model, "--output-format", "json",
             "--tools", "", "--strict-mcp-config", "--setting-sources", ""]   # LIVE-VERIFY on pinned version
        if session_id:
            a += ["--resume", session_id]
        return a

    def __call__(self, prompt, session_id=None, purpose=""):
        t0 = time.monotonic()
        try:
            r = self._run(self.argv(session_id), input=prompt, capture_output=True, text=True,
                          timeout=self.cfg.timeout_s, cwd=str(self.workdir))
        except subprocess.TimeoutExpired:
            self._log(purpose, ok=False, error="timeout", latency_s=round(time.monotonic() - t0, 3))
            raise LLMError("LLM timeout") from None
        lat = round(time.monotonic() - t0, 3)
        if r.returncode != 0:
            self._log(purpose, ok=False, error=f"exit {r.returncode}: {r.stderr[-300:]}", latency_s=lat)
            raise LLMError(f"claude exited {r.returncode}")
        try:
            d = json.loads(r.stdout)
        except ValueError:
            self._log(purpose, ok=False, error="non-JSON output", latency_s=lat)
            raise LLMError("non-JSON claude output") from None
        u = d.get("usage") or {}
        out = {"text": d.get("result", ""), "session_id": d.get("session_id"),
               "input_tokens": int(u.get("input_tokens", 0)) + int(u.get("cache_read_input_tokens", 0))
               + int(u.get("cache_creation_input_tokens", 0)),
               "output_tokens": int(u.get("output_tokens", 0)),
               "cost_usd": float(d.get("total_cost_usd") or 0.0), "latency_s": lat, "usage": u}
        self._log(purpose, ok=not d.get("is_error"), latency_s=lat, session_id=out["session_id"],
                  input_tokens=out["input_tokens"], output_tokens=out["output_tokens"], cost_usd=out["cost_usd"])
        if d.get("is_error"):
            raise LLMError("claude reported an error")
        return out

    def _log(self, purpose, **f):
        if self.log is not None:
            self.log.emit("oversight_calls", "llm_call", service="claude", model=self.cfg.model, purpose=purpose, **f)


def parse_json_obj(text: str) -> dict:
    """First top-level JSON object in the text (LLMs sometimes wrap it in prose or a code fence)."""
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    cands = [m.group(1)] if m else []
    start = text.find("{")
    while start != -1:
        depth, instr, esc, end = 0, False, False, None
        for i in range(start, len(text)):
            ch = text[i]
            if instr:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    instr = False
                continue
            if ch == '"':
                instr = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        if end is None:
            break
        cands.append(text[start:end])
        start = text.find("{", end)
    for c in cands:
        try:
            d = json.loads(c)
            if isinstance(d, dict):
                return d
        except ValueError:
            continue
    raise LLMError("no JSON object in LLM reply")


ESCALATION_PROMPT = """You are an independent reviewer of one task report in an automated cryo-EM processing run.
You did not do the work and you are not the orchestrator. Decide only whether this specialist's report should be
accepted as it stands or sent back to the specialist with specific fixes.

Automated checks were inconclusive or failed. Their findings:
{findings}

Everything you may use is below as JSON: the brief the specialist was given, its role, the run's access rules, its final
report, and an evidence digest of its own tool calls and outputs.
{state}

Reply with one JSON object and nothing else:
{{"verdict": "accept" | "revise" | "unresolved", "feedback": "<if revise: concrete fixes for the specialist; if
unresolved: what the orchestrator should check>", "rationale": "<one or two sentences>"}}"""


class Escalator:
    def __init__(self, runner: Runner, log=None):
        self.runner, self.log = runner, log

    def review(self, state: dict, findings: list[str]) -> dict:
        prompt = ESCALATION_PROMPT.format(findings="\n".join(f"- {f}" for f in findings) or "- (none)",
                                          state=json.dumps(state, indent=1)[:400000])
        out = self.runner(prompt, None, "validator_escalation")
        try:
            d = parse_json_obj(out["text"])
        except LLMError:
            d = {"verdict": "unresolved", "feedback": "", "rationale": "unparseable reply"}
        v = d.get("verdict")
        if v not in ("accept", "revise", "unresolved"):
            v = "unresolved"
        return {"verdict": v, "feedback": str(d.get("feedback", ""))[:4000],
                "rationale": str(d.get("rationale", ""))[:1000], "usage": {k: out.get(k) for k in
                ("input_tokens", "output_tokens", "cost_usd", "latency_s")}}
