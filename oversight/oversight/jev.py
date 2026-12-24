"""Thin JEV (TypeSafe systemone) client.

API as published in https://api.typesafe.ai/openapi.json (read 2026-12-07):
  POST /v1/systemone, Authorization: Bearer <key>, JSON {model, state (str|obj|list), questions{name: question}}
  questions: noul {type, instructions, criteria?{true,false}}; choice {type, instructions, criteria{name: desc}}
  200 -> {model, answers{name: {type:"noul", noul: p} | {type:"choice", choice, confidence, probabilities}}, usage
         {input_tokens, output_tokens}}; 400 {detail}; 422 validation error.
  Header TypeSafe-Danger-Zone-Long-Context: true for long context.
The key is read host-side from a file or $TYPESAFE_API_KEY; it is never logged, printed or put in an exception.
"""
from __future__ import annotations

import dataclasses as dc
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

from .config import JEVCfg

RETRYABLE = {408, 409, 425, 429, 500, 502, 503, 504}
Transport = Callable[[str, dict, bytes, float], tuple[int, bytes]]


class JEVError(Exception):
    def __init__(self, msg: str, status: int | None = None, retryable: bool = False):
        super().__init__(msg)
        self.status = status
        self.retryable = retryable


@dc.dataclass
class JEVResult:
    model: str
    answers: dict
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_s: float
    attempts: int
    long_context: bool

    def noul(self, key: str) -> float:
        a = self.answers.get(key)
        if not isinstance(a, dict) or a.get("type") != "noul" or not isinstance(a.get("noul"), (int, float)):
            raise JEVError(f"missing/invalid noul answer for {key!r}")
        p = float(a["noul"])
        if not 0.0 <= p <= 1.0:
            raise JEVError(f"noul answer for {key!r} out of range")
        return p


def load_key(cfg: JEVCfg) -> str:
    if cfg.key_file:
        p = Path(cfg.key_file).expanduser()
        if p.exists():
            k = p.read_text().strip()
            if k:
                return k
    k = os.environ.get("TYPESAFE_API_KEY", "").strip()
    if k:
        return k
    raise JEVError("no TypeSafe API key found (key_file or TYPESAFE_API_KEY)")


def urllib_transport(url: str, headers: dict, body: bytes, timeout: float) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


class JEVClient:
    def __init__(self, cfg: JEVCfg, key: str | None = None, transport: Transport | None = None,
                 sleep: Callable[[float], None] = time.sleep, log=None, clock: Callable[[], float] = time.monotonic):
        self.cfg = cfg
        self._key = key            # lazily loaded if None
        self.transport = transport or urllib_transport
        self.sleep = sleep
        self.log = log
        self.clock = clock

    def __repr__(self):
        return f"JEVClient(model={self.cfg.model!r}, key=<hidden>)"

    def _key_value(self) -> str:
        if self._key is None:
            self._key = load_key(self.cfg)
        return self._key

    def budget_chars(self) -> int:
        toks = self.cfg.long_context_tokens if self.cfg.long_context else self.cfg.max_context_tokens
        return int(toks * self.cfg.chars_per_token * 0.85)   # headroom for questions and JSON

    def ask(self, state, questions: dict, purpose: str, **log_fields) -> JEVResult:
        body = json.dumps({"model": self.cfg.model, "state": state, "questions": questions}).encode()
        long_ctx = self.cfg.long_context and len(body) > self.cfg.max_context_tokens * self.cfg.chars_per_token * 0.85
        headers = {"Content-Type": "application/json", "Authorization": "Bearer " + self._key_value()}
        if long_ctx:
            headers["TypeSafe-Danger-Zone-Long-Context"] = "true"
        attempt, t0, last = 0, self.clock(), None
        while True:
            attempt += 1
            ta = self.clock()
            try:
                status, raw = self.transport(self.cfg.url, headers, body, self.cfg.timeout_s)
            except Exception as e:  # network error / timeout
                status, raw, err = None, b"", f"{type(e).__name__}: {e}"
            else:
                err = None
            ok = status == 200
            self._log("jev_attempt", purpose=purpose, attempt=attempt, status=status, ok=ok,
                      latency_s=round(self.clock() - ta, 3), error=err or (None if ok else _detail(raw)),
                      request_bytes=len(body), long_context=long_ctx, **log_fields)
            if ok:
                try:
                    d = json.loads(raw)
                    answers, usage = d["answers"], d.get("usage") or {}
                    missing = set(questions) - set(answers)
                    if missing:
                        raise JEVError(f"answers missing for {sorted(missing)}")
                except (ValueError, KeyError, TypeError) as e:
                    raise JEVError(f"malformed JEV response: {type(e).__name__}") from None
                it, ot = int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))
                cost = it / 1e6 * self.cfg.price_per_mtok_input + ot / 1e6 * self.cfg.price_per_mtok_output
                return JEVResult(model=d.get("model", self.cfg.model), answers=answers, input_tokens=it,
                                 output_tokens=ot, cost_usd=cost, latency_s=round(self.clock() - t0, 3),
                                 attempts=attempt, long_context=long_ctx)
            retryable = status is None or status in RETRYABLE
            last = JEVError(f"JEV {purpose} failed: status={status} {err or _detail(raw)}", status, retryable)
            if not retryable or attempt > self.cfg.max_retries:
                self._log("jev_failed", purpose=purpose, attempts=attempt, status=status, **log_fields)
                raise last
            self.sleep(self.cfg.backoff_s * (2 ** (attempt - 1)))

    def _log(self, event, **f):
        if self.log is not None:
            self.log.emit("oversight_calls", event, service="jev", model=self.cfg.model, **f)


def _detail(raw: bytes) -> str:
    try:
        d = json.loads(raw)
        return str(d.get("detail", d))[:300]
    except Exception:
        return raw[:200].decode("utf-8", "replace")


def noul_q(instructions: str, true: str | None = None, false: str | None = None) -> dict:
    q = {"type": "noul", "instructions": instructions}
    if true or false:
        q["criteria"] = {"true": true, "false": false}
    return q


def choice_q(instructions: str, criteria: dict) -> dict:
    return {"type": "choice", "instructions": instructions, "criteria": criteria}
