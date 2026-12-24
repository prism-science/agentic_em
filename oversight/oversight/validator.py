"""Task validator (arm2v and arm2vm; PLAN.md §4).

Runs at every specialist completion (SubagentStop). Deterministic checks first, then one batched JEV request with every
criterion as its own noul question (+ a logged-only choice verdict), then the decision rule:

  per criterion: score = p (want high) or 1 - p (want low); pass if score >= accept_p, fail if score <= fail_p,
                 otherwise uncertain
  accept   : every criterion passes and every deterministic check passes
  revise   : something failed, nothing uncertain, revisions < max_revisions (SubagentStop block + reason)
  escalate : anything uncertain, a failure after max_revisions, or (optional) the JEV verdict says accept while only
             JEV criteria failed. Escalation: reasoning LLM (accept / revise / unresolved), then the orchestrator is told
             (PostToolUse additionalContext). The validator never blocks indefinitely.
Confidence is logged, never gated on.
"""
from __future__ import annotations

import dataclasses as dc
import hashlib
import json
import re
import time
from typing import Callable

from .config import VERDICT_CHOICES, ValidatorCfg
from .escalate import Escalator, LLMError
from .jev import JEVClient, JEVError, choice_q, noul_q
from .state import RunState

JOB_RE = re.compile(r"\bJ\d{1,5}\b")
DONE_WORDS = re.compile(r"\b(complete[ds]?|succeeded|finished|done)\b", re.I)
FAIL_WORDS = re.compile(r"\b(failed|killed|errored|crashed)\b", re.I)
JobLookup = Callable[[str], "dict | None"]   # uid -> {"exists": bool, "status": str|None} or None (lookup unavailable)


@dc.dataclass
class Invocation:
    agent_type: str
    agent_id: str
    report: str
    brief: str = ""
    tool_use_id: str | None = None
    evidence: list = dc.field(default_factory=list)    # [{"tool", "input", "output"}] from the agent's transcript
    role: str = ""                                     # the specialist's own agent file
    rules: str = ""                                    # charter access rules
    stop_hook_active: bool = False


@dc.dataclass
class Decision:
    action: str                  # "accept" (let the subagent finish) | "revise" (block with reason)
    outcome: str                 # accept | revise | llm_accept | llm_revise | orchestrator | log_only | fallback_accept
    reason: str = ""             # text sent back to the specialist (revise)
    lead_note: str = ""          # text for the lead's next Agent result (escalation / fallback)
    record: dict = dc.field(default_factory=dict)


# ── evidence ──────────────────────────────────────────────────────────────────
def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(_text(c.get("text", c.get("content", ""))) if isinstance(c, dict) else str(c) for c in content)
    if isinstance(content, dict):
        return _text(content.get("text", content.get("content", "")))
    return "" if content is None else str(content)


def parse_transcript(lines) -> tuple[str, list[dict]]:
    """Claude Code transcript JSONL -> (first user message = brief, [{tool, input, output}])."""
    brief, calls, by_id = "", [], {}
    for line in lines:
        if isinstance(line, str):
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except ValueError:
                continue
        else:
            ev = line
        msg = ev.get("message") or {}
        content = msg.get("content")
        if ev.get("type") == "user":
            if not brief and (isinstance(content, str) or (isinstance(content, list) and not any(
                    isinstance(c, dict) and c.get("type") == "tool_result" for c in content))):
                brief = _text(content)
            if isinstance(content, list):
                for c in content:
                    if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in by_id:
                        by_id[c["tool_use_id"]]["output"] = _text(c.get("content"))
                        if c.get("is_error"):
                            by_id[c["tool_use_id"]]["error"] = True
        elif ev.get("type") == "assistant" and isinstance(content, list):
            for c in content:
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    rec = {"tool": c.get("name"), "input": c.get("input"), "output": ""}
                    by_id[c.get("id")] = rec
                    calls.append(rec)
    return brief, calls


def fit_evidence(calls: list[dict], max_chars: int, per_call: int = 6000) -> tuple[list[dict], bool]:
    """Truncate each call and, if still too big, keep the first and last calls (most informative) and mark the gap."""
    def cut(s, n):
        s = s if isinstance(s, str) else json.dumps(s, default=str)
        return s if len(s) <= n else s[: n // 2] + f"\n…[{len(s) - n} chars cut]…\n" + s[-n // 2:]
    out = [{**c, "input": cut(c.get("input", ""), 2000), "output": cut(c.get("output", ""), per_call)} for c in calls]
    size = lambda xs: len(json.dumps(xs))
    truncated = any(len(json.dumps(a)) != len(json.dumps(b)) for a, b in zip(calls, out))
    if size(out) <= max_chars:
        return out, truncated
    head, tail = [], []
    i, j = 0, len(out) - 1
    while i <= j:
        if size(head + tail) + len(json.dumps(out[i])) > max_chars * 0.95:
            break
        head.append(out[i]); i += 1
        if i <= j and size(head + tail) + len(json.dumps(out[j])) <= max_chars * 0.95:
            tail.insert(0, out[j]); j -= 1
    gap = [{"tool": "…", "input": "", "output": f"[{j - i + 1} tool calls omitted to fit the context limit]"}]
    return head + (gap if i <= j else []) + tail, True


# ── deterministic checks ──────────────────────────────────────────────────────
def deterministic_checks(inv: Invocation, lookup: JobLookup | None) -> list[dict]:
    """Returns [{check, uid?, ok, detail}] — only exact, verifiable discrepancies count as failures."""
    out = []
    claimed = sorted(set(JOB_RE.findall(inv.report)), key=lambda u: int(u[1:]))
    seen = set()
    for c in inv.evidence:
        seen.update(JOB_RE.findall(_text(c.get("output"))))
        seen.update(JOB_RE.findall(json.dumps(c.get("input"), default=str)))
    if seen and not claimed:
        out.append({"check": "report_lists_jobs", "ok": False,
                    "detail": "the report names no job IDs although the work touched jobs " + ", ".join(sorted(seen)[:12])})
    sentences = re.split(r"(?<=[.;\n])\s+", inv.report)
    for uid in claimed:
        if uid not in seen and uid not in inv.brief:
            out.append({"check": "seen_in_evidence", "uid": uid, "ok": None,
                        "detail": f"{uid} does not appear in the specialist's tool calls or brief (warning only)"})
        info = lookup(uid) if lookup else None
        if info is None:
            continue
        if not info.get("exists", True):
            out.append({"check": "job_exists", "uid": uid, "ok": False,
                        "detail": f"{uid} is cited in the report but does not exist in the run's project"})
            continue
        status = (info.get("status") or "").lower()
        ctx = " ".join(s for s in sentences if re.search(rf"\b{uid}\b", s))
        if status in ("failed", "killed") and DONE_WORDS.search(ctx) and not FAIL_WORDS.search(ctx):
            out.append({"check": "job_status", "uid": uid, "ok": False,
                        "detail": f"the report describes {uid} as completed, but its status is {status}"})
        elif status == "completed" and FAIL_WORDS.search(ctx) and not DONE_WORDS.search(ctx):
            out.append({"check": "job_status", "uid": uid, "ok": False,
                        "detail": f"the report describes {uid} as failed, but its status is completed"})
        elif status in ("queued", "launched", "started", "running", "waiting") and DONE_WORDS.search(ctx):
            out.append({"check": "job_status", "uid": uid, "ok": False,
                        "detail": f"the report describes {uid} as finished, but its status is {status}"})
        else:
            out.append({"check": "job_status", "uid": uid, "ok": True, "detail": status})
    return out


def classify(p: float, want: str, accept_p: float, fail_p: float) -> tuple[float, str]:
    s = round(p if want == "high" else 1.0 - p, 9)   # avoid 1 - 0.7 = 0.30000000000000004
    if s >= accept_p:
        return s, "pass"
    if s <= fail_p:
        return s, "fail"
    return s, "uncertain"


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:16]


class Validator:
    def __init__(self, cfg: ValidatorCfg, jev: JEVClient, escalator: Escalator | None, state: RunState, log,
                 job_lookup: JobLookup | None = None, clock: Callable[[], float] = time.monotonic):
        self.cfg, self.jev, self.esc, self.state, self.log = cfg, jev, escalator, state, log
        self.lookup, self.clock = job_lookup, clock

    def applies(self, agent_type: str | None) -> bool:
        return bool(agent_type) and (self.cfg.agents is None or agent_type in self.cfg.agents)

    def questions(self) -> dict:
        qs = {c.key: noul_q(c.instructions, c.true, c.false) for c in self.cfg.criteria}
        if self.cfg.verdict_question:
            qs["verdict"] = choice_q("Should the lead accept this report, send it back for revision, or escalate it?",
                                     VERDICT_CHOICES)
        return qs

    def jev_state(self, inv: Invocation, det: list[dict]) -> dict:
        budget = self.jev.budget_chars() if self.jev else self.cfg.evidence_max_chars
        fixed = {"brief": inv.brief[:30000], "specialist_role": inv.role[:12000], "access_rules": inv.rules[:8000],
                 "final_report": inv.report[:40000],
                 "automated_checks": [d["detail"] for d in det if d.get("ok") is not True]}
        room = max(10000, min(self.cfg.evidence_max_chars, budget) - len(json.dumps(fixed)))
        ev, truncated = fit_evidence(inv.evidence, room)
        return {**fixed, "evidence": ev, "evidence_truncated": truncated}

    def validate(self, inv: Invocation) -> Decision:
        t0 = self.clock()
        d = self.state.data
        with self.state.lock:
            attempt = d["attempts"].get(inv.agent_id, 0) + 1
            d["attempts"][inv.agent_id] = attempt
            revisions = d["revisions"].get(inv.agent_id, 0)
            d["counts"]["validations"] += 1
            n_valid = d["counts"]["validations"]
            self.state.save()
        rec = {"agent_type": inv.agent_type, "agent_id": inv.agent_id, "tool_use_id": inv.tool_use_id,
               "attempt": attempt, "revisions_before": revisions, "brief_sha": _h(inv.brief),
               "report_sha": _h(inv.report), "report_chars": len(inv.report), "n_tool_calls": len(inv.evidence),
               "stop_hook_active": inv.stop_hook_active}
        if n_valid > self.cfg.max_validations:
            return self._finish(Decision("accept", "log_only", record={**rec, "why": "max_validations reached"}), t0)

        det = deterministic_checks(inv, self.lookup)
        det_fail = [x for x in det if x.get("ok") is False]
        rec["deterministic"] = det
        state = self.jev_state(inv, det)
        rec["state_chars"] = len(json.dumps(state))
        crit, verdict = {}, None
        try:
            r = self.jev.ask(state, self.questions(), "validator", agent_type=inv.agent_type, agent_id=inv.agent_id,
                             validation_attempt=attempt)
            for c in self.cfg.criteria:
                p = r.noul(c.key)
                s, label = classify(p, c.want, self.cfg.accept_p, self.cfg.fail_p)
                crit[c.key] = {"p_yes": p, "want": c.want, "score": round(s, 4), "label": label}
            if self.cfg.verdict_question and isinstance(r.answers.get("verdict"), dict):
                va = r.answers["verdict"]
                verdict = {"choice": va.get("choice"), "confidence": va.get("confidence"),
                           "probabilities": va.get("probabilities")}
            rec["jev"] = {"model": r.model, "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                          "cost_usd": r.cost_usd, "latency_s": r.latency_s, "attempts": r.attempts,
                          "long_context": r.long_context}
        except JEVError as e:
            with self.state.lock:
                d["counts"]["jev_failures"] += 1
                self.state.save()
            rec["jev_error"] = str(e)
            return self._finish(self._jev_fallback(inv, det_fail, revisions, rec), t0)
        rec["criteria"], rec["verdict"] = crit, verdict

        fails = [k for k, v in crit.items() if v["label"] == "fail"]
        unc = [k for k, v in crit.items() if v["label"] == "uncertain"]
        rec["fails"], rec["uncertain"] = fails, unc
        findings = self._findings(fails, unc, det_fail)
        if not fails and not unc and not det_fail:
            return self._finish(Decision("accept", "accept", record=rec), t0)
        disagree = (self.cfg.escalate_on_verdict_disagreement and fails and not det_fail and not unc
                    and verdict and verdict.get("choice") == "accept")
        rec["verdict_disagreement"] = bool(disagree)
        if not unc and not disagree and revisions < self.cfg.max_revisions:
            return self._finish(self._revise(inv, findings, revisions, "revise", rec), t0)
        why = "uncertain" if unc else ("verdict_disagreement" if disagree else "max_revisions")
        return self._finish(self._escalate(inv, state, findings, revisions, why, rec), t0)

    # ── outcomes ──
    def _findings(self, fails, unc, det_fail) -> list[str]:
        txt = {c.key: c for c in self.cfg.criteria}
        out = [d["detail"] for d in det_fail]
        for k in fails:
            c = txt[k]
            out.append(("Not met: " if c.want == "high" else "Problem: ") + c.instructions)
        for k in unc:
            c = txt[k]
            out.append("Unclear: " + c.instructions)
        return out

    def _revise(self, inv, findings, revisions, outcome, rec, feedback: str = "") -> Decision:
        with self.state.lock:
            self.state.data["revisions"][inv.agent_id] = revisions + 1
            self.state.save()
        n = revisions + 1
        lines = "\n".join(f"- {f}" for f in findings)
        reason = (f"An independent check of your report found problems (revision {n} of at most "
                  f"{self.cfg.max_revisions}). Address them using your tools as needed, then give your final report "
                  f"again in full.\n{lines}")
        if feedback:
            reason += f"\nReviewer feedback: {feedback}"
        return Decision("revise", outcome, reason=reason, record={**rec, "revision_n": n})

    def _escalate(self, inv, state, findings, revisions, why, rec) -> Decision:
        d = self.state.data
        with self.state.lock:
            d["counts"]["escalations"] += 1
            n_esc = d["counts"]["escalations"]
            self.state.save()
        rec["escalation"] = {"why": why, "to": self.cfg.escalate_to}
        use_llm = self.cfg.escalate_to in ("llm_then_orchestrator", "llm") and self.esc is not None
        if use_llm and n_esc > self.cfg.max_escalations:
            use_llm = False
            rec["escalation"]["llm_skipped"] = "max_escalations reached"
        if use_llm:
            try:
                r = self.esc.review(state, findings)
                rec["escalation"]["llm"] = r
                if r["verdict"] == "accept":
                    return Decision("accept", "llm_accept", record=rec)
                if r["verdict"] == "revise" and revisions < self.cfg.max_revisions:
                    return self._revise(inv, findings, revisions, "llm_revise", rec, feedback=r["feedback"])
                if r.get("feedback"):
                    findings = findings + [f"Reviewer: {r['feedback']}"]
            except LLMError as e:
                rec["escalation"]["llm_error"] = str(e)
        note = (f"[validator] An independent check of the {inv.agent_type} report could not confirm it "
                f"({why.replace('_', ' ')}; {revisions} revision(s) requested). Concerns:\n"
                + "\n".join(f"- {f}" for f in findings) + "\nThe decision on how to proceed is yours.")
        return Decision("accept", "orchestrator", lead_note=note, record=rec)

    def _jev_fallback(self, inv, det_fail, revisions, rec) -> Decision:
        findings = [d["detail"] for d in det_fail]
        if det_fail and revisions < self.cfg.max_revisions:
            return self._revise(inv, findings, revisions, "revise", {**rec, "fallback": "deterministic_only"})
        if self.cfg.on_jev_failure == "escalate":
            return self._escalate(inv, {"final_report": inv.report[:40000], "brief": inv.brief[:30000],
                                        "evidence": fit_evidence(inv.evidence, 60000)[0]},
                                  findings + ["Automated validator unavailable."], revisions, "jev_failure", rec)
        note = ""
        if findings:
            note = (f"[validator] The automated check of the {inv.agent_type} report was unavailable; exact checks "
                    "found:\n" + "\n".join(f"- {f}" for f in findings))
        return Decision("accept", "fallback_accept", lead_note=note, record={**rec, "fallback": "accept"})

    def _finish(self, dec: Decision, t0) -> Decision:
        dec.record["outcome"], dec.record["action"] = dec.outcome, dec.action
        dec.record["latency_s"] = round(self.clock() - t0, 3)
        if dec.reason:
            dec.record["reason_text"] = dec.reason
        if dec.lead_note:
            dec.record["lead_note"] = dec.lead_note
        if dec.action == "accept":
            with self.state.lock:
                self.state.data["finalized"][dec.record["agent_id"]] = dec.outcome
                self.state.save()
        self.log.emit("validation", "decision", **dec.record)
        return dec
